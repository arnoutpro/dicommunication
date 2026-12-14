from __future__ import annotations

import socket

import numpy as np
import pytest
from fastapi.testclient import TestClient
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage
from pynetdicom import AE, evt
from pynetdicom.presentation import build_context
from pynetdicom.sop_class import (
    StudyRootQueryRetrieveInformationModelFind,
    StudyRootQueryRetrieveInformationModelMove,
)

from app.main import create_app
from app.models import LocalAE, RemoteNode
from app.store import ConfigStore
from app.tools.dicom_preview import MAX_PREVIEW_DIM, PreviewError, render_preview_png
from app.tools.redact_engine import RedactionError, parse_region, redact_pixels, verify_redaction


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _make_instance(
    study_uid: str,
    series_uid: str,
    sop_uid: str,
    *,
    rows: int = 4,
    cols: int = 4,
    frames: int = 1,
    samples_per_pixel: int = 1,
    bits: int = 8,
) -> Dataset:
    ds = Dataset()
    ds.PatientName = "DOE^JANE"
    ds.PatientID = "12345"
    ds.PatientBirthDate = "19800101"
    ds.AccessionNumber = "ACC1"
    ds.StudyDescription = "US ABDOMEN"
    ds.StudyInstanceUID = study_uid
    ds.SeriesInstanceUID = series_uid
    ds.SOPInstanceUID = sop_uid
    ds.SOPClassUID = SecondaryCaptureImageStorage
    ds.Modality = "US"
    ds.Rows = rows
    ds.Columns = cols
    ds.BitsAllocated = bits
    ds.BitsStored = bits
    ds.HighBit = bits - 1
    ds.PixelRepresentation = 0
    ds.SamplesPerPixel = samples_per_pixel
    if samples_per_pixel > 1:
        ds.PhotometricInterpretation = "RGB"
        ds.PlanarConfiguration = 0
    else:
        ds.PhotometricInterpretation = "MONOCHROME2"
    if frames > 1:
        ds.NumberOfFrames = frames
    shape = [frames] if frames > 1 else []
    shape += [rows, cols]
    if samples_per_pixel > 1:
        shape += [samples_per_pixel]
    dtype = np.uint16 if bits > 8 else np.uint8
    span = 65501 if bits > 8 else 251
    pixels = (np.arange(int(np.prod(shape)), dtype=dtype) % span + 1).reshape(shape)
    ds.PixelData = pixels.tobytes()
    ds.file_meta = FileMetaDataset()
    ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    ds.file_meta.MediaStorageSOPClassUID = ds.SOPClassUID
    ds.file_meta.MediaStorageSOPInstanceUID = ds.SOPInstanceUID
    return ds


# ---------------------------------------------------------------------------
# Now reached at its plain path, alongside every other tool in the same
# window's navigation — see tests/test_single_app.py for the merged-app
# behavior shared with Dicomtag Analytics/Dicom Anonymizer/Dicom Router.
# ---------------------------------------------------------------------------


def test_pixel_redact_has_its_own_tab(client) -> None:
    response = client.get("/tools/dicom-pixel-redact")
    assert response.status_code == 200
    body = response.text
    assert "Dicom Pixel Redact" in body
    assert 'class="tab-item active"' in body
    # Testbench etc. live under the Dicommunication tab, not this one.
    assert "Testbench" not in body


# ---------------------------------------------------------------------------
# Redaction engine
# ---------------------------------------------------------------------------


def test_parse_region_defaults_and_clamps() -> None:
    region = parse_region("", "", "", "")
    assert (region.x, region.y, region.width, region.height) == (0, 0, 0, 100)
    region = parse_region("-5", "bogus", "10", "0")
    assert (region.x, region.y, region.width, region.height) == (0, 0, 10, 1)


def test_redact_pixels_requires_pixel_data() -> None:
    ds = Dataset()
    with pytest.raises(RedactionError):
        redact_pixels(ds, parse_region(0, 0, 0, 2))


def test_redact_pixels_gray_2d() -> None:
    ds = _make_instance("1.2.3", "1.2.3.4", "1.2.3.4.1", rows=6, cols=4, samples_per_pixel=1)
    region = parse_region(0, 0, 0, 2)
    redact_pixels(ds, region)
    array = ds.pixel_array
    assert array.ndim == 2
    assert (array[0:2, :] == 0).all()
    assert not (array[2:, :] == 0).all()
    assert ds.BurnedInAnnotation == "NO"


def test_verify_redaction_passes_after_redact_and_flags_leftovers() -> None:
    ds = _make_instance("1.2.3", "1.2.3.4", "1.2.3.4.9", rows=6, cols=4, samples_per_pixel=1)
    region = parse_region(0, 0, 0, 2)
    redact_pixels(ds, region)
    assert verify_redaction(ds, region) == ""
    # a region that is larger than what was redacted must be caught
    assert "not blacked out" in verify_redaction(ds, parse_region(0, 0, 0, 4))


