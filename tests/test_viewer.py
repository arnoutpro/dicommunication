"""The quick viewer opened from Dicomtag Analytics (app/viewer.py, app/routes/viewer.py)."""

from __future__ import annotations

import time

import numpy as np
import pytest
from fastapi.testclient import TestClient
from pydicom.dataset import Dataset

from app import viewer
from app.main import create_app
from app.models import LocalAE, RemoteNode
from app.store import ConfigStore
from app.tools.dicom_preview import PreviewError, render_preview_png
from test_pixel_redact import _free_port, _make_instance, _start_browsable_scp

STUDY = "1.2.826.0.1.3680043.8.498.71"
SERIES = "1.2.826.0.1.3680043.8.498.72"
SOP = "1.2.826.0.1.3680043.8.498.73"
PNG = b"\x89PNG\r\n\x1a\n"


@pytest.fixture(autouse=True)
def _empty_store():
    viewer.VIEWS.clear()
    yield
    viewer.VIEWS.clear()


def _inst(number: int, **kwargs):
    ds = _make_instance(STUDY, SERIES, f"{SOP}.{number}", **kwargs)
    ds.InstanceNumber = str(number)
    return ds


# --- the held series ----------------------------------------------------------


def test_instances_are_ordered_by_instance_number_not_arrival() -> None:
    ordered = viewer.sort_instances([_inst(10), _inst(2), _inst(1)])
    assert [str(ds.InstanceNumber) for ds in ordered] == ["1", "2", "10"]


def test_a_multi_frame_image_counts_one_page_per_frame() -> None:
    _token, view = viewer.VIEWS.put([_inst(1, frames=3), _inst(2)])
    assert view.pages == [(0, 0), (0, 1), (0, 2), (1, 0)]
    assert view.render(2).startswith(PNG)


def test_a_dataset_without_pixels_is_not_a_page() -> None:
    plain = _inst(1)
    del plain.PixelData
    _token, view = viewer.VIEWS.put([plain, _inst(2)])
    assert len(view.pages) == 1


def test_asking_for_a_missing_image_is_an_error_not_a_crash() -> None:
    _token, view = viewer.VIEWS.put([_inst(1)])
    with pytest.raises(PreviewError):
        view.render(5)


def test_a_long_series_is_cut_at_the_limit(monkeypatch) -> None:
    monkeypatch.setattr(viewer, "MAX_VIEW_INSTANCES", 3)
    _token, view = viewer.VIEWS.put([_inst(n) for n in range(1, 6)])
    assert view.truncated and len(view.datasets) == 3
    assert [str(ds.InstanceNumber) for ds in view.datasets] == ["1", "2", "3"]


def test_only_the_newest_few_series_are_kept(monkeypatch) -> None:
    monkeypatch.setattr(viewer, "MAX_VIEWS", 2)
    tokens = [viewer.VIEWS.put([_inst(1)])[0] for _ in range(3)]
    assert viewer.VIEWS.get(tokens[0]) is None
    assert viewer.VIEWS.get(tokens[1]) is not None and viewer.VIEWS.get(tokens[2]) is not None


def test_a_series_is_dropped_after_the_time_limit(monkeypatch) -> None:
    token, _view = viewer.VIEWS.put([_inst(1)])
    monkeypatch.setattr(viewer, "VIEW_TTL_SECONDS", -1)
    assert viewer.VIEWS.get(token) is None


def test_release_drops_a_series_at_once() -> None:
    token, _view = viewer.VIEWS.put([_inst(1)])
    viewer.VIEWS.release([token, "not-a-token", ""])
    assert viewer.VIEWS.get(token) is None


def test_documents_are_not_picked_as_the_first_image_series() -> None:
    rows = [{"Modality": "SR", "SeriesInstanceUID": "a"}, {"Modality": "CT", "SeriesInstanceUID": "b"}]
    assert viewer.first_image_series(rows)["SeriesInstanceUID"] == "b"
    assert viewer.first_image_series([rows[0]])["SeriesInstanceUID"] == "a"
    assert viewer.first_image_series([]) is None


# --- the picture --------------------------------------------------------------


def test_each_frame_of_a_multi_frame_image_is_its_own_picture() -> None:
    ds = _inst(1, rows=4, cols=4, frames=2)
    ramp = np.arange(16, dtype=np.uint8) * 10
    ds.PixelData = np.concatenate([ramp, ramp[::-1]]).tobytes()  # frame 2 runs the other way
    first = render_preview_png(ds, 0)[0]
    second = render_preview_png(ds, 1)[0]
    assert first != second
    with pytest.raises(PreviewError):
        render_preview_png(ds, 2)


