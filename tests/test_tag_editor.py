from __future__ import annotations

import socket
import time

import pytest
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, generate_uid
from pynetdicom import AE, evt
from pynetdicom.presentation import build_context
from pynetdicom.sop_class import (
    SecondaryCaptureImageStorage,
    StudyRootQueryRetrieveInformationModelFind,
    StudyRootQueryRetrieveInformationModelMove,
)

from app.models import LocalAE, RemoteNode
from app.mwl_scp import WorklistSCP
from app.tools.tag_editor import (
    FINAL_SIGN_TIMESTAMP_TAG,
    LAST_COMPOSED_BY_TAG,
    TagEditorTool,
    _build_seed_instance,
    to_dicom_dt,
)


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _make_instance(
    *,
    study_uid: str = "1.2.3",
    final_sign_timestamp: str | None = "20260902084152.000000",
    last_composed_by: str | None = "467850@24",
) -> Dataset:
    ds = Dataset()
    ds.SOPClassUID = SecondaryCaptureImageStorage
    ds.SOPInstanceUID = generate_uid()
    ds.StudyInstanceUID = study_uid
    ds.SeriesInstanceUID = "1.2.3.99"
    ds.Modality = "CT"
    if final_sign_timestamp is not None:
        block = ds.private_block(FINAL_SIGN_TIMESTAMP_TAG[0], "ELSCINT1", create=True)
        block.add_new(FINAL_SIGN_TIMESTAMP_TAG[1] & 0xFF, "DT", final_sign_timestamp)
    if last_composed_by is not None:
        block = ds.private_block(LAST_COMPOSED_BY_TAG[0], "ELSCINT1", create=True)
        block.add_new(LAST_COMPOSED_BY_TAG[1] & 0xFF, "LO", last_composed_by)
    ds.file_meta = FileMetaDataset()
    ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    ds.file_meta.MediaStorageSOPClassUID = ds.SOPClassUID
    ds.file_meta.MediaStorageSOPInstanceUID = ds.SOPInstanceUID
    return ds


def _start_move_scp(port: int, storage_port: int, instances: list[Dataset]):
    """A fake PACS: C-MOVEs the given instances back to us, and can accept C-STORE."""
    received: list[Dataset] = []

    def handle_move(event):
        yield "127.0.0.1", storage_port, {
            "contexts": [build_context(str(ds.SOPClassUID)) for ds in instances]
        }
        yield len(instances)
        for ds in instances:
            yield 0xFF00, ds

    def handle_store(event):
        received.append(event.dataset)
        return 0x0000

    move_ae = AE(ae_title="QR_SCP")
    move_ae.add_supported_context(StudyRootQueryRetrieveInformationModelMove)
    move_ae.add_supported_context(SecondaryCaptureImageStorage)
    server = move_ae.start_server(
        ("127.0.0.1", port),
        block=False,
        evt_handlers=[(evt.EVT_C_MOVE, handle_move), (evt.EVT_C_STORE, handle_store)],
    )
    return server, received


def _local_ae(store, storage_port: int) -> LocalAE:
    local = LocalAE(
        ae_title="DICOMM",
        host="127.0.0.1",
        port=storage_port,
        timeout_seconds=5,
        storage_scp_enabled=True,
    )
    store.save_local(local)
    return local


def test_to_dicom_dt_converts_datetime_local_input() -> None:
    assert to_dicom_dt("2026-09-02T08:41:52") == "20260902084152.000000"
    assert to_dicom_dt("2026-09-02T08:41:52.5") == "20260902084152.500000"


def test_to_dicom_dt_rejects_empty() -> None:
    with pytest.raises(ValueError):
        to_dicom_dt("")


def test_fetch_requires_study_uid() -> None:
    remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=9)
    result = TagEditorTool().run(LocalAE(ae_title="DICOMM"), remote, {"action": "fetch"})
    assert result.ok is False
    assert "Study Instance UID is required" in result.summary


def test_push_requires_at_least_one_new_value(store) -> None:
    local = _local_ae(store, _free_port())
    remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=9)
    result = TagEditorTool().run(
        local,
        remote,
        {
            "action": "push",
            "study_uid": "1.2.3",
            "_listen_ae": "DICOMM",
            "_storage_enabled": True,
            "_storage_running": True,
        },
    )
    assert result.ok is False
    assert "Enter at least one new value" in result.summary