def test_verify_redaction_accepts_label_stamp_but_not_other_pixels() -> None:
    ds = _make_instance("1.2.3", "1.2.3.4", "1.2.3.4.10", rows=20, cols=80, samples_per_pixel=1)
    region = parse_region(0, 0, 0, 12)
    redact_pixels(ds, region, "REDACTED")
    assert verify_redaction(ds, region, "REDACTED") == ""
    assert verify_redaction(ds, region, "") != ""  # stamp pixels are not black


def test_verify_redaction_requires_burned_in_annotation_no() -> None:
    ds = _make_instance("1.2.3", "1.2.3.4", "1.2.3.4.11", rows=6, cols=4, samples_per_pixel=3)
    region = parse_region(0, 0, 0, 2)
    redact_pixels(ds, region)
    ds.BurnedInAnnotation = "YES"
    assert "Burned-In" in verify_redaction(ds, region)


def test_redact_pixels_color_2d() -> None:
    ds = _make_instance("1.2.3", "1.2.3.4", "1.2.3.4.2", rows=6, cols=4, samples_per_pixel=3)
    region = parse_region(0, 0, 0, 2)
    redact_pixels(ds, region)
    array = ds.pixel_array
    assert array.ndim == 3
    assert (array[0:2, :, :] == 0).all()
    assert not (array[2:, :, :] == 0).all()
    assert ds.PlanarConfiguration == 0


def test_redact_pixels_gray_multiframe() -> None:
    ds = _make_instance("1.2.3", "1.2.3.4", "1.2.3.4.3", rows=6, cols=4, frames=3, samples_per_pixel=1)
    region = parse_region(0, 0, 0, 2)
    redact_pixels(ds, region)
    array = ds.pixel_array
    assert array.ndim == 3
    assert (array[:, 0:2, :] == 0).all()
    assert not (array[:, 2:, :] == 0).all()


def test_redact_pixels_color_multiframe() -> None:
    ds = _make_instance("1.2.3", "1.2.3.4", "1.2.3.4.4", rows=6, cols=4, frames=2, samples_per_pixel=3)
    region = parse_region(0, 0, 0, 2)
    redact_pixels(ds, region)
    array = ds.pixel_array
    assert array.ndim == 4
    assert (array[:, 0:2, :, :] == 0).all()
    assert not (array[:, 2:, :, :] == 0).all()


def test_redact_pixels_region_confined_to_columns() -> None:
    ds = _make_instance("1.2.3", "1.2.3.4", "1.2.3.4.5", rows=6, cols=6, samples_per_pixel=1)
    region = parse_region(2, 1, 2, 2)
    redact_pixels(ds, region)
    array = ds.pixel_array
    assert (array[1:3, 2:4] == 0).all()
    assert not (array[0, :] == 0).all()
    assert not (array[:, 0] == 0).all()


def test_redact_pixels_with_label_stamps_bright_text_in_the_region() -> None:
    ds = _make_instance("1.2.3", "1.2.3.4", "1.2.3.4.6", rows=120, cols=400, samples_per_pixel=1)
    region = parse_region(0, 0, 0, 100)
    redact_pixels(ds, region, "REDACTED")
    array = ds.pixel_array
    assert (array[0:100, :] == 255).any(), "label should stamp some max-brightness pixels in the region"
    assert not (array[0:100, :] == 255).all(), "label should not fill the whole region solid white"
    assert not (array[100:, :] == 255).any(), "label must stay confined to the redacted region"
    assert ds.BurnedInAnnotation == "NO"


def test_redact_pixels_without_label_leaves_region_solid_black() -> None:
    ds = _make_instance("1.2.3", "1.2.3.4", "1.2.3.4.7", rows=120, cols=400, samples_per_pixel=1)
    region = parse_region(0, 0, 0, 100)
    redact_pixels(ds, region, "")
    array = ds.pixel_array
    assert (array[0:100, :] == 0).all()


def test_redact_pixels_label_dropped_when_region_too_small_to_fit() -> None:
    ds = _make_instance("1.2.3", "1.2.3.4", "1.2.3.4.8", rows=20, cols=20, samples_per_pixel=1)
    region = parse_region(0, 0, 3, 3)
    redact_pixels(ds, region, "A VERY LONG LABEL THAT CANNOT POSSIBLY FIT")
    array = ds.pixel_array
    # Too small to fit even one character: blacked out, nothing stamped — no crash either.
    assert (array[0:3, 0:3] == 0).all()


def test_redact_pixels_label_uses_the_dtype_max_not_255() -> None:
    ds = _make_instance("1.2.3", "1.2.3.4", "1.2.3.4.9", rows=120, cols=400, samples_per_pixel=1, bits=16)
    region = parse_region(0, 0, 0, 100)
    redact_pixels(ds, region, "REDACTED")
    array = ds.pixel_array
    assert array.dtype == np.uint16
    assert (array[0:100, :] == 65535).any()