def _gradient(photometric: str):
    ds = _inst(1, rows=2, cols=2)
    ds.PhotometricInterpretation = photometric
    ds.PixelData = np.array([0, 50, 100, 200], np.uint8).tobytes()
    return ds


def _pixels(png: bytes) -> list[int]:
    import struct
    import zlib

    pos, idat = 8, b""
    while pos < len(png):
        length, tag = struct.unpack(">I4s", png[pos : pos + 8])
        if tag == b"IDAT":
            idat += png[pos + 8 : pos + 8 + length]
        pos += 12 + length
    raw = zlib.decompress(idat)
    return [raw[1], raw[2], raw[4], raw[5]]  # 2 rows of (filter byte, 2 pixels)


def test_a_monochrome1_image_is_shown_inverted() -> None:
    normal = _pixels(render_preview_png(_gradient("MONOCHROME2"))[0])
    inverted = _pixels(render_preview_png(_gradient("MONOCHROME1"))[0])
    assert inverted == [255 - value for value in normal]


def test_stretch_spreads_the_whole_value_range() -> None:
    ds = _gradient("MONOCHROME2")
    ds.WindowCenter, ds.WindowWidth = 100, 20  # a narrow window crushes most values
    windowed = _pixels(render_preview_png(ds)[0])
    stretched = _pixels(render_preview_png(ds, stretch=True)[0])
    assert stretched == [0, 63, 127, 255]
    assert windowed != stretched


def test_a_ct_window_is_read_after_the_rescale() -> None:
    ds = _gradient("MONOCHROME2")
    ds.RescaleIntercept, ds.RescaleSlope = -100, 1  # stored 0..200 is -100..100
    ds.WindowCenter, ds.WindowWidth = 0, 200
    pixels = _pixels(render_preview_png(ds)[0])
    assert pixels == sorted(pixels) and pixels[0] == 0 and pixels[-1] > 190


# --- the pages ----------------------------------------------------------------


def _token_in(html: str) -> str:
    import re

    return re.search(r'data-viewer-src="[^"]*/view/([A-Za-z0-9_-]+)/"', html).group(1)


def _app(tmp_path, *, storage: bool = True):
    find_port, local_port = _free_port(), _free_port()
    instance = _make_instance(STUDY, SERIES, SOP, rows=8, cols=6)
    server, _received = _start_browsable_scp(find_port, local_port, STUDY, instance)
    store = ConfigStore(tmp_path / "config")
    store.save_local(LocalAE(ae_title="DICOMM", host="127.0.0.1", port=local_port, storage_scp_enabled=storage))
    remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=find_port, retrieve_method="c-move")
    store.add_remote(remote)
    return server, create_app(store), remote


def test_the_result_table_has_a_view_button_for_studies_and_series_only(tmp_path) -> None:
    server, app, remote = _app(tmp_path)
    try:
        with TestClient(app) as client:
            queries = {
                "STUDY": {"include": ["StudyInstanceUID"], "key_StudyDate": "20260101"},
                "SERIES": {"include": ["StudyInstanceUID", "SeriesInstanceUID"], "key_StudyInstanceUID": STUDY},
                "IMAGE": {
                    "include": ["StudyInstanceUID", "SeriesInstanceUID", "SOPInstanceUID"],
                    "key_StudyInstanceUID": STUDY,
                    "key_SeriesInstanceUID": SERIES,
                },
            }
            for level, expected in (("STUDY", True), ("SERIES", True), ("IMAGE", False)):
                data = {"remote_id": remote.id, "level": level, **queries[level]}
                page = client.post("/tools/c-find-advanced/run", data=data, headers={"HX-Request": "true"})
                assert page.status_code == 200, page.text[:300]
                assert ("data-viewer-open" in page.text) is expected, level
                assert ("data-find-viewer-dialog" in page.text) is expected, level
    finally:
        server.shutdown()


def test_open_the_viewer_then_see_the_images(tmp_path) -> None:
    server, app, remote = _app(tmp_path)
    try:
        with TestClient(app) as client:
            opened = client.post("/tools/c-find-advanced/view", data={"remote_id": remote.id, "study_uid": STUDY})
            assert opened.status_code == 200
            html = opened.text
            assert "Test series" in html  # the series list
            assert "is-current" in html
            assert 'data-viewer-count="1"' in html
            # Patient details are there, but hidden until asked for.
            assert "data-viewer-patient hidden" in html
            assert "DOE^JANE" in html and "12345" in html
            assert "Show patient details" in html
            token = _token_in(html)
            image = client.get(f"/tools/c-find-advanced/view/{token}/0.png")
            assert image.status_code == 200 and image.content.startswith(PNG)
            assert image.headers["cache-control"] == "no-store"
            assert client.get(f"/tools/c-find-advanced/view/{token}/0.png?stretch=1").content.startswith(PNG)
            assert client.get(f"/tools/c-find-advanced/view/{token}/9.png").status_code == 422

            client.post("/tools/c-find-advanced/view/release", data={"token": token})
            assert client.get(f"/tools/c-find-advanced/view/{token}/0.png").status_code == 410
    finally:
        server.shutdown()


