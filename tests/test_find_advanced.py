from __future__ import annotations

import json
import socket
import time

from pydicom.dataset import Dataset
from pynetdicom import AE, evt
from pynetdicom.presentation import build_context
from pynetdicom.sop_class import (
    StudyRootQueryRetrieveInformationModelFind,
    StudyRootQueryRetrieveInformationModelMove,
)

from app.models import LocalAE, RemoteNode, VirtualAE
from app.mwl_scp import WorklistSCP
from app.tools.find_advanced import CFindAdvancedTool, retrieve_storage_gate_message
from test_sr import make_radiology_sr
from app.tools.find_keys import (
    KEYS,
    LEVEL_PARENTS,
    apply_key,
    build_identifier,
    key_unlocked,
    keys_for_level,
    missing_parents,
    normalize_da,
    options_from_form,
    options_from_payload,
    records_to_csv,
    validate_query,
)


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _start_scp(ae_title: str, port: int, handlers):
    scp = AE(ae_title=ae_title)
    scp.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
    return scp.start_server(("127.0.0.1", port), block=False, evt_handlers=handlers)


def test_catalog_covers_hierarchical_study_root_keys() -> None:
    study = {key.keyword for key in keys_for_level("STUDY")}
    series = {key.keyword for key in keys_for_level("SERIES")}
    image = {key.keyword for key in keys_for_level("IMAGE")}
    assert {"PatientName", "PatientID", "StudyDate", "StudyInstanceUID", "ModalitiesInStudy"} <= study
    assert {"StudyInstanceUID", "SeriesInstanceUID", "Modality", "BodyPartExamined"} <= series
    assert {"StudyInstanceUID", "SeriesInstanceUID", "SOPInstanceUID", "InstanceNumber"} <= image
    assert "BodyPartExamined" not in study
    assert "SOPInstanceUID" not in series
    assert LEVEL_PARENTS["SERIES"] == ("StudyInstanceUID",)
    assert LEVEL_PARENTS["IMAGE"] == ("StudyInstanceUID", "SeriesInstanceUID")
    assert len({key.keyword for key in KEYS}) == len(KEYS)
    vue_status = next(key for key in KEYS if key.keyword == "TamarStudyStatus")
    assert vue_status.private_creator == "ELSCINT1"
    assert vue_status.default_return is False
    assert vue_status.group == "vue-study"
    assert "TamarStudyStatus" not in {key.keyword for key in keys_for_level("STUDY") if key.default_return}
    assign = next(key for key in KEYS if key.keyword == "TamarAssignToDoctor")
    assert assign.vr == "SH"
    assert "Confirmed matching key" in assign.hint
    assert assign.placeholder == "user@site"
    study_date = next(key for key in KEYS if key.keyword == "StudyDate")
    assert study_date.match_required is True
    assert study_date.levels == ("STUDY",)
    modality = next(key for key in KEYS if key.keyword == "Modality")
    assert "Structured Report" in modality.hint


def test_series_and_image_keys_stay_locked_without_parent_uids() -> None:
    series_modality = next(key for key in KEYS if key.keyword == "Modality")
    assert key_unlocked(series_modality, {})[0] is False
    assert key_unlocked(series_modality, {"StudyInstanceUID": "1.2.3"})[0] is True
    repetition = next(key for key in KEYS if key.keyword == "RepetitionTime")
    assert key_unlocked(repetition, {"StudyInstanceUID": "1.2.3", "Modality": "CT"})[0] is False
    assert key_unlocked(repetition, {"StudyInstanceUID": "1.2.3", "Modality": "MR"})[0] is True
    instance = next(key for key in KEYS if key.keyword == "InstanceNumber")
    assert key_unlocked(instance, {"StudyInstanceUID": "1.2.3"})[0] is False
    assert key_unlocked(instance, {"StudyInstanceUID": "1.2.3", "SeriesInstanceUID": "1.2.3.4"})[0] is True


def test_validate_query_requires_parent_unique_keys() -> None:
    assert validate_query("STUDY", {}) == "Study Date is required."
    assert validate_query("STUDY", {"StudyDate": "20260826"}) is None
    assert missing_parents("SERIES", {}) == ["StudyInstanceUID"]
    assert "Study Instance UID" in (validate_query("SERIES", {}) or "")
    assert validate_query("SERIES", {"StudyInstanceUID": "1.2"}) is None
    assert missing_parents("IMAGE", {"StudyInstanceUID": "1.2"}) == ["SeriesInstanceUID"]
    assert validate_query("IMAGE", {"StudyInstanceUID": "1.2", "SeriesInstanceUID": "1.2.3"}) is None


def test_html_dates_become_dicom_da() -> None:
    assert normalize_da("2026-08-26") == "20260826"
    assert normalize_da("2026-01-01 - 2026-12-31") == "20260101-20261231"
    assert normalize_da("20260101-20261231") == "20260101-20261231"


def test_options_and_identifier_include_return_and_match_keys() -> None:
    form = {
        "level": "SERIES",
        "include": ["StudyInstanceUID", "Modality", "SeriesDescription"],
        "key_StudyInstanceUID": "1.2.3",
        "key_Modality": "ct",
        "key_SeriesDescription": "",
    }
    options = options_from_form(form)
    assert options["level"] == "SERIES"
    assert options["values"]["Modality"] == "ct"
    identifier = build_identifier(options["level"], options["values"], options["return_keys"])
    assert identifier.QueryRetrieveLevel == "SERIES"
    assert str(identifier.StudyInstanceUID) == "1.2.3"
    assert str(identifier.Modality) == "CT"
    assert identifier.SeriesDescription is None or str(identifier.SeriesDescription) == ""
    payload = options_from_payload(
        {
            "level": "IMAGE",
            "study_instance_uid": "1.2",
            "series_instance_uid": "1.2.3",
            "return_keys": ["SOPInstanceUID", "InstanceNumber"],
        }
    )
    assert payload["values"]["StudyInstanceUID"] == "1.2"
    assert payload["values"]["SeriesInstanceUID"] == "1.2.3"


def test_records_to_csv_quotes_commas() -> None:
    csv_text = records_to_csv(
        [{"PatientName": "DOE, JANE", "PatientID": "1001"}],
        ["PatientName", "PatientID"],
    )
    assert csv_text.splitlines()[0] == "Patient Name,Patient ID"
    assert '"DOE, JANE"' in csv_text