def test_redact_pixels_with_label_color_image() -> None:
    ds = _make_instance("1.2.3", "1.2.3.4", "1.2.3.4.10", rows=80, cols=300, samples_per_pixel=3)
    region = parse_region(0, 0, 0, 60)
    redact_pixels(ds, region, "PHI")
    array = ds.pixel_array
    assert array.ndim == 3
    assert ((array[0:60, :, :] == 255).all(axis=-1)).any()


# ---------------------------------------------------------------------------
# End-to-end: query + run against real (fake) SCPs, through the HTTP layer
# ---------------------------------------------------------------------------


def _start_find_move_store_scp(
    find_port: int, storage_port: int, study_uid: str, instance: Dataset, image_find: str = "ok"
):
    """image_find: "ok" lists what was stored, "hide" lists nothing, "fail" refuses the Image level query."""
    received: list[Dataset] = []

    def handle_find(event):
        identifier = event.identifier
        if str(getattr(identifier, "QueryRetrieveLevel", "STUDY")) == "STUDY":
            ds = Dataset()
            ds.QueryRetrieveLevel = "STUDY"
            ds.PatientName = "DOE^JANE"
            ds.PatientID = "12345"
            ds.StudyDate = "20260101"
            ds.AccessionNumber = "ACC1"
            ds.StudyDescription = "US ABDOMEN"
            ds.ModalitiesInStudy = "US"
            ds.StudyInstanceUID = study_uid
            yield 0xFF00, ds
        elif str(getattr(identifier, "QueryRetrieveLevel", "")) == "IMAGE":
            if image_find == "fail":
                yield 0xC000, None
                return
            if image_find == "ok":
                for stored in list(received):
                    if str(stored.SeriesInstanceUID) == str(getattr(identifier, "SeriesInstanceUID", "")):
                        row = Dataset()
                        row.QueryRetrieveLevel = "IMAGE"
                        row.StudyInstanceUID = stored.StudyInstanceUID
                        row.SeriesInstanceUID = stored.SeriesInstanceUID
                        row.SOPInstanceUID = stored.SOPInstanceUID
                        yield 0xFF00, row
        yield 0x0000, None

    def handle_move(event):
        yield "127.0.0.1", storage_port, {"contexts": [build_context(str(instance.SOPClassUID))]}
        yield 1
        yield 0xFF00, instance

    def handle_store(event):
        ds = event.dataset
        ds.file_meta = event.file_meta
        received.append(ds)
        return 0x0000

    ae = AE(ae_title="QR_SCP")
    ae.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
    ae.add_supported_context(StudyRootQueryRetrieveInformationModelMove)
    ae.add_supported_context(str(instance.SOPClassUID))
    server = ae.start_server(
        ("127.0.0.1", find_port),
        block=False,
        evt_handlers=[
            (evt.EVT_C_FIND, handle_find),
            (evt.EVT_C_MOVE, handle_move),
            (evt.EVT_C_STORE, handle_store),
        ],
    )
    return server, received


def test_pixel_redact_query_then_run_redacts_and_sends_back(tmp_path) -> None:
    find_port = _free_port()
    local_port = _free_port()
    study_uid = "1.2.826.0.1.3680043.8.498.31223344"
    series_uid = "1.2.826.0.1.3680043.8.498.31223345"
    sop_uid = "1.2.826.0.1.3680043.8.498.31223346"
    instance = _make_instance(study_uid, series_uid, sop_uid, rows=8, cols=6, samples_per_pixel=1)
    server, received = _start_find_move_store_scp(find_port, local_port, study_uid, instance)

    store = ConfigStore(tmp_path / "config")
    store.save_local(LocalAE(ae_title="DICOMM", host="127.0.0.1", port=local_port, storage_scp_enabled=True))
    remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=find_port)
    store.add_remote(remote)
    app = create_app(store)

    try:
        with TestClient(app) as client:
            query = client.post(
                "/tools/dicom-pixel-redact/run",
                data={"action": "query", "remote_id": remote.id, "study_date": "2026-01-01"},
            )
            assert query.status_code == 200
            assert "DOE^JANE" in query.text
            assert 'name="study_date" value="2026-01-01"' in query.text

            run = client.post(
                "/tools/dicom-pixel-redact/run",
                data={
                    "action": "run",
                    "remote_id": remote.id,
                    "level": "STUDY",
                    "study_uid": [study_uid],
                    "region_x": "0",
                    "region_y": "0",
                    "region_width": "0",
                    "region_height": "3",
                    "uid_mode": "new",
                    "destination_remote_id": remote.id,
                },
            )
            assert run.status_code == 200
            assert "Redacted and sent" in run.text, run.text
            assert "blacked out in every one" in run.text
            assert "still on" in run.text  # originals note: same PACS, new SOP UIDs
            assert "all 1 stored instance(s) are listed" in run.text

            assert len(received) == 1
            cleaned = received[0]
            assert str(cleaned.SOPInstanceUID) != sop_uid
            assert cleaned.BurnedInAnnotation == "NO"
            array = cleaned.pixel_array
            assert (array[0:3, :] == 0).all()
            assert not (array[3:, :] == 0).all()
    finally:
        server.shutdown()