def test_opening_a_series_row_loads_that_series_and_a_study_lists_the_others(tmp_path) -> None:
    server, app, remote = _app(tmp_path)
    try:
        with TestClient(app) as client:
            data = {"remote_id": remote.id, "study_uid": STUDY, "series_uid": SERIES}
            html = client.post("/tools/c-find-advanced/view", data=data).text
            assert SERIES in html and "data-viewer-stage" in html
            stage = client.post("/tools/c-find-advanced/view/series", data=data)
            assert stage.status_code == 200
            assert "data-viewer-canvas" in stage.text and "<aside" not in stage.text
            assert "Show patient details" in stage.text
    finally:
        server.shutdown()


def test_loading_another_series_lets_go_of_the_previous_one(tmp_path) -> None:
    server, app, remote = _app(tmp_path)
    try:
        with TestClient(app) as client:
            data = {"remote_id": remote.id, "study_uid": STUDY, "series_uid": SERIES}
            html = client.post("/tools/c-find-advanced/view", data=data).text
            old = _token_in(html)
            client.post("/tools/c-find-advanced/view/series", data={**data, "previous": old})
            assert client.get(f"/tools/c-find-advanced/view/{old}/0.png").status_code == 410
    finally:
        server.shutdown()


def test_a_series_that_is_too_big_is_not_retrieved(tmp_path, monkeypatch) -> None:
    server, app, remote = _app(tmp_path)
    monkeypatch.setattr("app.routes.viewer.MAX_VIEW_INSTANCES", 0)
    try:
        with TestClient(app) as client:
            html = client.post("/tools/c-find-advanced/view", data={"remote_id": remote.id, "study_uid": STUDY}).text
            assert "loads at most 0" in html
            assert "data-viewer-canvas" not in html
    finally:
        server.shutdown()


def test_the_viewer_says_so_when_this_computer_cannot_receive_images(tmp_path) -> None:
    server, app, remote = _app(tmp_path, storage=False)
    try:
        with TestClient(app) as client:
            html = client.post("/tools/c-find-advanced/view", data={"remote_id": remote.id, "study_uid": STUDY}).text
            assert "Accept C-STORE" in html
            assert "data-viewer-canvas" not in html
    finally:
        server.shutdown()


def test_the_viewer_needs_a_study_and_a_known_remote(tmp_path) -> None:
    server, app, remote = _app(tmp_path)
    try:
        with TestClient(app) as client:
            assert "no Study Instance UID" in client.post("/tools/c-find-advanced/view", data={"remote_id": remote.id}).text
            assert "Select a remote" in client.post("/tools/c-find-advanced/view", data={"study_uid": STUDY}).text
    finally:
        server.shutdown()


def test_a_series_with_nothing_to_draw_says_so(tmp_path, monkeypatch) -> None:
    server, app, remote = _app(tmp_path)
    monkeypatch.setattr(
        "app.routes.viewer.retrieve_series",
        lambda *args, **kwargs: ([_without_pixels()], None, [], []),
    )
    try:
        with TestClient(app) as client:
            html = client.post("/tools/c-find-advanced/view", data={"remote_id": remote.id, "study_uid": STUDY}).text
            assert "has no picture for this object" in html
            assert "data-viewer-canvas" not in html
    finally:
        server.shutdown()


def _without_pixels():
    ds = _inst(1)
    del ds.PixelData
    return ds


# --- reports, ECGs and the retrieve details ------------------------------------

ECG_SOP = "1.2.840.10008.5.1.4.1.1.9.1.1"