def test_gate_blocks_when_storage_scp_disabled() -> None:
    remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=9, retrieve_method="c-move")
    result = TagEditorTool().run(
        LocalAE(ae_title="DICOMM", timeout_seconds=2),
        remote,
        {"action": "fetch", "study_uid": "1.2.3", "_listen_ae": "DICOMM"},
    )
    assert result.ok is False
    assert "Accept C-STORE is off" in result.summary


def test_fetch_reads_current_tag_values(store) -> None:
    storage_port = _free_port()
    move_port = _free_port()
    instance = _make_instance()
    move_server, _received = _start_move_scp(move_port, storage_port, [instance])
    local = _local_ae(store, storage_port)
    scp = WorklistSCP(store)
    scp.start()
    assert scp.running, scp.last_error
    try:
        time.sleep(0.05)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=move_port)
        result = TagEditorTool().run(
            local,
            remote,
            {
                "action": "fetch",
                "study_uid": "1.2.3",
                "_listen_ae": "DICOMM",
                "_storage_enabled": True,
                "_storage_running": True,
            },
        )
        assert result.ok, result.summary
        assert len(result.records) == 1
        assert result.records[0]["final_sign_timestamp"] == "20260902084152.000000"
        assert result.records[0]["last_composed_by"] == "467850@24"
    finally:
        scp.stop()
        move_server.shutdown()


def test_push_overwrites_existing_tags_and_stores_back(store) -> None:
    storage_port = _free_port()
    move_port = _free_port()
    instance = _make_instance()
    move_server, received = _start_move_scp(move_port, storage_port, [instance])
    local = _local_ae(store, storage_port)
    scp = WorklistSCP(store)
    scp.start()
    assert scp.running, scp.last_error
    try:
        time.sleep(0.05)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=move_port)
        result = TagEditorTool().run(
            local,
            remote,
            {
                "action": "push",
                "study_uid": "1.2.3",
                "final_sign_timestamp": "2026-09-02T10:15:30",
                "last_composed_by": "999999@24",
                "_listen_ae": "DICOMM",
                "_storage_enabled": True,
                "_storage_running": True,
            },
        )
        assert result.ok, result.summary
        assert result.records[0]["store"] == "stored"
        assert result.records[0]["edited"] == (
            "Tamar Report Final Sign Timestamp, Tamar Report Study Last Composed By"
        )
        time.sleep(0.05)
        assert len(received) == 1
        pushed = received[0]
        assert str(pushed[FINAL_SIGN_TIMESTAMP_TAG].value).strip() == "20260902101530.000000"
        assert str(pushed[LAST_COMPOSED_BY_TAG].value).strip() == "999999@24"
        # The rest of the instance travels through untouched.
        assert str(pushed.SOPInstanceUID) == str(instance.SOPInstanceUID)
    finally:
        scp.stop()
        move_server.shutdown()


def test_push_never_creates_a_tag_that_was_never_there(store) -> None:
    storage_port = _free_port()
    move_port = _free_port()
    # This instance never had Last Composed By at all.
    instance = _make_instance(last_composed_by=None)
    move_server, received = _start_move_scp(move_port, storage_port, [instance])
    local = _local_ae(store, storage_port)
    scp = WorklistSCP(store)
    scp.start()
    assert scp.running, scp.last_error
    try:
        time.sleep(0.05)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=move_port)
        result = TagEditorTool().run(
            local,
            remote,
            {
                "action": "push",
                "study_uid": "1.2.3",
                "final_sign_timestamp": "2026-09-02T10:15:30",
                "last_composed_by": "999999@24",
                "_listen_ae": "DICOMM",
                "_storage_enabled": True,
                "_storage_running": True,
            },
        )
        assert result.ok, result.summary
        assert "Tamar Report Final Sign Timestamp" in result.records[0]["edited"]
        assert "Tamar Report Study Last Composed By" not in result.records[0]["edited"]
        assert "not present" in result.records[0]["skipped"]
        time.sleep(0.05)
        assert len(received) == 1
        pushed = received[0]
        assert str(pushed[FINAL_SIGN_TIMESTAMP_TAG].value).strip() == "20260902101530.000000"
        assert LAST_COMPOSED_BY_TAG not in pushed
    finally:
        scp.stop()
        move_server.shutdown()