def test_pixel_redact_run_same_uid_mode_keeps_original_sop_instance_uid(tmp_path) -> None:
    find_port = _free_port()
    local_port = _free_port()
    study_uid = "1.2.826.0.1.3680043.8.498.41223344"
    series_uid = "1.2.826.0.1.3680043.8.498.41223345"
    sop_uid = "1.2.826.0.1.3680043.8.498.41223346"
    instance = _make_instance(study_uid, series_uid, sop_uid, rows=8, cols=6, samples_per_pixel=1)
    server, received = _start_find_move_store_scp(find_port, local_port, study_uid, instance)

    store = ConfigStore(tmp_path / "config")
    store.save_local(LocalAE(ae_title="DICOMM", host="127.0.0.1", port=local_port, storage_scp_enabled=True))
    remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=find_port)
    store.add_remote(remote)
    app = create_app(store)

    try:
        with TestClient(app) as client:
            run = client.post(
                "/tools/dicom-pixel-redact/run",
                data={
                    "action": "run",
                    "remote_id": remote.id,
                    "level": "STUDY",
                    "study_uid": [study_uid],
                    "region_x": "0",
                    "region_y": "0",
                    "region_width": "0",
                    "region_height": "3",
                    "uid_mode": "same",
                    "destination_remote_id": remote.id,
                },
            )
            assert run.status_code == 200
            assert "Redacted and sent" in run.text, run.text
            assert len(received) == 1
            assert str(received[0].SOPInstanceUID) == sop_uid
    finally:
        server.shutdown()


def test_pixel_redact_run_with_new_series_uid_groups_same_source_series_together(tmp_path) -> None:
    find_port = _free_port()
    local_port = _free_port()
    study_uid = "1.2.826.0.1.3680043.8.498.51223344"
    series_uid = "1.2.826.0.1.3680043.8.498.51223345"
    sop_uid_1 = "1.2.826.0.1.3680043.8.498.51223346"
    sop_uid_2 = "1.2.826.0.1.3680043.8.498.51223347"
    instance1 = _make_instance(study_uid, series_uid, sop_uid_1, rows=8, cols=6, samples_per_pixel=1)
    instance2 = _make_instance(study_uid, series_uid, sop_uid_2, rows=8, cols=6, samples_per_pixel=1)
    received: list[Dataset] = []

    def handle_find(event):
        identifier = event.identifier
        if str(getattr(identifier, "QueryRetrieveLevel", "STUDY")) == "STUDY":
            ds = Dataset()
            ds.QueryRetrieveLevel = "STUDY"
            ds.PatientName = "DOE^JANE"
            ds.PatientID = "12345"
            ds.StudyDate = "20260101"
            ds.AccessionNumber = "ACC1"
            ds.StudyDescription = "US ABDOMEN"
            ds.ModalitiesInStudy = "US"
            ds.StudyInstanceUID = study_uid
            yield 0xFF00, ds
        yield 0x0000, None

    def handle_move(event):
        yield "127.0.0.1", local_port, {"contexts": [build_context(str(instance1.SOPClassUID))]}
        yield 2
        yield 0xFF00, instance1
        yield 0xFF00, instance2

    def handle_store(event):
        ds = event.dataset
        ds.file_meta = event.file_meta
        received.append(ds)
        return 0x0000

    ae = AE(ae_title="QR_SCP")
    ae.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
    ae.add_supported_context(StudyRootQueryRetrieveInformationModelMove)
    ae.add_supported_context(str(instance1.SOPClassUID))
    server = ae.start_server(
        ("127.0.0.1", find_port),
        block=False,
        evt_handlers=[
            (evt.EVT_C_FIND, handle_find),
            (evt.EVT_C_MOVE, handle_move),
            (evt.EVT_C_STORE, handle_store),
        ],
    )

    store = ConfigStore(tmp_path / "config")
    store.save_local(LocalAE(ae_title="DICOMM", host="127.0.0.1", port=local_port, storage_scp_enabled=True))
    remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=find_port)
    store.add_remote(remote)
    app = create_app(store)

    try:
        with TestClient(app) as client:
            run = client.post(
                "/tools/dicom-pixel-redact/run",
                data={
                    "action": "run",
                    "remote_id": remote.id,
                    "level": "STUDY",
                    "study_uid": [study_uid],
                    "region_x": "0",
                    "region_y": "0",
                    "region_width": "0",
                    "region_height": "3",
                    "uid_mode": "same",
                    "new_series_uid": "on",
                    "destination_remote_id": remote.id,
                },
            )
            assert run.status_code == 200
            assert "Redacted and sent" in run.text, run.text
            assert "into 1 new series" in run.text
            assert len(received) == 2
            new_series_1 = str(received[0].SeriesInstanceUID)
            new_series_2 = str(received[1].SeriesInstanceUID)
            # Both instances came from the same original series, so they share
            # one new Series UID instead of getting one each.
            assert new_series_1 == new_series_2
            assert new_series_1 != series_uid
            # A new series forces a new SOP Instance UID too, even though
            # uid_mode="same" was chosen for the (unrelated) SOP UID setting.
            assert str(received[0].SOPInstanceUID) != sop_uid_1
            assert str(received[1].SOPInstanceUID) != sop_uid_2
    finally:
        server.shutdown()