def _ecg(channels: int = 12, samples: int = 1000):
    from pydicom.dataset import FileMetaDataset
    from pydicom.sequence import Sequence
    from pydicom.uid import ExplicitVRLittleEndian

    t = np.arange(samples) / 500
    data = np.stack([(np.sin(2 * np.pi * 1.2 * t) ** 15) * 1000 * (1 + c % 3) for c in range(channels)], axis=1).astype("<i2")
    item = Dataset()
    item.WaveformOriginality = "ORIGINAL"
    item.NumberOfWaveformChannels = channels
    item.NumberOfWaveformSamples = samples
    item.SamplingFrequency = 500
    item.WaveformBitsAllocated = 16
    item.WaveformSampleInterpretation = "SS"
    definitions = []
    for number in range(channels):
        channel = Dataset()
        channel.ChannelSensitivity = 5.0
        channel.ChannelSensitivityCorrectionFactor = 1.0
        channel.ChannelBaseline = 0.0
        channel.WaveformBitsStored = 16
        source = Dataset()
        source.CodeValue, source.CodingSchemeDesignator, source.CodeMeaning = "x", "SCPECG", f"Lead {number + 1}"
        channel.ChannelSourceSequence = Sequence([source])
        definitions.append(channel)
    item.ChannelDefinitionSequence = Sequence(definitions)
    item.WaveformData = data.tobytes()
    ds = Dataset()
    ds.PatientName, ds.PatientID, ds.StudyDate, ds.StudyDescription = "DOE^JANE", "12345", "20260101", "ECG"
    ds.StudyInstanceUID, ds.SeriesInstanceUID, ds.SOPInstanceUID = STUDY, SERIES, f"{SOP}.99"
    ds.SOPClassUID = ECG_SOP
    ds.Modality = "ECG"
    ds.WaveformSequence = Sequence([item])
    ds.file_meta = FileMetaDataset()
    ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    ds.file_meta.MediaStorageSOPClassUID = ds.SOPClassUID
    ds.file_meta.MediaStorageSOPInstanceUID = ds.SOPInstanceUID
    return ds


def _app_with(tmp_path, instance):
    find_port, local_port = _free_port(), _free_port()
    server, _received = _start_browsable_scp(find_port, local_port, STUDY, instance)
    store = ConfigStore(tmp_path / "config")
    store.save_local(LocalAE(ae_title="DICOMM", host="127.0.0.1", port=local_port, storage_scp_enabled=True))
    remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=find_port)
    store.add_remote(remote)
    return server, create_app(store), remote


def test_the_listener_takes_every_kind_of_object_a_pacs_can_hold() -> None:
    from app.storage_sop_classes import ALL_STORAGE_SOP_CLASSES

    accepted = {str(uid) for uid in ALL_STORAGE_SOP_CLASSES}
    assert ECG_SOP in accepted  # ECG: this is what a C-MOVE of an ECG failed on before
    assert "1.2.840.10008.5.1.4.1.1.104.1" in accepted  # encapsulated PDF
    assert "1.2.840.10008.5.1.4.1.1.88.11" in accepted  # SR still there


def test_an_ecg_series_is_drawn_and_the_details_show_what_arrived(tmp_path) -> None:
    server, app, remote = _app_with(tmp_path, _ecg())
    try:
        with TestClient(app) as client:
            html = client.post("/tools/c-find-advanced/view", data={"remote_id": remote.id, "study_uid": STUDY}).text
            assert 'data-viewer-count="1"' in html and "Stretch contrast" not in html
            assert "12-lead ECG Waveform Storage" in html  # in "What arrived" and in the accepted contexts
            assert "Retrieve details" in html and "Associations the PACS made to this computer" in html
            token = _token_in(html)
            image = client.get(f"/tools/c-find-advanced/view/{token}/0.png")
            assert image.status_code == 200 and image.content.startswith(PNG)
    finally:
        server.shutdown()


def test_a_report_series_is_shown_as_text(tmp_path) -> None:
    from test_sr import make_radiology_sr

    server, app, remote = _app_with(tmp_path, make_radiology_sr(study_uid=STUDY, series_uid=SERIES))
    try:
        with TestClient(app) as client:
            html = client.post("/tools/c-find-advanced/view", data={"remote_id": remote.id, "study_uid": STUDY}).text
            assert "No acute osseous abnormality." in html and "Normal CT chest." in html
            assert "data-viewer-canvas" not in html
            assert "data-viewer-patient hidden" in html and "can name the patient" in html
    finally:
        server.shutdown()


def test_an_object_this_computer_refuses_is_named_in_the_details(tmp_path) -> None:
    odd = _ecg()
    odd.SOPClassUID = "1.2.3.4.5.6.7"  # no storage class this listener knows
    odd.file_meta.MediaStorageSOPClassUID = odd.SOPClassUID
    server, app, remote = _app_with(tmp_path, odd)
    try:
        with TestClient(app) as client:
            html = client.post("/tools/c-find-advanced/view", data={"remote_id": remote.id, "study_uid": STUDY}).text
            assert "turned away these SOP Classes" in html and "1.2.3.4.5.6.7" in html
            assert "data-viewer-canvas" not in html
            assert "C-MOVE answer" in html
    finally:
        server.shutdown()