def _start_find_scp(port: int, studies: list[dict[str, str]]):
    def handle_find(event):
        identifier = event.identifier
        accession = str(getattr(identifier, "AccessionNumber", "") or "")
        study_date = str(getattr(identifier, "StudyDate", "") or "")
        for study in studies:
            if study["AccessionNumber"] != accession or study["StudyDate"] != study_date:
                continue
            ds = Dataset()
            ds.QueryRetrieveLevel = "STUDY"
            for key, value in study.items():
                setattr(ds, key, value)
            yield 0xFF00, ds
        yield 0x0000, None

    ae = AE(ae_title="QR_SCP")
    ae.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
    return ae.start_server(
        ("127.0.0.1", port), block=False, evt_handlers=[(evt.EVT_C_FIND, handle_find)]
    )


def test_lookup_requires_accession_and_date() -> None:
    remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=9)
    result = TagEditorTool().run(
        LocalAE(ae_title="DICOMM", timeout_seconds=2),
        remote,
        {"action": "lookup", "accession_number": "ACC1234567"},
    )
    assert result.ok is False
    assert "Accession Number and Study Date are both required" in result.summary


def test_lookup_resolves_a_single_matching_study() -> None:
    port = _free_port()
    server = _start_find_scp(
        port,
        [
            {
                "AccessionNumber": "ACC1234567",
                "StudyDate": "20260902",
                "StudyInstanceUID": "1.2.3.99887766",
                "PatientName": "MADURO-MARTHA^E",
                "PatientID": "57055133",
                "StudyDescription": "CWK",
            }
        ],
    )
    try:
        time.sleep(0.05)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        result = TagEditorTool().run(
            LocalAE(ae_title="DICOMM", timeout_seconds=5),
            remote,
            {
                "action": "lookup",
                "accession_number": "ACC1234567",
                "study_date": "2026-09-02",
            },
        )
        assert result.ok, result.summary
        assert len(result.records) == 1
        assert result.records[0]["StudyInstanceUID"] == "1.2.3.99887766"
        assert "1.2.3.99887766" in result.summary
    finally:
        server.shutdown()


def test_lookup_reports_no_match() -> None:
    port = _free_port()
    server = _start_find_scp(port, [])
    try:
        time.sleep(0.05)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        result = TagEditorTool().run(
            LocalAE(ae_title="DICOMM", timeout_seconds=5),
            remote,
            {
                "action": "lookup",
                "accession_number": "nope",
                "study_date": "2026-09-02",
            },
        )
        assert result.ok is False
        assert "No study matched" in result.summary
    finally:
        server.shutdown()


def test_lookup_does_not_need_storage_scp(store) -> None:
    # Unlike fetch/push, lookup is a plain C-FIND and needs no local Storage SCP.
    port = _free_port()
    server = _start_find_scp(
        port,
        [
            {
                "AccessionNumber": "ACC1",
                "StudyDate": "20260902",
                "StudyInstanceUID": "1.2.3.99887766",
            }
        ],
    )
    try:
        time.sleep(0.05)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        local = LocalAE(ae_title="DICOMM", timeout_seconds=5, storage_scp_enabled=False)
        result = TagEditorTool().run(
            local,
            remote,
            {"action": "lookup", "accession_number": "ACC1", "study_date": "2026-09-02"},
        )
        assert result.ok, result.summary
    finally:
        server.shutdown()


def test_build_seed_instance_blank_variant_has_empty_tags() -> None:
    ds = _build_seed_instance("blank")
    assert str(ds.PatientName) == "ARNPRO^TESTBENCH"
    assert ds[FINAL_SIGN_TIMESTAMP_TAG].value == ""
    assert ds[LAST_COMPOSED_BY_TAG].value == ""


def test_build_seed_instance_absent_variant_has_no_tags() -> None:
    ds = _build_seed_instance("absent")
    assert str(ds.PatientName) == "ARNPRO^TESTBENCH"
    assert FINAL_SIGN_TIMESTAMP_TAG not in ds
    assert LAST_COMPOSED_BY_TAG not in ds