def test_vue_private_keys_are_off_by_default_and_round_trip() -> None:
    from app.tools.find_keys import default_return_keys, record_from_dataset

    assert "TamarStudyStatus" not in default_return_keys("STUDY")
    assert not any("Grid Token" in key.label for key in KEYS)
    identifier = build_identifier(
        "STUDY",
        {"TamarStudyStatus": "UNREAD", "PatientID": "1001"},
        ["PatientID", "TamarStudyStatus"],
    )
    assert str(identifier[0x07A1, 0x0010].value).strip() == "ELSCINT1"
    block = identifier.private_block(0x07A1, "ELSCINT1")
    assert str(block[0x2A].value).strip() == "UNREAD"
    ds = Dataset()
    apply_key(ds, "TamarStudyStatus", "UNREAD")
    apply_key(ds, "TamarNumberOfImagesInSeries", "238")
    apply_key(ds, "TamarStudyRvu", "2")
    row = record_from_dataset(
        ds, ["TamarStudyStatus", "TamarNumberOfImagesInSeries", "TamarStudyRvu"]
    )
    assert row["TamarStudyStatus"] == "UNREAD"
    assert row["TamarNumberOfImagesInSeries"] == "238"
    assert row["TamarStudyRvu"].startswith("2")


def test_c_find_advanced_refuses_series_without_study_uid() -> None:
    remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=9)
    result = CFindAdvancedTool().run(LocalAE(timeout_seconds=2), remote, {"level": "SERIES"})
    assert result.ok is False
    assert "Study Instance UID" in result.summary
    assert result.steps == []


def test_c_find_advanced_study_series_and_image_against_scp() -> None:
    port = _free_port()
    seen: list[str] = []

    def handle_find(event):
        identifier = event.identifier
        level = str(getattr(identifier, "QueryRetrieveLevel", ""))
        seen.append(level)
        ds = Dataset()
        ds.QueryRetrieveLevel = level
        ds.StudyInstanceUID = "1.2.3"
        if level == "STUDY":
            ds.PatientName = "DOE^JANE"
            ds.PatientID = "1001"
            ds.StudyDescription = "CT CHEST"
            ds.ModalitiesInStudy = "CT"
        elif level == "SERIES":
            ds.SeriesInstanceUID = "1.2.3.4"
            ds.Modality = "CT"
            ds.BodyPartExamined = "CHEST"
            ds.SeriesDescription = "AXIAL"
        else:
            ds.SeriesInstanceUID = "1.2.3.4"
            ds.SOPInstanceUID = "1.2.3.4.5"
            ds.InstanceNumber = "12"
            ds.Rows = 512
            ds.Columns = 512
        yield 0xFF00, ds
        yield 0x0000, None

    server = _start_scp("QR_SCP", port, [(evt.EVT_C_FIND, handle_find)])
    try:
        time.sleep(0.05)
        local = LocalAE(timeout_seconds=5)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        tool = CFindAdvancedTool()
        study = tool.run(
            local,
            remote,
            {"level": "STUDY", "values": {"PatientID": "1001", "StudyDate": "20260826"}},
        )
        assert study.ok, study.summary
        assert study.records[0]["PatientID"] == "1001"
        assert study.records[0]["StudyInstanceUID"] == "1.2.3"
        series = tool.run(
            local,
            remote,
            {
                "level": "SERIES",
                "values": {"StudyInstanceUID": "1.2.3", "BodyPartExamined": "CHEST"},
            },
        )
        assert series.ok, series.summary
        assert series.records[0]["SeriesInstanceUID"] == "1.2.3.4"
        assert series.records[0]["BodyPartExamined"] == "CHEST"
        image = tool.run(
            local,
            remote,
            {
                "level": "IMAGE",
                "values": {
                    "StudyInstanceUID": "1.2.3",
                    "SeriesInstanceUID": "1.2.3.4",
                },
            },
        )
        assert image.ok, image.summary
        assert image.records[0]["SOPInstanceUID"] == "1.2.3.4.5"
        assert image.records[0]["InstanceNumber"] == "12"
        assert seen == ["STUDY", "SERIES", "IMAGE"]
    finally:
        server.shutdown()


def test_c_find_advanced_page_and_api(client, store) -> None:
    port = _free_port()

    def handle_find(event):
        ds = Dataset()
        ds.QueryRetrieveLevel = "STUDY"
        ds.PatientName = "DOE^JANE"
        ds.PatientID = "1001"
        ds.StudyInstanceUID = "1.2.3"
        ds.StudyDescription = "CT CHEST"
        yield 0xFF00, ds
        yield 0x0000, None

    server = _start_scp("QR_SCP", port, [(evt.EVT_C_FIND, handle_find)])
    try:
        time.sleep(0.05)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        store.add_remote(remote)
        page = client.get("/tools/c-find-advanced")
        assert page.status_code == 200
        assert b"Dicomtag Analytics" in page.content
        assert b'data-find-advanced' in page.content
        assert b'value="STUDY"' in page.content
        assert b'value="SERIES"' in page.content
        assert b'value="IMAGE"' in page.content
        assert b"Body Part Examined" in page.content
        assert b"SOP Instance UID" in page.content
        assert b"find-key-list" in page.content
        assert b"find-tree" in page.content
        assert b"find-workspace" in page.content
        assert b"find-key-grid" not in page.content
        assert b'data-match-required="1"' in page.content
        assert b'data-find-stop' in page.content
        # The four shortcut buttons are one menu now (usual columns, all columns, SR series, clear the values).
        assert b"data-find-select-menu" in page.content and b'<option value="sr">SR series</option>' in page.content
        assert b'data-find-select="' not in page.content
        assert b"ELSCINT1" in page.content
        assert b"Tamar Study Status" in page.content
        assert b'data-find-copy' not in page.content
        missing_date = client.post(
            "/tools/c-find-advanced/run",
            data={
                "remote_id": remote.id,
                "level": "STUDY",
                "include": ["PatientName", "PatientID"],
                "key_PatientID": "1001",
            },
            headers={"HX-Request": "true"},
        )
        assert missing_date.status_code == 200
        assert b"Study Date is required" in missing_date.content
        form = client.post(
            "/tools/c-find-advanced/run",
            data={
                "remote_id": remote.id,
                "level": "STUDY",
                "include": ["PatientName", "PatientID", "StudyInstanceUID", "StudyDescription"],
                "key_PatientID": "1001",
                "key_StudyDate": "20260826",
            },
            headers={"HX-Request": "true"},
        )
        assert form.status_code == 200
        assert b"DOE^JANE" in form.content
        assert b"data-find-copy" in form.content
        assert b"List SR reports" in form.content
        assert b"Download CSV" in form.content
        assert b"Download JSON" in form.content
        assert b"<textarea hidden data-find-export>" in form.content
        assert b'<script type="application/json" data-find-export>' not in form.content
        assert b"Count patients by name" in form.content
        assert b'"truncated": false' in form.content
        assert b"data-find-diag-open" in form.content
        assert b"<dialog class=\"find-diag\" data-find-diag>" in form.content
        assert b'<h3 class="result-subhead">Timing</h3>' in form.content
        assert b'<h3 class="result-subhead">Association</h3>' in form.content
        assert b"data-find-export-open" in form.content
        assert b"data-find-export-preset=\"patient\"" in form.content
        api = client.post(
            "/api/tools/c-find-advanced/run",
            json={
                "remote_id": remote.id,
                "options": {"level": "STUDY", "values": {"PatientID": "1001", "StudyDate": "20260826"}},
            },
        )
        assert api.status_code == 200
        body = api.json()
        assert body["ok"] is True
        assert body["records"][0]["PatientID"] == "1001"
        missing_api = client.post(
            "/api/tools/c-find-advanced/run",
            json={"remote_id": remote.id, "options": {"level": "STUDY", "values": {"PatientID": "1001"}}},
        )
        assert missing_api.status_code == 200
        assert missing_api.json()["ok"] is False
        assert "Study Date is required" in missing_api.json()["summary"]
        blocked = client.post(
            "/api/tools/c-find-advanced/run",
            json={"remote_id": remote.id, "options": {"level": "SERIES"}},
        )
        assert blocked.status_code == 200
        assert blocked.json()["ok"] is False
        assert "Study Instance UID" in blocked.json()["summary"]
    finally:
        server.shutdown()