def test_the_c_move_answer_explains_a_vendor_failure_code() -> None:
    details = viewer.retrieve_details(
        local=LocalAE(ae_title="DICOMM", host="127.0.0.1", port=11112),
        remote=RemoteNode(name="pacs", ae_title="QR_SCP", host="10.0.0.1", port=104),
        dest_ae="DICOMM", series_contexts=[], move_contexts=[],
        outcomes=[{"label": "series 1", "count": 0, "error": "C-MOVE status 0xC100", "status": "0xC100", "failed": 1}],
        incoming=[], datasets=[],
    )
    assert details["moves"][0]["hint"].startswith("Unable to process")
    assert details["remote"] == "pacs (QR_SCP at 10.0.0.1:104)"


def test_the_newer_breast_and_other_dictionary_classes_are_accepted_too() -> None:
    from app.storage_sop_classes import ALL_STORAGE_SOP_CLASSES

    accepted = {str(uid) for uid in ALL_STORAGE_SOP_CLASSES}
    assert len(accepted) == len(ALL_STORAGE_SOP_CLASSES)  # none twice
    assert "1.2.840.10008.5.1.4.1.1.13.1.4" in accepted  # Breast Projection X-Ray, for presentation
    assert "1.2.840.10008.5.1.4.1.1.13.1.5" in accepted  # ... for processing
    assert "1.2.840.10008.5.1.4.1.1.30" in accepted  # Parametric Map
    # Not C-STORE classes: a commitment service and a file-only directory.
    assert "1.2.840.10008.1.20.1" not in accepted and "1.2.840.10008.1.3.10" not in accepted


def _render_details(**overrides) -> str:
    from app.routes._shared import templates

    incoming = [
        {
            "calling_ae": "QR_SCP", "address": "10.0.0.1",
            "accepted": [{"sop_class": "CT Image Storage", "uid": "1.2", "transfer_syntax": "Implicit VR Little Endian"}],
            "rejected": [
                {"sop_class": "Presentation LUT SOP Class", "uid": "1.2.840.10008.5.1.1.23", "transfer_syntax": ""},
                {"sop_class": "1.3.46.670589.45.1", "uid": "1.3.46.670589.45.1", "transfer_syntax": ""},
            ],
        }
    ]
    ok = {"label": "series 1", "count": 1, "error": "", "status": "0x0000", "failed": 0, "warning": 0, "remaining": 0, "completed": 1}
    bad = {"label": "series 1", "count": 0, "error": "C-MOVE status 0xC100", "status": "0xC100", "failed": 1}
    details = viewer.retrieve_details(
        local=LocalAE(ae_title="DICOMM", host="127.0.0.1", port=11112),
        remote=RemoteNode(name="pacs", ae_title="QR_SCP", host="10.0.0.1", port=104),
        dest_ae="DICOMM", series_contexts=[], move_contexts=[], incoming=incoming,
        outcomes=[bad] if overrides.get("failed") else [ok],
        datasets=[] if overrides.get("failed") else [_inst(1)],
    )
    return templates.get_template("partials/viewer_details.html").render(details=details, open_details=False)


def test_classes_offered_but_not_needed_are_not_shown_as_errors() -> None:
    html = _render_details()
    assert "1.3.46.670589.45.1" in html and "Presentation LUT SOP Class" in html  # still listed
    assert "Not needed" in html and "Refused" not in html and "row-fail" not in html.split("Associations the PACS")[1]
    assert "arrived in full" in html and "turned away these SOP Classes" not in html


def test_the_same_classes_are_errors_when_the_retrieve_failed() -> None:
    html = _render_details(failed=True)
    assert "turned away these SOP Classes" in html and "Refused" in html and "Not needed" not in html
    assert "<code>0xC100</code>" in html and "Unable to process" in html


def test_a_refused_class_is_an_error_only_when_the_retrieve_fell_short() -> None:
    base = dict(
        local=LocalAE(ae_title="DICOMM", host="127.0.0.1", port=11112),
        remote=RemoteNode(name="pacs", ae_title="QR_SCP", host="10.0.0.1", port=104),
        dest_ae="DICOMM", series_contexts=[], move_contexts=[],
        incoming=[{"calling_ae": "QR_SCP", "address": "10.0.0.1", "accepted": [], "rejected": [{"sop_class": "X", "uid": "1.2"}]}],
    )
    ok = {"label": "series 1", "count": 1, "error": "", "status": "0x0000", "failed": 0, "warning": 0}
    bad = {"label": "series 1", "count": 0, "error": "C-MOVE status 0xC100", "status": "0xC100", "failed": 1}
    assert viewer.retrieve_details(**base, outcomes=[ok], datasets=[_inst(1)])["clean"] is True
    assert viewer.retrieve_details(**base, outcomes=[bad], datasets=[])["clean"] is False
    assert viewer.retrieve_details(**base, outcomes=[ok], datasets=[])["clean"] is False  # nothing arrived