def test_pixel_redact_region_label_reaches_the_sent_image(tmp_path) -> None:
    find_port = _free_port()
    local_port = _free_port()
    study_uid = "1.2.826.0.1.3680043.8.498.61223344"
    series_uid = "1.2.826.0.1.3680043.8.498.61223345"
    sop_uid = "1.2.826.0.1.3680043.8.498.61223346"
    instance = _make_instance(study_uid, series_uid, sop_uid, rows=40, cols=120, samples_per_pixel=1)
    server, received = _start_find_move_store_scp(find_port, local_port, study_uid, instance)

    store = ConfigStore(tmp_path / "config")
    store.save_local(LocalAE(ae_title="DICOMM", host="127.0.0.1", port=local_port, storage_scp_enabled=True))
    remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=find_port)
    store.add_remote(remote)
    app = create_app(store)

    try:
        with TestClient(app) as client:
            run = client.post(
                "/tools/dicom-pixel-redact/run",
                data={
                    "action": "run",
                    "remote_id": remote.id,
                    "level": "STUDY",
                    "study_uid": [study_uid],
                    "region_x": "0",
                    "region_y": "0",
                    "region_width": "0",
                    "region_height": "40",
                    "region_label": "REDACTED",
                    "uid_mode": "new",
                    "destination_remote_id": remote.id,
                },
            )
            assert run.status_code == 200
            assert "Redacted and sent" in run.text, run.text
            assert "REDACTED" in run.text
            assert len(received) == 1
            array = received[0].pixel_array
            # The label is burned in at the pixel data's own max brightness —
            # this only happens if region_label actually reached redact_pixels
            # through the full HTTP route, not just the lower-level function.
            assert (array == 255).any()
    finally:
        server.shutdown()


def test_pixel_redact_run_requires_study_selection() -> None:
    from app.tools.pixel_redact import PixelRedactTool

    tool = PixelRedactTool()
    local = LocalAE(ae_title="DICOMM")
    remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=104)

    result = tool.run(local, remote, {"action": "run", "study_uids": []})
    assert not result.ok
    assert "select" in result.summary.lower()


# ---------------------------------------------------------------------------
# Preview PNG rendering
# ---------------------------------------------------------------------------


def test_render_preview_png_requires_pixel_data() -> None:
    with pytest.raises(PreviewError):
        render_preview_png(Dataset())


def test_render_preview_png_gray_2d_matches_original_dims() -> None:
    ds = _make_instance("1.2.3", "1.2.3.4", "1.2.3.4.20", rows=12, cols=8, samples_per_pixel=1)
    png_bytes, orig_rows, orig_cols, png_rows, png_cols = render_preview_png(ds)
    assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n"
    assert (orig_rows, orig_cols) == (12, 8)
    assert (png_rows, png_cols) == (12, 8)


def test_render_preview_png_color_2d() -> None:
    ds = _make_instance("1.2.3", "1.2.3.4", "1.2.3.4.21", rows=10, cols=10, samples_per_pixel=3)
    png_bytes, orig_rows, orig_cols, png_rows, png_cols = render_preview_png(ds)
    assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n"
    assert (orig_rows, orig_cols) == (10, 10)
    assert (png_rows, png_cols) == (10, 10)


def test_render_preview_png_multiframe_uses_first_frame() -> None:
    ds = _make_instance("1.2.3", "1.2.3.4", "1.2.3.4.22", rows=6, cols=6, frames=3, samples_per_pixel=1)
    png_bytes, orig_rows, orig_cols, png_rows, png_cols = render_preview_png(ds)
    assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n"
    assert (orig_rows, orig_cols) == (6, 6)
    assert (png_rows, png_cols) == (6, 6)