def test_primary_filters_always_visible_rest_collapsed_by_default(client, remote) -> None:
    """Study Date, Accession, Modality and Series Description render once,
    above the fold; everything else (Patient keys, Vue tags, ...) sits
    behind a closed "More filters" disclosure so the page isn't a wall of
    checkboxes on first load.
    """
    page = client.get("/tools/c-find-advanced").text
    assert '<div class="find-primary">' in page
    assert page.count('data-find-key="StudyDate"') == 1
    assert page.count('data-find-key="AccessionNumber"') == 1
    assert page.count('data-find-key="ModalitiesInStudy"') == 1
    assert page.count('data-find-key="SeriesDescription"') == 1
    # The primary section's markup comes before the More filters disclosure.
    assert page.index('data-find-key="StudyDate"') < page.index("More filters")
    assert page.index("More filters") < page.index('data-find-key="PatientName"')
    assert '<details class="find-more-filters" data-find-more-filters>' in page
    assert "find-more-filters\" data-find-more-filters open>" not in page


def test_more_filters_opens_when_saved_query_uses_a_non_primary_field(client, store, remote) -> None:
    from app.models import SavedQuery

    saved = store.save_query(
        SavedQuery(
            name="By referring physician",
            remote_id=remote.id,
            level="STUDY",
            include=["StudyDate", "ReferringPhysicianName"],
            values={"StudyDate": "20261111", "ReferringPhysicianName": "SMITH*"},
        )
    )
    page = client.get(f"/tools/c-find-advanced?saved={saved.id}").text
    assert '<details class="find-more-filters" data-find-more-filters open>' in page


def test_more_filters_stays_closed_when_saved_query_only_uses_primary_fields(client, store, remote) -> None:
    from app.models import SavedQuery

    saved = store.save_query(
        SavedQuery(
            name="CT today",
            remote_id=remote.id,
            level="STUDY",
            include=["StudyDate", "ModalitiesInStudy"],
            values={"StudyDate": "20261111", "ModalitiesInStudy": "CT"},
        )
    )
    page = client.get(f"/tools/c-find-advanced?saved={saved.id}").text
    assert '<details class="find-more-filters" data-find-more-filters>' in page


def test_max_records_override_lifts_the_display_cap() -> None:
    """The 'Count patients by name' auto re-query passes options["max_records"]
    to get every match after the default MAX_RECORDS display cap truncated the
    first pass — this covers that override end-to-end against a real SCP.
    """
    import app.tools.find_advanced as find_advanced_mod

    port = _free_port()
    original_cap = find_advanced_mod.MAX_RECORDS

    def handle_find(event):
        for i in range(5):
            ds = Dataset()
            ds.QueryRetrieveLevel = "STUDY"
            ds.PatientName = f"DOE^PERSON{i}"
            ds.PatientID = str(100 + i)
            ds.StudyInstanceUID = f"1.2.{i}"
            yield 0xFF00, ds
        yield 0x0000, None

    server = _start_scp("QR_SCP", port, [(evt.EVT_C_FIND, handle_find)])
    find_advanced_mod.MAX_RECORDS = 3
    try:
        time.sleep(0.05)
        local = LocalAE(timeout_seconds=5)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        tool = CFindAdvancedTool()

        capped = tool.run(
            local,
            remote,
            {"level": "STUDY", "values": {"PatientName": "*", "StudyDate": "20260826"}},
        )
        assert capped.ok, capped.summary
        assert len(capped.records) == 3
        find_step = next(step for step in capped.steps if step.name == "C-FIND")
        assert find_step.details["truncated"] is True

        uncapped = tool.run(
            local,
            remote,
            {
                "level": "STUDY",
                "values": {"PatientName": "*", "StudyDate": "20260826"},
                "return_keys": ["PatientName", "PatientID"],
                "max_records": 50000,
            },
        )
        assert uncapped.ok, uncapped.summary
        assert len(uncapped.records) == 5
        find_step = next(step for step in uncapped.steps if step.name == "C-FIND")
        assert find_step.details["truncated"] is False

        clamped = tool.run(
            local,
            remote,
            {
                "level": "STUDY",
                "values": {"PatientName": "*", "StudyDate": "20260826"},
                "max_records": 10_000_000,
            },
        )
        assert clamped.ok, clamped.summary
        assert len(clamped.records) == 5
    finally:
        find_advanced_mod.MAX_RECORDS = original_cap
        server.shutdown()


def test_truncated_query_shows_cap_confirm_banner_and_max_records_lifts_it(client, store) -> None:
    """A table-level query that hits the display cap should show a proactive
    confirmation banner (not silently keep going) — clicking "Continue anyway"
    resubmits the form with a higher `max_records`, which lifts the cap.
    """
    import app.tools.find_advanced as find_advanced_mod

    port = _free_port()
    original_cap = find_advanced_mod.MAX_RECORDS

    def handle_find(event):
        for i in range(5):
            ds = Dataset()
            ds.QueryRetrieveLevel = "STUDY"
            ds.PatientName = f"DOE^PERSON{i}"
            ds.PatientID = str(100 + i)
            ds.StudyInstanceUID = f"1.2.{i}"
            yield 0xFF00, ds
        yield 0x0000, None

    server = _start_scp("QR_SCP", port, [(evt.EVT_C_FIND, handle_find)])
    find_advanced_mod.MAX_RECORDS = 3
    try:
        time.sleep(0.05)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        store.add_remote(remote)

        capped = client.post(
            "/tools/c-find-advanced/run",
            data={
                "remote_id": remote.id,
                "level": "STUDY",
                "include": ["PatientName", "PatientID"],
                "key_StudyDate": "20260826",
            },
            headers={"HX-Request": "true"},
        )
        assert capped.status_code == 200
        assert b'data-find-cap-confirm' in capped.content
        assert b"Continuing could have a significant impact on the performance of the PACS" in capped.content
        assert b'data-find-continue-cap="50000"' in capped.content

        lifted = client.post(
            "/tools/c-find-advanced/run",
            data={
                "remote_id": remote.id,
                "level": "STUDY",
                "include": ["PatientName", "PatientID"],
                "key_StudyDate": "20260826",
                "max_records": "50000",
            },
            headers={"HX-Request": "true"},
        )
        assert lifted.status_code == 200
        assert b'data-find-cap-confirm' not in lifted.content
        assert b"DOE^PERSON4" in lifted.content
    finally:
        find_advanced_mod.MAX_RECORDS = original_cap
        server.shutdown()