def _render_for_method(*methods: str) -> str:
    """The details panel after a retrieve that went by the given method(s), with no incoming association
    (as with C-GET, where the images come back on the same connection)."""
    from app.routes._shared import templates

    outcomes = [
        {"label": f"series {i}", "count": 1, "error": "", "status": "0x0000", "failed": 0, "warning": 0,
         "remaining": 0, "completed": 1, "method": method}
        for i, method in enumerate(methods, start=1)
    ]
    details = viewer.retrieve_details(
        local=LocalAE(ae_title="DICOMM", host="127.0.0.1", port=11112),
        remote=RemoteNode(name="pacs", ae_title="QR_SCP", host="10.0.0.1", port=104),
        dest_ae="DICOMM", series_contexts=[], move_contexts=[], incoming=[], outcomes=outcomes, datasets=[_inst(1)],
    )
    return templates.get_template("partials/viewer_details.html").render(details=details, open_details=False)


def test_the_details_are_worded_for_c_get_when_c_get_delivered() -> None:
    html = _render_for_method("C-GET")
    assert "C-GET answer" in html and "<code>0x0000</code>" in html
    # None of the C-MOVE wording: no destination to register, and no "made no association" warning
    assert "C-MOVE answer" not in html and "C-MOVE destination" not in html and "made no association" not in html


def test_the_details_keep_the_c_move_wording_when_c_move_delivered() -> None:
    html = _render_for_method("C-MOVE")
    assert "C-MOVE answer" in html and "C-MOVE destination" in html and "made no association" in html


def test_the_details_name_both_methods_when_auto_used_both() -> None:
    html = _render_for_method("C-GET", "C-MOVE")
    assert "C-GET and C-MOVE answer" in html and "C-MOVE destination" in html


def test_the_view_button_is_the_first_column_and_the_others_can_be_moved(tmp_path) -> None:
    import re

    server, app, remote = _app(tmp_path)
    try:
        with TestClient(app) as client:
            data = {"remote_id": remote.id, "level": "STUDY", "include": ["StudyInstanceUID", "PatientName"], "key_StudyDate": "20260101"}
            html = client.post("/tools/c-find-advanced/run", data=data, headers={"HX-Request": "true"}).text
            head = re.search(r"<thead>(.*?)</thead>", html, re.S).group(1)
            cells = re.findall(r"<th([^>]*)>", head)
            assert "find-view-col" in cells[0] and "data-col" not in cells[0]  # View first, and not movable
            assert all('draggable="true"' in cell and "data-col=" in cell for cell in cells[1:])
            row = re.search(r"<tr data-find-row>(.*?)</tr>", html, re.S).group(1)
            assert row.lstrip().startswith('<td class="find-view-col">')  # its button is in the first cell
            assert 'aria-label="Quick view of the images"' in row and "<svg" in row
            assert ">View</button>" not in html  # an icon, not the word
            assert "data-find-columns-reset" in html
    finally:
        server.shutdown()


# --- PDFs -----------------------------------------------------------------------

PDF = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"


def _pdf_instance(data: bytes = PDF):
    from app.pdf_dicom import PdfSource, encapsulate_pdf

    ds = encapsulate_pdf(
        PdfSource(name="report.pdf", data=data), patient_name="DOE^JANE", patient_id="12345", study_uid=STUDY, series_uid=SERIES
    )
    return ds


def test_a_pdf_series_has_its_document_without_the_padding_byte() -> None:
    _token, view = viewer.VIEWS.put([_pdf_instance(PDF + b"x")])  # odd length: DICOM pads it with a zero byte
    assert view.pages == [] and view.pdfs() == [0]
    assert view.pdf_bytes(0) == PDF + b"x"
    with pytest.raises(PreviewError):
        view.pdf_bytes(1)


def test_a_document_that_is_not_a_pdf_is_not_served_as_one() -> None:
    fake = _pdf_instance(b"not really a pdf")
    _token, view = viewer.VIEWS.put([fake])
    with pytest.raises(PreviewError):
        view.pdf_bytes(0)
    cda = _pdf_instance(b"<ClinicalDocument>" + b"x" * 80 + b"</ClinicalDocument>")
    cda.MIMETypeOfEncapsulatedDocument = "text/xml"
    _token, view = viewer.VIEWS.put([cda])
    assert view.pdfs() == []
    with pytest.raises(PreviewError):
        view.raw_payload(0)  # XML is read as text, not served as a file