def _start_store_scp(port: int):
    received: list[Dataset] = []

    def handle_store(event):
        received.append(event.dataset)
        return 0x0000

    ae = AE(ae_title="QR_SCP")
    ae.add_supported_context(SecondaryCaptureImageStorage)
    server = ae.start_server(
        ("127.0.0.1", port), block=False, evt_handlers=[(evt.EVT_C_STORE, handle_store)]
    )
    return server, received


def test_seed_test_stores_both_variants_and_needs_no_storage_scp() -> None:
    # Seeding is a plain outbound C-STORE, so it must not depend on Accept
    # C-STORE / the local Storage SCP the way Fetch and Push do.
    port = _free_port()
    server, received = _start_store_scp(port)
    try:
        time.sleep(0.05)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        local = LocalAE(ae_title="DICOMM", timeout_seconds=5, storage_scp_enabled=False)
        result = TagEditorTool().run(local, remote, {"action": "seed_test"})
        assert result.ok, result.summary
        assert len(result.records) == 2
        variants = {record["variant"] for record in result.records}
        assert variants == {"present, blank value", "not present at all"}
        assert all(record["store"] == "stored" for record in result.records)
        study_uids = {record["study_instance_uid"] for record in result.records}
        assert len(study_uids) == 2  # each variant gets its own study, no collision
        time.sleep(0.05)
        assert len(received) == 2
    finally:
        server.shutdown()


def _fetch_seed_variant(store, variant: str):
    storage_port = _free_port()
    move_port = _free_port()
    dataset = _build_seed_instance(variant)
    dataset.StudyInstanceUID = "1.2.3.44556677"
    move_server, _received = _start_move_scp(move_port, storage_port, [dataset])
    local = _local_ae(store, storage_port)
    scp = WorklistSCP(store)
    scp.start()
    assert scp.running, scp.last_error
    try:
        time.sleep(0.05)
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=move_port)
        return TagEditorTool().run(
            local,
            remote,
            {
                "action": "fetch",
                "study_uid": "1.2.3.44556677",
                "_listen_ae": "DICOMM",
                "_storage_enabled": True,
                "_storage_running": True,
            },
        )
    finally:
        scp.stop()
        move_server.shutdown()


def test_fetch_shows_a_present_but_blank_tag_distinctly(store) -> None:
    # Used to display as the same empty cell as an absent tag -- that's exactly
    # the distinction that decides whether Push can do anything at all.
    result = _fetch_seed_variant(store, "blank")
    assert result.ok, result.summary
    assert result.records[0]["final_sign_timestamp"] == "(present, empty)"
    assert result.records[0]["last_composed_by"] == "(present, empty)"


def test_fetch_shows_an_absent_tag_distinctly(store) -> None:
    result = _fetch_seed_variant(store, "absent")
    assert result.ok, result.summary
    assert result.records[0]["final_sign_timestamp"] == "(not present)"
    assert result.records[0]["last_composed_by"] == "(not present)"


def test_page_is_four_steps_with_practice_folded(client, remote) -> None:
    page = client.get("/tools/tag-editor").text
    titles = ["Connect", "Find the study", "Check current values", "Push new values"]
    positions = [page.index(f"</span>{title}</h2>") for title in titles]
    assert positions == sorted(positions)
    # Each action sits in its own step, in the order of the job.
    lookup = page.index('value="lookup"')
    fetch = page.index('value="fetch"')
    push = page.index('value="push"')
    assert positions[1] < lookup < positions[2] < fetch < positions[3] < push
    # Push is the page's one filled button; the others are ghost buttons.
    assert page.count('class="button primary"') == 1
    assert '<details class="panel practice">' in page
    assert page.index('<details class="panel practice">') < page.index('value="seed_test"')
    # Accept C-STORE is off by default, so the caution shows where Fetch is.
    assert "Accept C-STORE is off" in page


def test_page_without_remotes_shows_empty_state(client) -> None:
    page = client.get("/tools/tag-editor").text
    assert "No remote node configured" in page
    assert 'value="push"' not in page