def test_sr_follow_results_have_back_button_and_table_does_not(client, store) -> None:
    """The "Back to results" affordance should only render on a follow-up view
    (List SR reports / Retrieve report text), never on the plain results table.
    """
    port = _free_port()

    def handle_find(event):
        ds = Dataset()
        ds.QueryRetrieveLevel = "STUDY"
        ds.PatientName = "DOE^JANE"
        ds.PatientID = "1001"
        ds.StudyInstanceUID = "1.2.3"
        yield 0xFF00, ds
        yield 0x0000, None

    server = _start_scp("QR_SCP", port, [(evt.EVT_C_FIND, handle_find)])
    try:
        time.sleep(0.05)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        store.add_remote(remote)

        table = client.post(
            "/tools/c-find-advanced/run",
            data={
                "remote_id": remote.id,
                "level": "STUDY",
                "include": ["PatientName", "PatientID"],
                "key_StudyDate": "20260826",
            },
            headers={"HX-Request": "true"},
        )
        assert table.status_code == 200
        assert b"data-find-back" not in table.content
    finally:
        server.shutdown()


def test_empty_numeric_return_key_is_zero_length() -> None:
    ds = Dataset()
    apply_key(ds, "Rows", "")
    assert "Rows" in ds
    assert ds.Rows is None or str(ds.Rows) == ""


def test_list_sr_reports_from_study_results() -> None:
    port = _free_port()

    def handle_find(event):
        identifier = event.identifier
        level = str(getattr(identifier, "QueryRetrieveLevel", ""))
        modality = str(getattr(identifier, "Modality", "") or "").upper()
        ds = Dataset()
        ds.QueryRetrieveLevel = level
        ds.StudyInstanceUID = str(getattr(identifier, "StudyInstanceUID", "") or "1.2.3")
        if level == "SERIES" and modality == "SR":
            ds.SeriesInstanceUID = "1.2.3.99"
            ds.Modality = "SR"
            ds.SeriesNumber = "999"
            ds.SeriesDescription = "Report"
            ds.NumberOfSeriesRelatedInstances = "1"
        elif level == "SERIES":
            ds.SeriesInstanceUID = "1.2.3.4"
            ds.Modality = "CT"
        else:
            ds.PatientName = "DOE^JANE"
            ds.PatientID = "1001"
            ds.StudyDate = "20260826"
            ds.AccessionNumber = "ACC1"
            ds.StudyDescription = "CT CHEST"
            ds.ModalitiesInStudy = "CT"
        yield 0xFF00, ds
        yield 0x0000, None

    server = _start_scp("QR_SCP", port, [(evt.EVT_C_FIND, handle_find)])
    try:
        time.sleep(0.05)
        local = LocalAE(timeout_seconds=5)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        result = CFindAdvancedTool().run(
            local,
            remote,
            {
                "follow": "sr_series",
                "studies": [
                    {
                        "StudyInstanceUID": "1.2.3",
                        "PatientName": "DOE^JANE",
                        "PatientID": "1001",
                        "StudyDate": "20260826",
                        "AccessionNumber": "ACC1",
                        "StudyDescription": "CT CHEST",
                        "ModalitiesInStudy": "CT",
                    }
                ],
            },
        )
        assert result.ok, result.summary
        assert result.records[0]["Modality"] == "SR"
        assert result.records[0]["SeriesInstanceUID"] == "1.2.3.99"
        assert result.records[0]["PatientName"] == "DOE^JANE"
        assert result.records[0]["StudyDate"] == "20260826"
        assert result.steps[1].details.get("kind") == "sr_series"
    finally:
        server.shutdown()


def test_list_sr_reports_via_form(client, store) -> None:
    port = _free_port()

    def handle_find(event):
        identifier = event.identifier
        level = str(getattr(identifier, "QueryRetrieveLevel", ""))
        modality = str(getattr(identifier, "Modality", "") or "").upper()
        ds = Dataset()
        ds.QueryRetrieveLevel = level
        ds.StudyInstanceUID = "1.2.3"
        if level == "SERIES" and modality == "SR":
            ds.SeriesInstanceUID = "1.2.3.99"
            ds.Modality = "SR"
            ds.SeriesDescription = "Report"
        else:
            ds.PatientName = "DOE^JANE"
            ds.PatientID = "1001"
            ds.StudyDate = "20260826"
        yield 0xFF00, ds
        yield 0x0000, None

    server = _start_scp("QR_SCP", port, [(evt.EVT_C_FIND, handle_find)])
    try:
        time.sleep(0.05)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        store.add_remote(remote)
        listed = client.post(
            "/tools/c-find-advanced/run",
            data={
                "remote_id": remote.id,
                "level": "STUDY",
                "follow": "sr_series",
                "studies_json": '[{"StudyInstanceUID":"1.2.3","PatientName":"DOE^JANE","StudyDate":"20260826"}]',
            },
            headers={"HX-Request": "true"},
        )
        assert listed.status_code == 200
        assert b"Structured Report series" in listed.content
        assert b"1.2.3.99" in listed.content
        assert b"Retrieve report text (1)" in listed.content
        assert b"DOE^JANE" in listed.content
    finally:
        server.shutdown()


def test_list_series_by_description_from_study_results() -> None:
    """Series Description is a Series-level key the hierarchical model locks
    behind a Study Instance UID. "List series" drives it per study instead
    of requiring the UID to be typed in by hand.
    """
    port = _free_port()

    def handle_find(event):
        identifier = event.identifier
        level = str(getattr(identifier, "QueryRetrieveLevel", ""))
        description = str(getattr(identifier, "SeriesDescription", "") or "")
        ds = Dataset()
        ds.QueryRetrieveLevel = level
        ds.StudyInstanceUID = str(getattr(identifier, "StudyInstanceUID", "") or "1.2.3")
        if level == "SERIES" and description == "POSITIVE":
            ds.SeriesInstanceUID = "1.2.3.99"
            ds.Modality = "DX"
            ds.SeriesNumber = "904"
            ds.SeriesDescription = "POSITIVE"
            ds.NumberOfSeriesRelatedInstances = "4"
            yield 0xFF00, ds
        elif level == "SERIES":
            pass
        else:
            ds.PatientName = "DOE^JANE"
            ds.PatientID = "1001"
            ds.StudyDate = "20261110"
            ds.AccessionNumber = "ACC1"
            ds.ModalitiesInStudy = "DX"
            yield 0xFF00, ds
        yield 0x0000, None

    server = _start_scp("QR_SCP", port, [(evt.EVT_C_FIND, handle_find)])
    try:
        time.sleep(0.05)
        local = LocalAE(timeout_seconds=5)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        result = CFindAdvancedTool().run(
            local,
            remote,
            {
                "follow": "list_series",
                "series_description_filter": "POSITIVE",
                "studies": [
                    {
                        "StudyInstanceUID": "1.2.3",
                        "PatientName": "DOE^JANE",
                        "PatientID": "1001",
                        "StudyDate": "20261110",
                        "AccessionNumber": "ACC1",
                        "ModalitiesInStudy": "DX",
                    }
                ],
            },
        )
        assert result.ok, result.summary
        assert len(result.records) == 1
        assert result.records[0]["SeriesDescription"] == "POSITIVE"
        assert result.records[0]["SeriesInstanceUID"] == "1.2.3.99"
        assert result.records[0]["PatientName"] == "DOE^JANE"
        assert result.steps[1].details.get("kind") == "series_list"
    finally:
        server.shutdown()