def test_a_pdf_series_is_shown_in_a_frame_with_the_headers_that_allow_it(tmp_path) -> None:
    server, app, remote = _app_with(tmp_path, _pdf_instance())
    try:
        with TestClient(app) as client:
            html = client.post("/tools/c-find-advanced/view", data={"remote_id": remote.id, "study_uid": STUDY}).text
            assert "<iframe" in html and ".pdf" in html and "data-viewer-canvas" not in html
            assert "Stretch contrast" not in html and "Open PDF 1 in a new tab" in html
            assert "Encapsulated PDF Storage" in html  # in the retrieve details: what arrived
            token = _token_in_pdf(html)
            pdf = client.get(f"/tools/c-find-advanced/view/{token}/0.pdf")
            assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
            assert pdf.headers["content-type"] == "application/pdf"
            assert pdf.headers["x-frame-options"] == "SAMEORIGIN"
            assert pdf.headers["content-security-policy"] == "frame-ancestors 'self'"
            assert pdf.headers["cache-control"] == "no-store" and pdf.headers["x-content-type-options"] == "nosniff"
            assert client.get(f"/tools/c-find-advanced/view/{token}/3.pdf").status_code == 422
            client.post("/tools/c-find-advanced/view/release", data={"token": token})
            assert client.get(f"/tools/c-find-advanced/view/{token}/0.pdf").status_code == 410
            # Every other page keeps the blanket "never framed" headers.
            other = client.get("/tools/c-find-advanced")
            assert other.headers["x-frame-options"] == "DENY" and "frame-ancestors 'none'" in other.headers["content-security-policy"]
    finally:
        server.shutdown()


def _token_in_pdf(html: str) -> str:
    import re

    return re.search(r'/view/([A-Za-z0-9_-]+)/0\.pdf', html).group(1)


def test_a_document_of_another_type_is_read_as_text(tmp_path) -> None:
    cda = _pdf_instance(b"<ClinicalDocument>" + b"hello " * 20 + b"</ClinicalDocument>")
    cda.MIMETypeOfEncapsulatedDocument = "text/xml"
    server, app, remote = _app_with(tmp_path, cda)
    try:
        with TestClient(app) as client:
            html = client.post("/tools/c-find-advanced/view", data={"remote_id": remote.id, "study_uid": STUDY}).text
            assert "text/xml" in html and "&lt;ClinicalDocument&gt;" in html and "<iframe" not in html
    finally:
        server.shutdown()


# --- an object the viewer has no picture for -------------------------------------

def _raw_object():
    from pydicom.dataset import FileMetaDataset
    from pydicom.uid import ExplicitVRLittleEndian

    ds = Dataset()
    ds.PatientName, ds.PatientID, ds.StudyDate = "DOE^JANE", "12345", "20260101"
    ds.StudyInstanceUID, ds.SeriesInstanceUID, ds.SOPInstanceUID = STUDY, SERIES, f"{SOP}.77"
    ds.SOPClassUID = "1.2.840.10008.5.1.4.1.1.66"  # Raw Data Storage
    ds.Modality = "OT"
    ds.ReferringPhysicianName = "SMITH^A"
    ds.add_new(0x00991001, "LO", "ACME RAW")  # private creator
    ds.add_new(0x00991010, "OB", b"<?xml version='1.0'?><ecg><lead name='I'>" + b"1 2 3 " * 30 + b"</lead></ecg>")
    ds.add_new(0x00991011, "OB", PDF + b" " * 60)
    ds.add_new(0x00991012, "OB", bytes(range(200)))
    ds.add_new(0x00991013, "OB", b"\x89PNG\r\n\x1a\n" + b"\x00" * 80)
    ds.file_meta = FileMetaDataset()
    ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    ds.file_meta.MediaStorageSOPClassUID = ds.SOPClassUID
    ds.file_meta.MediaStorageSOPInstanceUID = ds.SOPInstanceUID
    return ds


def test_what_is_inside_a_raw_object_is_sniffed() -> None:
    from app import raw_inspect

    ds = _raw_object()
    kinds = [blob["kind"] for blob in raw_inspect.payloads(ds)]
    assert kinds == ["pdf", "png", "xml", "binary"]  # a document first
    assert raw_inspect.sniff(b"plain words " * 10) == "text"
    assert raw_inspect.sniff(b"PK\x03\x04" + b"0" * 70) == "zip"
    rows, cut = raw_inspect.inventory(ds)
    assert not cut
    by_name = {row["name"]: row for row in rows}
    assert by_name["Patient's Name"]["value"] == "(not shown: identifies a person)"
    assert by_name["Referring Physician's Name"]["value"].startswith("(not shown")
    assert by_name["Modality"]["value"] == "OT"
    assert "DOE" not in repr(rows)