def test_render_preview_png_downscales_large_images() -> None:
    ds = _make_instance("1.2.3", "1.2.3.4", "1.2.3.4.23", rows=2000, cols=1500, samples_per_pixel=1)
    _png_bytes, orig_rows, orig_cols, png_rows, png_cols = render_preview_png(ds)
    assert (orig_rows, orig_cols) == (2000, 1500)
    assert max(png_rows, png_cols) <= MAX_PREVIEW_DIM


# ---------------------------------------------------------------------------
# Preview routes: browse images, then load one as a PNG
# ---------------------------------------------------------------------------


def _start_browsable_scp(find_port: int, storage_port: int, study_uid: str, instance: Dataset):
    series_uid = str(instance.SeriesInstanceUID)
    sop_uid = str(instance.SOPInstanceUID)
    received: list[Dataset] = []

    def handle_find(event):
        identifier = event.identifier
        level = str(getattr(identifier, "QueryRetrieveLevel", "STUDY"))
        if level == "STUDY":
            ds = Dataset()
            ds.QueryRetrieveLevel = "STUDY"
            ds.PatientName = "DOE^JANE"
            ds.PatientID = "12345"
            ds.StudyDate = "20260101"
            ds.AccessionNumber = "ACC1"
            ds.StudyDescription = "US ABDOMEN"
            ds.ModalitiesInStudy = "US"
            ds.StudyInstanceUID = study_uid
            yield 0xFF00, ds
        elif level == "SERIES":
            ds = Dataset()
            ds.QueryRetrieveLevel = "SERIES"
            ds.StudyInstanceUID = study_uid
            ds.SeriesInstanceUID = series_uid
            ds.Modality = "US"
            ds.SeriesNumber = "1"
            ds.SeriesDescription = "Test series"
            ds.NumberOfSeriesRelatedInstances = "1"
            yield 0xFF00, ds
        elif level == "IMAGE":
            ds = Dataset()
            ds.QueryRetrieveLevel = "IMAGE"
            ds.StudyInstanceUID = study_uid
            ds.SeriesInstanceUID = series_uid
            ds.SOPInstanceUID = sop_uid
            ds.InstanceNumber = "1"
            yield 0xFF00, ds
        yield 0x0000, None

    def handle_move(event):
        yield "127.0.0.1", storage_port, {"contexts": [build_context(str(instance.SOPClassUID))]}
        yield 1
        yield 0xFF00, instance

    def handle_store(event):
        ds = event.dataset
        ds.file_meta = event.file_meta
        received.append(ds)
        return 0x0000

    ae = AE(ae_title="QR_SCP")
    ae.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
    ae.add_supported_context(StudyRootQueryRetrieveInformationModelMove)
    ae.add_supported_context(str(instance.SOPClassUID))
    server = ae.start_server(
        ("127.0.0.1", find_port),
        block=False,
        evt_handlers=[
            (evt.EVT_C_FIND, handle_find),
            (evt.EVT_C_MOVE, handle_move),
            (evt.EVT_C_STORE, handle_store),
        ],
    )
    return server, received


def test_pixel_redact_preview_images_requires_a_checked_study(tmp_path) -> None:
    store = ConfigStore(tmp_path / "config")
    store.save_local(LocalAE(ae_title="DICOMM", host="127.0.0.1", port=_free_port(), storage_scp_enabled=True))
    remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=_free_port())
    store.add_remote(remote)
    app = create_app(store)
    with TestClient(app) as client:
        response = client.post(
            "/tools/dicom-pixel-redact/preview-images",
            data={"remote_id": remote.id},
        )
        assert response.status_code == 200
        assert "Check a study" in response.text


def test_pixel_redact_preview_browse_then_load_image(tmp_path) -> None:
    find_port = _free_port()
    local_port = _free_port()
    study_uid = "1.2.826.0.1.3680043.8.498.51223344"
    series_uid = "1.2.826.0.1.3680043.8.498.51223345"
    sop_uid = "1.2.826.0.1.3680043.8.498.51223346"
    instance = _make_instance(study_uid, series_uid, sop_uid, rows=8, cols=6, samples_per_pixel=1)
    server, _received = _start_browsable_scp(find_port, local_port, study_uid, instance)

    store = ConfigStore(tmp_path / "config")
    store.save_local(LocalAE(ae_title="DICOMM", host="127.0.0.1", port=local_port, storage_scp_enabled=True))
    remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=find_port)
    store.add_remote(remote)
    app = create_app(store)

    try:
        with TestClient(app) as client:
            images = client.post(
                "/tools/dicom-pixel-redact/preview-images",
                data={"remote_id": remote.id, "study_uid": [study_uid]},
            )
            assert images.status_code == 200
            assert f"{series_uid}|{sop_uid}" in images.text
            assert "Load image" in images.text

            preview = client.post(
                "/tools/dicom-pixel-redact/preview-image",
                data={
                    "remote_id": remote.id,
                    "study_uid": study_uid,
                    "image": f"{series_uid}|{sop_uid}",
                },
            )
            assert preview.status_code == 200
            assert "data-pixel-redact-preview-canvas" in preview.text
            assert 'data-orig-rows="8"' in preview.text
            assert 'data-orig-cols="6"' in preview.text
            assert "data:image/png;base64," in preview.text
    finally:
        server.shutdown()