def test_list_series_with_multiple_descriptions_ors_them_together() -> None:
    """DICOM has no OR for a single matching key, so "POSITIVE, DOUBT" runs
    one Series-level C-FIND per study per value and merges the results.
    """
    port = _free_port()
    series_queries: list[str] = []

    def handle_find(event):
        identifier = event.identifier
        level = str(getattr(identifier, "QueryRetrieveLevel", ""))
        description = str(getattr(identifier, "SeriesDescription", "") or "")
        ds = Dataset()
        ds.QueryRetrieveLevel = level
        ds.StudyInstanceUID = "1.2.3"
        if level == "SERIES":
            series_queries.append(description)
            if description == "POSITIVE":
                ds.SeriesInstanceUID = "1.2.3.1"
                ds.SeriesDescription = "POSITIVE"
                yield 0xFF00, ds
            elif description == "DOUBT":
                ds.SeriesInstanceUID = "1.2.3.2"
                ds.SeriesDescription = "DOUBT"
                yield 0xFF00, ds
            # NEGATIVE: no matching series for this study.
        else:
            ds.PatientName = "DOE^JANE"
            yield 0xFF00, ds
        yield 0x0000, None

    server = _start_scp("QR_SCP", port, [(evt.EVT_C_FIND, handle_find)])
    try:
        time.sleep(0.05)
        local = LocalAE(timeout_seconds=5)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        result = CFindAdvancedTool().run(
            local,
            remote,
            {
                "follow": "list_series",
                "series_description_filter": "POSITIVE, NEGATIVE, DOUBT",
                "studies": [{"StudyInstanceUID": "1.2.3", "PatientName": "DOE^JANE"}],
            },
        )
        assert result.ok, result.summary
        assert sorted(series_queries) == ["DOUBT", "NEGATIVE", "POSITIVE"]
        descriptions = sorted(record["SeriesDescription"] for record in result.records)
        assert descriptions == ["DOUBT", "POSITIVE"]
    finally:
        server.shutdown()


def test_list_series_without_description_returns_every_series() -> None:
    port = _free_port()

    def handle_find(event):
        identifier = event.identifier
        level = str(getattr(identifier, "QueryRetrieveLevel", ""))
        ds = Dataset()
        ds.QueryRetrieveLevel = level
        ds.StudyInstanceUID = "1.2.3"
        if level == "SERIES":
            # SeriesDescription is a return key here (present, blank) rather
            # than a matching key — no description filter was given.
            assert not str(getattr(identifier, "SeriesDescription", "") or "")
            ds.SeriesInstanceUID = "1.2.3.1"
            ds.SeriesDescription = "AXIAL"
        yield 0xFF00, ds
        yield 0x0000, None

    server = _start_scp("QR_SCP", port, [(evt.EVT_C_FIND, handle_find)])
    try:
        time.sleep(0.05)
        local = LocalAE(timeout_seconds=5)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        result = CFindAdvancedTool().run(
            local,
            remote,
            {"follow": "list_series", "studies": [{"StudyInstanceUID": "1.2.3"}]},
        )
        assert result.ok, result.summary
        assert result.records[0]["SeriesDescription"] == "AXIAL"
    finally:
        server.shutdown()


def test_list_series_via_form(client, store) -> None:
    port = _free_port()

    def handle_find(event):
        identifier = event.identifier
        level = str(getattr(identifier, "QueryRetrieveLevel", ""))
        ds = Dataset()
        ds.QueryRetrieveLevel = level
        ds.StudyInstanceUID = "1.2.3"
        if level == "SERIES":
            ds.SeriesInstanceUID = "1.2.3.99"
            ds.SeriesDescription = "POSITIVE"
        else:
            ds.PatientName = "DOE^JANE"
        yield 0xFF00, ds
        yield 0x0000, None

    server = _start_scp("QR_SCP", port, [(evt.EVT_C_FIND, handle_find)])
    try:
        time.sleep(0.05)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        store.add_remote(remote)
        listed = client.post(
            "/tools/c-find-advanced/run",
            data={
                "remote_id": remote.id,
                "level": "STUDY",
                "follow": "list_series",
                "series_description_filter": "POSITIVE",
                "studies_json": '[{"StudyInstanceUID":"1.2.3","PatientName":"DOE^JANE"}]',
            },
            headers={"HX-Request": "true"},
        )
        assert listed.status_code == 200
        assert b"1.2.3.99" in listed.content
        assert b"POSITIVE" in listed.content
        assert b"DOE^JANE" in listed.content
        # A series-level result still carries each row's Study Instance UID,
        # so chaining straight into List SR reports from here works too.
        assert b'data-find-follow="sr_series"' in listed.content
    finally:
        server.shutdown()


def test_combine_series_runs_study_and_series_find_in_one_call() -> None:
    """"Also search series" on the main Study query chains straight into a
    per-study Series drill — one submission, not Study-query-then-List-series.
    """
    port = _free_port()

    def handle_find(event):
        identifier = event.identifier
        level = str(getattr(identifier, "QueryRetrieveLevel", ""))
        description = str(getattr(identifier, "SeriesDescription", "") or "")
        ds = Dataset()
        ds.QueryRetrieveLevel = level
        ds.StudyInstanceUID = str(getattr(identifier, "StudyInstanceUID", "") or "1.2.3")
        if level == "SERIES" and description == "POSITIVE":
            ds.SeriesInstanceUID = "1.2.3.99"
            ds.SeriesDescription = "POSITIVE"
            yield 0xFF00, ds
        elif level == "SERIES":
            pass
        else:
            ds.PatientName = "DOE^JANE"
            ds.StudyDate = "20261110"
            ds.ModalitiesInStudy = "DX"
            yield 0xFF00, ds
        yield 0x0000, None

    server = _start_scp("QR_SCP", port, [(evt.EVT_C_FIND, handle_find)])
    try:
        time.sleep(0.05)
        local = LocalAE(timeout_seconds=5)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        result = CFindAdvancedTool().run(
            local,
            remote,
            {
                "level": "STUDY",
                "values": {"StudyDate": "20261110"},
                "return_keys": ["PatientName", "StudyDate", "ModalitiesInStudy"],
                "combine_series": True,
                "combine_series_description": "POSITIVE",
            },
        )
        assert result.ok, result.summary
        assert len(result.records) == 1
        assert result.records[0]["SeriesDescription"] == "POSITIVE"
        assert result.records[0]["SeriesInstanceUID"] == "1.2.3.99"
        assert result.records[0]["PatientName"] == "DOE^JANE"
        assert result.steps[-2].details.get("kind") == "series_list_combined"
        # Both phases' steps are kept, for full transparency into what ran.
        assert any(step.name == "Association" for step in result.steps[:3])
    finally:
        server.shutdown()