def test_a_raw_object_shows_what_it_holds_and_serves_only_what_a_browser_can_show(tmp_path) -> None:
    server, app, remote = _app_with(tmp_path, _raw_object())
    try:
        with TestClient(app) as client:
            html = client.post("/tools/c-find-advanced/view", data={"remote_id": remote.id, "study_uid": STUDY}).text
            assert "This Raw Data Storage object holds a PDF." in html
            assert "&lt;ecg&gt;" in html  # the XML, as text
            assert "<iframe" in html and "viewer-blob-image" in html
            assert "Binary data the quick viewer cannot show" in html
            assert "DOE" not in html.split("Attributes (")[1]  # not in the attribute list
            token = _token_in_blob(html)
            assert "holds a PDF" in html
            pdf = client.get(f"/tools/c-find-advanced/view/{token}/blob/1")
            assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF") and pdf.headers["x-frame-options"] == "SAMEORIGIN"
            png = client.get(f"/tools/c-find-advanced/view/{token}/blob/3")
            assert png.status_code == 200 and png.headers["content-type"] == "image/png"
            assert "x-frame-options" in png.headers and png.headers["x-frame-options"] == "DENY"  # only a PDF may be framed
            for number in (0, 2, 9):  # xml, binary, missing
                assert client.get(f"/tools/c-find-advanced/view/{token}/blob/{number}").status_code == 422
    finally:
        server.shutdown()


def _token_in_blob(html: str) -> str:
    import re

    return re.search(r"/view/([A-Za-z0-9_-]+)/blob/1", html).group(1)


def test_a_pdf_with_no_mime_type_or_stored_as_base64_is_still_found() -> None:
    import base64

    from app import raw_inspect

    nameless = _pdf_instance()
    del nameless.MIMETypeOfEncapsulatedDocument
    _token, view = viewer.VIEWS.put([nameless])
    assert view.pdfs() == [0] and view.pdf_bytes(0).startswith(b"%PDF")

    raw = _raw_object()
    for tag in (0x00991010, 0x00991011, 0x00991012, 0x00991013):
        del raw[tag]
    raw.add_new(0x00991020, "UT", base64.b64encode(PDF + b" " * 60).decode())
    blobs = raw_inspect.payloads(raw)
    assert [blob["kind"] for blob in blobs] == ["pdf"]
    assert raw_inspect.payload_bytes(raw, 0).startswith(b"%PDF")


# --- Philips private SOP Classes -----------------------------------------------

PHILIPS_CLASS = "1.3.46.670589.2.5.1.1"


def test_philips_private_classes_are_told_apart_and_labelled_as_philips() -> None:
    from app.storage_sop_classes import is_philips_private, sop_class_label

    assert is_philips_private(PHILIPS_CLASS) and is_philips_private("1.3.46.670589.45.1")
    assert not is_philips_private("1.3.46.67058.1") and not is_philips_private("1.2.840.10008.5.1.4.1.1.2")
    assert not is_philips_private("1.3.46.670589")  # the root itself is not a class
    assert sop_class_label(PHILIPS_CLASS, PHILIPS_CLASS) == f"Philips private SOP Class {PHILIPS_CLASS}"
    assert sop_class_label("1.2.840.10008.5.1.4.1.1.2", "CT Image Storage") == "CT Image Storage"
    assert sop_class_label("1.2.3.4", "1.2.3.4") == "1.2.3.4"  # another unknown class stays a bare UID


def test_a_philips_private_object_can_be_moved_here_and_is_labelled(tmp_path) -> None:
    philips = _ecg()
    philips.SOPClassUID = PHILIPS_CLASS
    philips.file_meta.MediaStorageSOPClassUID = PHILIPS_CLASS
    server, app, remote = _app_with(tmp_path, philips)
    try:
        with TestClient(app) as client:
            html = client.post("/tools/c-find-advanced/view", data={"remote_id": remote.id, "study_uid": STUDY}).text
            assert "turned away these SOP Classes" not in html  # it was accepted
            assert "data-viewer-canvas" in html  # and what arrived could be shown
            assert f"Philips private SOP Class {PHILIPS_CLASS}" in html  # in "What arrived" and the accepted contexts
    finally:
        server.shutdown()


def test_a_private_class_from_another_vendor_is_still_refused(tmp_path) -> None:
    other = _ecg()
    other.SOPClassUID = "1.2.826.0.1.3680043.9.7777.1"  # a private root that is not Philips'
    other.file_meta.MediaStorageSOPClassUID = other.SOPClassUID
    server, app, remote = _app_with(tmp_path, other)
    try:
        with TestClient(app) as client:
            html = client.post("/tools/c-find-advanced/view", data={"remote_id": remote.id, "study_uid": STUDY}).text
            assert "turned away these SOP Classes" in html and "1.2.826.0.1.3680043.9.7777.1" in html
            assert "Philips private" not in html
    finally:
        server.shutdown()