def test_pixel_redact_preview_image_requires_a_picked_image(tmp_path) -> None:
    store = ConfigStore(tmp_path / "config")
    store.save_local(LocalAE(ae_title="DICOMM", host="127.0.0.1", port=_free_port(), storage_scp_enabled=True))
    remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=_free_port())
    store.add_remote(remote)
    app = create_app(store)
    with TestClient(app) as client:
        response = client.post(
            "/tools/dicom-pixel-redact/preview-image",
            data={"remote_id": remote.id, "study_uid": "1.2.3"},
        )
        assert response.status_code == 200
        assert "Pick an image" in response.text


def test_retrieve_many_survives_association_dropped_before_first_move(monkeypatch) -> None:
    """Regression: a peer that accepts the association then drops it before
    the first C-MOVE goes out must fail gracefully, not crash the request —
    pynetdicom's send_c_move raises RuntimeError in exactly that case.
    """
    from app.tools import anonymize as anonymize_module  # the retrieve is shared with the Anonymizer
    from app.tools import pixel_redact as pixel_redact_module

    class _FakeAssoc:
        is_established = True
        accepted_contexts = [object()]

        def send_c_move(self, *args, **kwargs):
            raise RuntimeError(
                "The association with a peer SCP must be established before sending a C-MOVE request"
            )

        def release(self):
            pass

        def abort(self):
            pass

    def fake_associate(local, remote, abstract_syntaxes, transfer_syntaxes=None):
        return object(), _FakeAssoc()

    monkeypatch.setattr("app.retrieve.associate", fake_associate)

    local = LocalAE(ae_title="DICOMM")
    remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=104, retrieve_method="c-move")
    datasets, error, _contexts = pixel_redact_module._retrieve_many(local, remote, [{"study_uid": "1.2.3"}], "DICOMM")
    assert datasets == []
    assert error is not None and "RuntimeError" in error


# --- a PACS that closes the association, or refuses a series: nothing may be lost silently ---

_CLEAN_STUDY = "1.2.826.0.1.3680043.8.498.41000"
_CLEAN_SERIES = [f"1.2.826.0.1.3680043.8.498.4{n:04d}" for n in range(1, 5)]


def _start_series_scp(find_port: int, storage_port: int, per_association: int, refuse: set[str]):
    instances = {
        uid: _make_instance(_CLEAN_STUDY, uid, uid + ".1", rows=8, cols=6, samples_per_pixel=1) for uid in _CLEAN_SERIES
    }
    for number, instance in zip([2, 3, 601, 602], instances.values()):
        instance.SeriesNumber = number
    received: list[Dataset] = []
    used: dict[int, int] = {}

    def handle_find(event):
        if str(getattr(event.identifier, "QueryRetrieveLevel", "STUDY")) == "SERIES":
            for uid, instance in instances.items():
                ds = Dataset()
                ds.QueryRetrieveLevel = "SERIES"
                ds.StudyInstanceUID = _CLEAN_STUDY
                ds.SeriesInstanceUID = uid
                ds.Modality = "US"
                ds.SeriesNumber = instance.SeriesNumber
                yield 0xFF00, ds
        yield 0x0000, None

    def handle_move(event):
        key = id(event.assoc)
        used[key] = used.get(key, 0) + 1
        series = str(event.identifier.SeriesInstanceUID)
        if used[key] > per_association:
            event.assoc.abort()
            yield None, None
            return
        yield "127.0.0.1", storage_port, {"contexts": [build_context(str(instances[series].SOPClassUID))]}
        yield 1
        if series in refuse:
            yield 0xC000, None
            return
        yield 0xFF00, instances[series]

    def handle_store(event):
        ds = event.dataset
        ds.file_meta = event.file_meta
        received.append(ds)
        return 0x0000

    ae = AE(ae_title="QR_SCP")
    ae.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
    ae.add_supported_context(StudyRootQueryRetrieveInformationModelMove)
    ae.add_supported_context(SecondaryCaptureImageStorage)
    server = ae.start_server(
        ("127.0.0.1", find_port), block=False,
        evt_handlers=[(evt.EVT_C_FIND, handle_find), (evt.EVT_C_MOVE, handle_move), (evt.EVT_C_STORE, handle_store)],
    )
    return server, received