def test_combine_series_via_form(client, store) -> None:
    port = _free_port()

    def handle_find(event):
        identifier = event.identifier
        level = str(getattr(identifier, "QueryRetrieveLevel", ""))
        ds = Dataset()
        ds.QueryRetrieveLevel = level
        ds.StudyInstanceUID = "1.2.3"
        if level == "SERIES":
            ds.SeriesInstanceUID = "1.2.3.99"
            ds.SeriesDescription = "POSITIVE"
        else:
            ds.PatientName = "DOE^JANE"
        yield 0xFF00, ds
        yield 0x0000, None

    server = _start_scp("QR_SCP", port, [(evt.EVT_C_FIND, handle_find)])
    try:
        time.sleep(0.05)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        store.add_remote(remote)
        response = client.post(
            "/tools/c-find-advanced/run",
            data={
                "remote_id": remote.id,
                "level": "STUDY",
                "include": ["PatientName"],
                "key_StudyDate": "20261110",
                "combine_series": "on",
                "combine_series_description": "POSITIVE",
            },
            headers={"HX-Request": "true"},
        )
        assert response.status_code == 200
        assert b"1.2.3.99" in response.content
        assert b"POSITIVE" in response.content
        assert b"DOE^JANE" in response.content
    finally:
        server.shutdown()


def test_combine_series_does_not_chain_when_no_studies_match() -> None:
    port = _free_port()

    def handle_find(event):
        yield 0x0000, None

    server = _start_scp("QR_SCP", port, [(evt.EVT_C_FIND, handle_find)])
    try:
        time.sleep(0.05)
        local = LocalAE(timeout_seconds=5)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        result = CFindAdvancedTool().run(
            local,
            remote,
            {
                "level": "STUDY",
                "values": {"StudyDate": "20261110"},
                "return_keys": ["StudyDate"],
                "combine_series": True,
                "combine_series_description": "POSITIVE",
            },
        )
        assert result.ok, result.summary
        assert result.records == []
        assert result.steps[-1].details.get("kind") is None
    finally:
        server.shutdown()


def test_retrieve_sr_requires_storage_scp() -> None:
    remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=9, retrieve_method="c-move")
    result = CFindAdvancedTool().run(
        LocalAE(ae_title="MICROdicom", timeout_seconds=2),
        remote,
        {
            "follow": "retrieve_sr",
            "_listen_ae": "DICOMM",
            "studies": [{"StudyInstanceUID": "1.2.3", "SeriesInstanceUID": "1.2.3.99", "Modality": "SR"}],
        },
    )
    assert result.ok is False
    assert "Accept C-STORE is off" in result.summary
    assert "DICOMM" in result.summary
    assert "11112" in result.summary
    assert "MICROdicom" in result.summary
    assert "calling AE" in result.summary
    gate = retrieve_storage_gate_message(
        dest_ae="DICOMM",
        port=11112,
        calling_ae="MICROdicom",
        enabled=False,
        running=False,
    )
    assert gate is not None
    assert "not to a viewer" in gate


def test_retrieve_sr_form_links_local_ae(client, store) -> None:
    remote = RemoteNode(name="Move only", ae_title="TEST_SCP", host="127.0.0.1", port=11112, retrieve_method="c-move")
    store.add_remote(remote)
    identity = VirtualAE(name="MicroDicom", ae_title="MicroDicom")
    store.add_identity(identity)
    html = client.post(
        "/tools/c-find-advanced/run",
        data={
            "remote_id": remote.id,
            "identity_id": identity.id,
            "follow": "retrieve_sr",
            "studies_json": '[{"StudyInstanceUID":"1.2.3","SeriesInstanceUID":"1.2.3.99","Modality":"SR"}]',
        },
        headers={"HX-Request": "true"},
    )
    assert html.status_code == 200
    assert b"Accept C-STORE is off" in html.content
    assert b"DICOMM" in html.content
    assert b"MicroDicom" in html.content
    assert b"Open Local DICOM AE" in html.content
    assert b'href="/config/local"' in html.content


def test_retrieve_sr_parses_content_sequence(store) -> None:
    storage_port = _free_port()
    move_port = _free_port()
    report = make_radiology_sr()

    def handle_move(event):
        yield "127.0.0.1", storage_port, {"contexts": [build_context(str(report.SOPClassUID))]}
        yield 1
        yield 0xFF00, report

    move_ae = AE(ae_title="QR_SCP")
    move_ae.add_supported_context(StudyRootQueryRetrieveInformationModelMove)
    move_server = move_ae.start_server(
        ("127.0.0.1", move_port),
        block=False,
        evt_handlers=[(evt.EVT_C_MOVE, handle_move)],
    )
    store.save_local(
        LocalAE(
            ae_title="DICOMM",
            host="127.0.0.1",
            port=storage_port,
            timeout_seconds=5,
            storage_scp_enabled=True,
        )
    )
    scp = WorklistSCP(store)
    scp.start()
    assert scp.running, scp.last_error
    try:
        time.sleep(0.05)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=move_port)
        result = CFindAdvancedTool().run(
            store.load().local,
            remote,
            {
                "follow": "retrieve_sr",
                "studies": [
                    {
                        "StudyInstanceUID": "1.2.3",
                        "SeriesInstanceUID": "1.2.3.99",
                        "Modality": "SR",
                        "PatientName": "DOE^JANE",
                    }
                ],
                "_listen_ae": "DICOMM",
                "_storage_enabled": True,
                "_storage_running": True,
            },
        )
        assert result.ok, result.summary
        assert result.records[0]["DocumentTitle"] == "Radiology Report"
        assert result.records[0]["Findings"] == "No acute osseous abnormality."
        assert result.records[0]["Impression"] == "Normal CT chest."
        assert "No acute osseous abnormality." in result.records[0]["sr_text"]
        names = [item["name"] for item in result.records[0]["sr_items"]]
        assert "Finding" in names
        assert result.steps[1].details.get("kind") == "sr_content"
    finally:
        scp.stop()
        move_server.shutdown()