def _clean_series_run(tmp_path, per_association: int, refuse: set[str]):
    find_port, local_port = _free_port(), _free_port()
    server, received = _start_series_scp(find_port, local_port, per_association, refuse)
    store = ConfigStore(tmp_path / "config")
    store.save_local(LocalAE(ae_title="DICOMM", host="127.0.0.1", port=local_port, storage_scp_enabled=True, timeout_seconds=5))
    remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=find_port)
    store.add_remote(remote)
    try:
        with TestClient(create_app(store)) as client:
            run = client.post(
                "/tools/dicom-pixel-redact/run",
                data={
                    "action": "run", "remote_id": remote.id, "level": "SERIES", "study_uid": [_CLEAN_STUDY],
                    "region_x": "0", "region_y": "0", "region_width": "0", "region_height": "3",
                    "uid_mode": "new", "destination_remote_id": remote.id,
                },
            )
    finally:
        server.shutdown()
    return run.text, received


def test_a_pacs_that_hangs_up_after_two_moves_still_gets_every_series_cleaned(tmp_path) -> None:
    text, received = _clean_series_run(tmp_path, per_association=2, refuse=set())
    assert "Redacted and sent 4 instance(s)" in text, text
    assert len(received) == 4


def test_a_series_the_pacs_refuses_is_named_and_the_run_is_not_called_a_success(tmp_path) -> None:
    text, received = _clean_series_run(tmp_path, per_association=99, refuse={_CLEAN_SERIES[2], _CLEAN_SERIES[3]})
    assert len(received) == 2
    assert "but not everything" in text and "0xC000" in text
    assert "series 601" in text and "series 602" in text  # named by their series number
    assert "Redacted and sent 4" not in text


def _run_with_image_find(tmp_path, image_find: str, monkeypatch) -> str:
    from app.tools import pixel_redact as pixel_redact_module

    monkeypatch.setattr(pixel_redact_module, "READ_BACK_RETRY_SECONDS", 0)
    find_port, local_port = _free_port(), _free_port()
    study_uid = "1.2.826.0.1.3680043.8.498.41223344"
    instance = _make_instance(study_uid, "1.2.826.0.1.3680043.8.498.41223345", "1.2.826.0.1.3680043.8.498.41223346", rows=8, cols=6, samples_per_pixel=1)
    server, _received = _start_find_move_store_scp(find_port, local_port, study_uid, instance, image_find=image_find)
    store = ConfigStore(tmp_path / "config")
    store.save_local(LocalAE(ae_title="DICOMM", host="127.0.0.1", port=local_port, storage_scp_enabled=True))
    remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=find_port)
    store.add_remote(remote)
    try:
        with TestClient(create_app(store)) as client:
            return client.post(
                "/tools/dicom-pixel-redact/run",
                data={
                    "action": "run", "remote_id": remote.id, "level": "STUDY", "study_uid": [study_uid],
                    "region_height": "3", "uid_mode": "new", "destination_remote_id": remote.id,
                },
            ).text
    finally:
        server.shutdown()


def test_read_back_fails_the_run_when_the_pacs_does_not_list_what_it_accepted(tmp_path, monkeypatch) -> None:
    text = _run_with_image_find(tmp_path, "hide", monkeypatch)
    assert "1 of 1 stored instance(s) are not listed" in text
    assert "but not everything" in text
    assert "not listed by the PACS afterwards" in text


def test_read_back_says_so_when_it_could_not_check(tmp_path, monkeypatch) -> None:
    text = _run_with_image_find(tmp_path, "fail", monkeypatch)
    assert "Could not check that the 1 stored instance(s)" in text and "not confirmed" in text
    assert "Redacted and sent 1 instance(s)" in text and "but not everything" not in text


def test_legacy_dicom_cleaner_url_redirects(client) -> None:
    got = client.get("/tools/dicom-cleaner?x=1", follow_redirects=False)
    assert got.status_code == 308
    assert got.headers["location"] == "/tools/dicom-pixel-redact?x=1"
    posted = client.post("/tools/dicom-cleaner/run", follow_redirects=False)
    assert posted.status_code == 308
    assert posted.headers["location"] == "/tools/dicom-pixel-redact/run"


def test_saved_results_migrate_to_new_tool_id(tmp_path) -> None:
    import json

    from app.store import ConfigStore

    (tmp_path / "results.json").write_text(json.dumps([
        {"id": "a", "tool_id": "dicom-cleaner", "tool_name": "Dicom Cleaner", "ok": True, "summary": "x"},
        {"id": "b", "tool_id": "c-echo", "tool_name": "C-ECHO", "ok": True, "summary": "y"},
    ]))
    store = ConfigStore(tmp_path)
    ids = {r.id: (r.tool_id, r.tool_name) for r in store.list_results()}
    assert ids["a"] == ("dicom-pixel-redact", "Dicom Pixel Redact")
    assert ids["b"] == ("c-echo", "C-ECHO")