def test_retrieve_sr_continues_after_a_failed_series(store) -> None:
    storage_port = _free_port()
    move_port = _free_port()
    first = make_radiology_sr(series_uid="1.2.3.99")
    second = make_radiology_sr(series_uid="1.2.3.100")
    calls = {"n": 0}

    def handle_move(event):
        calls["n"] += 1
        identifier = event.identifier
        series = str(getattr(identifier, "SeriesInstanceUID", "") or "")
        if series.endswith(".100"):
            yield 0xA702
            return
        report = first if series.endswith(".99") else second
        yield "127.0.0.1", storage_port, {"contexts": [build_context(str(report.SOPClassUID))]}
        yield 1
        yield 0xFF00, report

    move_ae = AE(ae_title="QR_SCP")
    move_ae.add_supported_context(StudyRootQueryRetrieveInformationModelMove)
    move_server = move_ae.start_server(
        ("127.0.0.1", move_port),
        block=False,
        evt_handlers=[(evt.EVT_C_MOVE, handle_move)],
    )
    store.save_local(
        LocalAE(
            ae_title="DICOMM",
            host="127.0.0.1",
            port=storage_port,
            timeout_seconds=5,
            storage_scp_enabled=True,
        )
    )
    scp = WorklistSCP(store)
    scp.start()
    assert scp.running, scp.last_error
    try:
        time.sleep(0.05)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=move_port)
        result = CFindAdvancedTool().run(
            store.load().local,
            remote,
            {
                "follow": "retrieve_sr",
                "studies": [
                    {
                        "StudyInstanceUID": "1.2.3",
                        "SeriesInstanceUID": "1.2.3.99",
                        "Modality": "SR",
                    },
                    {
                        "StudyInstanceUID": "1.2.3",
                        "SeriesInstanceUID": "1.2.3.100",
                        "Modality": "SR",
                    },
                    {
                        "StudyInstanceUID": "1.2.3",
                        "SeriesInstanceUID": "1.2.3.101",
                        "Modality": "SR",
                    },
                ],
                "_listen_ae": "DICOMM",
                "_storage_enabled": True,
                "_storage_running": True,
            },
        )
        assert result.ok, result.summary
        assert len(result.records) >= 1
        assert result.records[0]["SeriesInstanceUID"] == "1.2.3.99"
        assert result.steps[1].details.get("failed_moves") == 1
        assert "series failed" in result.summary
        assert "of" in result.summary
    finally:
        scp.stop()
        move_server.shutdown()


def test_follow_form_keeps_every_study_when_uid_field_is_set() -> None:
    options = options_from_form(
        {
            "level": "STUDY",
            "follow": "sr_series",
            "key_StudyInstanceUID": "1.2.10",
            "studies_json": json.dumps(
                [
                    {"StudyInstanceUID": "1.2.10", "PatientName": "A^ONE"},
                    {"StudyInstanceUID": "1.2.11", "PatientName": "B^TWO"},
                    {"StudyInstanceUID": "1.2.12", "PatientName": "C^THREE"},
                ]
            ),
        }
    )
    assert options["values"]["StudyInstanceUID"] == "1.2.10"
    assert [row["StudyInstanceUID"] for row in options["studies"]] == ["1.2.10", "1.2.11", "1.2.12"]


def test_list_sr_queries_every_study_not_the_form_uid() -> None:
    port = _free_port()
    seen: list[str] = []

    def handle_find(event):
        identifier = event.identifier
        uid = str(getattr(identifier, "StudyInstanceUID", "") or "")
        seen.append(uid)
        ds = Dataset()
        ds.QueryRetrieveLevel = str(getattr(identifier, "QueryRetrieveLevel", "") or "SERIES")
        ds.StudyInstanceUID = uid or "1.2.10"
        ds.SeriesInstanceUID = f"{ds.StudyInstanceUID}.99"
        ds.Modality = "SR"
        ds.SeriesDescription = "Report"
        yield 0xFF00, ds
        yield 0x0000, None

    server = _start_scp("QR_SCP", port, [(evt.EVT_C_FIND, handle_find)])
    try:
        time.sleep(0.05)
        local = LocalAE(timeout_seconds=5)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        result = CFindAdvancedTool().run(
            local,
            remote,
            {
                "follow": "sr_series",
                "values": {"StudyInstanceUID": "1.2.10"},
                "studies": [
                    {"StudyInstanceUID": "1.2.10", "PatientName": "A^ONE"},
                    {"StudyInstanceUID": "1.2.11", "PatientName": "B^TWO"},
                    {"StudyInstanceUID": "1.2.12", "PatientName": "C^THREE"},
                ],
            },
        )
        assert result.ok, result.summary
        assert len(result.records) == 3
        assert seen.count("1.2.10") >= 1
        assert seen.count("1.2.11") >= 1
        assert seen.count("1.2.12") >= 1
        assert {row["PatientName"] for row in result.records} == {"A^ONE", "B^TWO", "C^THREE"}
        assert "from 3 studies" in result.summary
    finally:
        server.shutdown()


def test_retrieve_sr_all_reports_when_scp_allows_one_move_per_association(store) -> None:
    storage_port = _free_port()
    move_port = _free_port()
    reports = []
    for index, study in enumerate(("1.2.10", "1.2.11", "1.2.12")):
        report = make_radiology_sr(study_uid=study, series_uid=f"{study}.99")
        report.PatientName = f"PATIENT^{index}"
        report.PatientID = f"10{index}"
        report.AccessionNumber = f"ACC{index}"
        report.ContentSequence[1].TextValue = f"Impression {index}"
        reports.append(report)
    by_series = {str(item.SeriesInstanceUID): item for item in reports}
    moves_on_assoc: dict[int, int] = {}
    associations = {"n": 0}

    def handle_move(event):
        key = id(event.assoc)
        if key not in moves_on_assoc:
            associations["n"] += 1
        count = moves_on_assoc.get(key, 0)
        moves_on_assoc[key] = count + 1
        if count >= 1:
            yield 0xA702
            return
        series = str(getattr(event.identifier, "SeriesInstanceUID", "") or "")
        report = by_series[series]
        yield "127.0.0.1", storage_port, {"contexts": [build_context(str(report.SOPClassUID))]}
        yield 1
        yield 0xFF00, report

    move_ae = AE(ae_title="QR_SCP")
    move_ae.add_supported_context(StudyRootQueryRetrieveInformationModelMove)
    move_server = move_ae.start_server(
        ("127.0.0.1", move_port),
        block=False,
        evt_handlers=[(evt.EVT_C_MOVE, handle_move)],
    )
    store.save_local(
        LocalAE(
            ae_title="DICOMM",
            host="127.0.0.1",
            port=storage_port,
            timeout_seconds=5,
            storage_scp_enabled=True,
        )
    )
    scp = WorklistSCP(store)
    scp.start()
    assert scp.running, scp.last_error
    try:
        time.sleep(0.05)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=move_port)
        result = CFindAdvancedTool().run(
            store.load().local,
            remote,
            {
                "follow": "retrieve_sr",
                "studies": [
                    {
                        "StudyInstanceUID": str(item.StudyInstanceUID),
                        "SeriesInstanceUID": str(item.SeriesInstanceUID),
                        "Modality": "SR",
                        "PatientName": str(item.PatientName),
                    }
                    for item in reports
                ],
                "_listen_ae": "DICOMM",
                "_storage_enabled": True,
                "_storage_running": True,
            },
        )
        assert result.ok, result.summary
        assert len(result.records) == 3, result.summary
        assert associations["n"] >= 3
        assert {row["PatientName"] for row in result.records} == {
            "PATIENT^0",
            "PATIENT^1",
            "PATIENT^2",
        }
        assert "Retrieved 3 of 3" in result.summary
        assert result.steps[1].details.get("count") == 3
        assert result.steps[1].details.get("requested") == 3
    finally:
        scp.stop()
        move_server.shutdown()


def test_retrieve_sr_html_shows_findings_cards(client, store, app) -> None:
    storage_port = _free_port()
    move_port = _free_port()
    report = make_radiology_sr()

    def handle_move(event):
        yield "127.0.0.1", storage_port, {"contexts": [build_context(str(report.SOPClassUID))]}
        yield 1
        yield 0xFF00, report

    move_ae = AE(ae_title="QR_SCP")
    move_ae.add_supported_context(StudyRootQueryRetrieveInformationModelMove)
    move_server = move_ae.start_server(
        ("127.0.0.1", move_port),
        block=False,
        evt_handlers=[(evt.EVT_C_MOVE, handle_move)],
    )
    store.save_local(
        LocalAE(
            ae_title="DICOMM",
            host="127.0.0.1",
            port=storage_port,
            timeout_seconds=5,
            storage_scp_enabled=True,
        )
    )
    app.state.mwl_scp.restart()
    assert app.state.mwl_scp.running, app.state.mwl_scp.last_error
    try:
        time.sleep(0.05)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=move_port)
        store.add_remote(remote)
        html = client.post(
            "/tools/c-find-advanced/run",
            data={
                "remote_id": remote.id,
                "follow": "retrieve_sr",
                "studies_json": (
                    '[{"StudyInstanceUID":"1.2.3","SeriesInstanceUID":"1.2.3.99",'
                    '"Modality":"SR","PatientName":"DOE^JANE"}]'
                ),
                "sr_include_findings": "on",
                "sr_include_impression": "on",
            },
            headers={"HX-Request": "true"},
        )
        assert html.status_code == 200
        assert b"Structured Report contents" in html.content
        assert b"find-sr-card" in html.content
        assert b"<h4>Findings</h4>" in html.content
        assert b"<h4>Impression</h4>" in html.content
        assert b"No acute osseous abnormality." in html.content
        assert b"data-find-back" in html.content
        assert b"data-find-sr-search" in html.content
        assert b'data-sr-index="0"' in html.content
        assert b"Content Sequence" in html.content
        assert b"<textarea hidden data-find-export>" in html.content
        assert b'data-find-export-hint' in html.content
    finally:
        move_server.shutdown()


def test_retrieve_sr_findings_and_impression_are_individually_selectable(client, store, app) -> None:
    """Findings and Impression should be droppable independently — unchecking one
    removes its column, its card section, and its key from the JSON/CSV export,
    without touching the other.
    """
    storage_port = _free_port()
    move_port = _free_port()
    report = make_radiology_sr()

    def handle_move(event):
        yield "127.0.0.1", storage_port, {"contexts": [build_context(str(report.SOPClassUID))]}
        yield 1
        yield 0xFF00, report

    move_ae = AE(ae_title="QR_SCP")
    move_ae.add_supported_context(StudyRootQueryRetrieveInformationModelMove)
    move_server = move_ae.start_server(
        ("127.0.0.1", move_port),
        block=False,
        evt_handlers=[(evt.EVT_C_MOVE, handle_move)],
    )
    store.save_local(
        LocalAE(
            ae_title="DICOMM",
            host="127.0.0.1",
            port=storage_port,
            timeout_seconds=5,
            storage_scp_enabled=True,
        )
    )
    app.state.mwl_scp.restart()
    assert app.state.mwl_scp.running, app.state.mwl_scp.last_error
    try:
        time.sleep(0.05)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=move_port)
        store.add_remote(remote)
        html = client.post(
            "/tools/c-find-advanced/run",
            data={
                "remote_id": remote.id,
                "follow": "retrieve_sr",
                "studies_json": (
                    '[{"StudyInstanceUID":"1.2.3","SeriesInstanceUID":"1.2.3.99",'
                    '"Modality":"SR","PatientName":"DOE^JANE"}]'
                ),
                "sr_include_findings": "on",
                # sr_include_impression intentionally omitted (unchecked)
            },
            headers={"HX-Request": "true"},
        )
        assert html.status_code == 200
        assert b"<h4>Findings</h4>" in html.content
        assert b"<h4>Impression</h4>" not in html.content
        assert b"No acute osseous abnormality." in html.content
        assert b"Normal CT chest." not in html.content
        assert b'title="Impression"' not in html.content
        # excluded from the raw Content Sequence tree too, not just the summary card
        assert b">Impression<" not in html.content
    finally:
        move_server.shutdown()


def test_the_query_page_uses_menus_and_a_table_of_fields(client: TestClient, store: ConfigStore, remote: RemoteNode) -> None:
    """The 0.14 layout: a period menu, a modality dropdown and one shortcuts menu, not rows of buttons."""
    page = client.get("/tools/c-find-advanced").text
    # Study Date: one menu in place of six preset buttons, with the date boxes only for a custom range
    assert "data-date-preset-select" in page and 'data-date-preset="' not in page
    for option in ('value="any">Any date', 'value="today">Today', 'value="yesterday">Yesterday', 'value="7">Last 7 days', 'value="30">Last 30 days', 'value="month">This month', 'value="custom">Date range'):
        assert option in page, option
    assert "data-find-date-range hidden" in page
    # Modalities: a dropdown that holds every code, without the "+7 more" button
    assert 'class="find-multi" data-find-modality-chips' in page and "data-find-modality-more-toggle" not in page
    for code in ("CR", "CT", "DX", "MG", "MR", "NM", "OT", "PT", "RF", "SC", "SR", "US", "XA"):
        assert f'data-modality-chip' in page and f'value="{code}"' in page
    # The shortcuts: one menu with the four modes the script knows
    for mode in ("defaults", "all", "sr", "clear"):
        assert f'<option value="{mode}">' in page
    # Each key is a table row; only the checkbox and name are a label, the value box has its own name
    assert '<div\n        class="find-key"' in page and 'class="find-key-head"' in page
    assert 'aria-label="Match Accession Number"' in page and 'class="find-key-header"' in page
    # The long help text is a tooltip, not a paragraph that opens and closes
    assert "data-find-help-toggle" not in page and 'class="tip"' in page


def test_the_query_form_still_posts_the_same_fields(client: TestClient, store: ConfigStore, remote: RemoteNode) -> None:
    page = client.get("/tools/c-find-advanced").text
    for name in ("remote_id", "level", "include", "key_StudyDate", "key_AccessionNumber", "key_ModalitiesInStudy", "combine_series", "combine_series_description", "sr_include_findings", "sr_include_impression", "date_preset", "follow", "studies_json", "max_records"):
        assert f'name="{name}"' in page, name
