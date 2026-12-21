from __future__ import annotations

import numpy as np
from fastapi.testclient import TestClient

from app.main import create_app
from app.models import LocalAE, RemoteNode
from app.store import ConfigStore
from test_pixel_redact import _free_port, _make_instance, _start_find_move_store_scp


def _setup(tmp_path, suffix: str):
    find_port, local_port = _free_port(), _free_port()
    study_uid = f"1.2.826.0.1.3680043.8.498.{suffix}1"
    series_uid = f"1.2.826.0.1.3680043.8.498.{suffix}2"
    sop_uid = f"1.2.826.0.1.3680043.8.498.{suffix}3"
    instance = _make_instance(study_uid, series_uid, sop_uid, rows=8, cols=6)
    server, received = _start_find_move_store_scp(find_port, local_port, study_uid, instance)
    store = ConfigStore(tmp_path / "config")
    store.save_local(LocalAE(ae_title="DICOMM", host="127.0.0.1", port=local_port, storage_scp_enabled=True))
    remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=find_port)
    store.add_remote(remote)
    return server, received, create_app(store), remote, study_uid, series_uid, sop_uid, instance


def test_image_edit_has_its_own_tab_and_tool(client) -> None:
    response = client.get("/tools/dicom-image-edit")
    assert response.status_code == 200
    assert "Dicom Image Edit" in response.text and 'class="tab-item active"' in response.text
    assert "Testbench" not in response.text


def test_image_edit_query_then_rotate_invert_and_send_back(tmp_path) -> None:
    server, received, app, remote, study_uid, _series, sop_uid, instance = _setup(tmp_path, "5100")
    original = instance.pixel_array.copy()
    try:
        with TestClient(app) as client:
            query = client.post("/tools/dicom-image-edit/run", data={"action": "query", "remote_id": remote.id, "study_date": "2026-01-01"})
            assert "DOE^JANE" in query.text and "/tools/dicom-image-edit/series" in query.text
            run = client.post(
                "/tools/dicom-image-edit/run",
                data={"action": "run", "remote_id": remote.id, "level": "STUDY", "study_uid": [study_uid], "rotate": "90", "invert": "pixels", "uid_mode": "new"},
            )
            assert "Edited and sent 1 instance" in run.text, run.text
            assert "the pixels match the edit" in run.text and "all 1 stored instance(s) are listed" in run.text
            assert len(received) == 1
            edited = received[0]
            assert str(edited.SOPInstanceUID) != sop_uid
            assert (edited.Rows, edited.Columns) == (6, 8)
            assert np.array_equal(edited.pixel_array, 255 - np.rot90(original, k=-1))
            assert list(edited.ImageType) == ["DERIVED", "SECONDARY"]
            assert edited.SourceImageSequence[0].ReferencedSOPInstanceUID == sop_uid
    finally:
        server.shutdown()


def test_image_edit_same_uid_needs_confirmation(tmp_path) -> None:
    server, received, app, remote, study_uid, _series, sop_uid, _instance = _setup(tmp_path, "5200")
    try:
        with TestClient(app) as client:
            data = {"action": "run", "remote_id": remote.id, "level": "STUDY", "study_uid": [study_uid], "flip_h": "on", "uid_mode": "same"}
            refused = client.post("/tools/dicom-image-edit/run", data=data)
            assert "overwrites the images" in refused.text and not received
            allowed = client.post("/tools/dicom-image-edit/run", data={**data, "confirm_overwrite": "on"})
            assert "Edited and sent 1 instance" in allowed.text, allowed.text
            assert str(received[0].SOPInstanceUID) == sop_uid
    finally:
        server.shutdown()


def test_image_edit_without_an_edit_is_refused_and_nothing_is_sent(tmp_path) -> None:
    server, received, app, remote, study_uid, *_ = _setup(tmp_path, "5300")
    try:
        with TestClient(app) as client:
            run = client.post("/tools/dicom-image-edit/run", data={"action": "run", "remote_id": remote.id, "level": "STUDY", "study_uid": [study_uid]})
            assert "Choose at least one edit" in run.text and not received
    finally:
        server.shutdown()


def test_image_edit_failed_instance_makes_the_run_a_fail(tmp_path) -> None:
    server, received, app, remote, study_uid, *_ = _setup(tmp_path, "5400")
    try:
        with TestClient(app) as client:
            # grayscale on a grayscale image cannot be done: reported, nothing stored
            run = client.post("/tools/dicom-image-edit/run", data={"action": "run", "remote_id": remote.id, "level": "STUDY", "study_uid": [study_uid], "grayscale": "on"})
            assert "already grayscale" in run.text and not received
    finally:
        server.shutdown()


def test_image_edit_preview_shows_before_and_after(tmp_path) -> None:
    server, _received, app, remote, study_uid, series_uid, sop_uid, _instance = _setup(tmp_path, "5500")
    try:
        with TestClient(app) as client:
            preview = client.post(
                "/tools/dicom-image-edit/preview-image",
                data={"remote_id": remote.id, "study_uid": study_uid, "image": f"{series_uid}|{sop_uid}", "rotate": "90"},
            )
            assert "Before" in preview.text and "After" in preview.text and "8 × 6" in preview.text, preview.text
    finally:
        server.shutdown()


def test_image_edit_preview_without_an_edit_shows_the_image_with_a_crop_canvas(tmp_path) -> None:
    server, _received, app, remote, study_uid, series_uid, sop_uid, _instance = _setup(tmp_path, "5600")
    try:
        with TestClient(app) as client:
            preview = client.post(
                "/tools/dicom-image-edit/preview-image",
                data={"remote_id": remote.id, "study_uid": study_uid, "image": f"{series_uid}|{sop_uid}"},
            )
            assert "data-image-edit-crop-canvas" in preview.text and 'data-orig-rows="8"' in preview.text and 'data-orig-cols="6"' in preview.text
            assert "Image after the edit" not in preview.text.replace("Image after the edit. Drag", "")
    finally:
        server.shutdown()


def test_image_edit_page_opens_when_a_remote_node_is_configured(tmp_path) -> None:
    server, _received, app, remote, *_ = _setup(tmp_path, "5800")
    try:
        with TestClient(app) as client:
            page = client.get("/tools/dicom-image-edit")
            assert page.status_code == 200 and 'name="study_date"' in page.text
    finally:
        server.shutdown()


def test_image_edit_store_as_rle_falls_back_to_uncompressed_when_the_pacs_only_takes_that(tmp_path) -> None:
    server, received, app, remote, study_uid, *_ = _setup(tmp_path, "5900")
    try:
        with TestClient(app) as client:
            run = client.post(
                "/tools/dicom-image-edit/run",
                data={"action": "run", "remote_id": remote.id, "level": "STUDY", "study_uid": [study_uid], "flip_h": "on", "output": "rle"},
            )
            assert "Edited and sent 1 instance" in run.text, run.text
            assert len(received) == 1 and not received[0].file_meta.TransferSyntaxUID.is_compressed
    finally:
        server.shutdown()


def test_image_edit_tags_only_run_sends_unchanged_pixels(tmp_path) -> None:
    server, received, app, remote, study_uid, _series, _sop, instance = _setup(tmp_path, "6000")
    original = instance.pixel_array.copy()
    try:
        with TestClient(app) as client:
            run = client.post(
                "/tools/dicom-image-edit/run",
                data={"action": "run", "remote_id": remote.id, "level": "STUDY", "study_uid": [study_uid], "flip_h": "on", "tags_only": "on"},
            )
            assert "Edited and sent 1 instance" in run.text and "Only the orientation tags were changed" in run.text, run.text
            assert (received[0].pixel_array == original).all()
            bad = client.post(
                "/tools/dicom-image-edit/run",
                data={"action": "run", "remote_id": remote.id, "level": "STUDY", "study_uid": [study_uid], "rotate": "90", "tags_only": "on"},
            )
            assert "cannot be combined" in bad.text
    finally:
        server.shutdown()


def test_send_edited_keeps_a_compressed_image_compressed_when_the_destination_accepts_it() -> None:
    from pydicom.uid import ExplicitVRLittleEndian, RLELossless
    from pynetdicom import AE, evt

    from app.tools.image_edit import _send_edited
    from app.tools.image_edit_engine import EditOps, apply_ops

    port = _free_port()
    got = []

    def handle_store(event):
        got.append(str(event.file_meta.TransferSyntaxUID))
        return 0x0000

    instance = _make_instance("1.2.3.9", "1.2.3.9.1", "1.2.3.9.1.1", rows=16, cols=16)
    ae = AE(ae_title="STORE_SCP")
    ae.add_supported_context(str(instance.SOPClassUID), [RLELossless, ExplicitVRLittleEndian])
    server = ae.start_server(("127.0.0.1", port), block=False, evt_handlers=[(evt.EVT_C_STORE, handle_store)])
    try:
        apply_ops(instance, EditOps(flip_h=True, output="rle"))
        stored, error = _send_edited(
            LocalAE(ae_title="DICOMM", host="127.0.0.1", port=_free_port()),
            RemoteNode(name="x", ae_title="STORE_SCP", host="127.0.0.1", port=port),
            [instance],
        )
        assert (stored, error) == (1, "")
        assert got == [str(RLELossless)]
    finally:
        server.shutdown()


def test_a_compressed_image_decompressed_for_the_destination_keeps_its_sop_instance_uid() -> None:
    from pynetdicom import AE, evt

    from pydicom.uid import UID

    from app.dicom_client import associate_store, send_fitted

    port = _free_port()
    seen = []

    def handle_store(event):
        seen.append((str(event.dataset.SOPInstanceUID), str(event.file_meta.TransferSyntaxUID)))
        return 0x0000

    instance = _make_instance("1.2.3.8", "1.2.3.8.1", "1.2.3.8.1.1", rows=16, cols=16)
    instance.compress("1.2.840.10008.1.2.5", generate_instance_uid=False)
    ae = AE(ae_title="STORE_SCP")
    ae.add_supported_context(str(instance.SOPClassUID))  # uncompressed only
    server = ae.start_server(("127.0.0.1", port), block=False, evt_handlers=[(evt.EVT_C_STORE, handle_store)])
    try:
        _ae, assoc = associate_store(
            LocalAE(ae_title="DICOMM", host="127.0.0.1", port=_free_port()),
            RemoteNode(name="x", ae_title="STORE_SCP", host="127.0.0.1", port=port), [instance],
        )
        assert send_fitted(assoc, instance).Status == 0x0000
        assoc.release()
        assert seen[0][0] == "1.2.3.8.1.1" and not UID(seen[0][1]).is_compressed
    finally:
        server.shutdown()


def test_image_edit_store_as_htj2k_offered_and_sent_through_a_pacs_that_takes_it(tmp_path) -> None:
    import pytest as _pytest

    _pytest.importorskip("imagecodecs")
    from pydicom.uid import ExplicitVRLittleEndian, HTJ2KLossless
    from pynetdicom import AE, evt

    from app.tools.image_edit import _send_edited
    from app.tools.image_edit_engine import EditOps, apply_ops

    port = _free_port()
    got = []

    def handle_store(event):
        ds = event.dataset
        ds.file_meta = event.file_meta
        got.append((str(event.file_meta.TransferSyntaxUID), ds.pixel_array.copy()))
        return 0x0000

    instance = _make_instance("1.2.3.7", "1.2.3.7.1", "1.2.3.7.1.1", rows=16, cols=16)
    ae = AE(ae_title="STORE_SCP")
    ae.add_supported_context(str(instance.SOPClassUID), [HTJ2KLossless, ExplicitVRLittleEndian])
    server = ae.start_server(("127.0.0.1", port), block=False, evt_handlers=[(evt.EVT_C_STORE, handle_store)])
    try:
        apply_ops(instance, EditOps(flip_v=True, output="htj2k"))
        expected = instance.pixel_array.copy()
        stored, error = _send_edited(
            LocalAE(ae_title="DICOMM", host="127.0.0.1", port=_free_port()),
            RemoteNode(name="x", ae_title="STORE_SCP", host="127.0.0.1", port=port), [instance],
        )
        assert (stored, error) == (1, "")
        assert got[0][0] == str(HTJ2KLossless) and (got[0][1] == expected).all()
    finally:
        server.shutdown()


def test_store_as_offers_htj2k_and_jpegls_only_where_they_can_be_written(tmp_path, monkeypatch) -> None:
    import app.tools.image_edit_engine as engine

    server, _received, app, remote, *_ = _setup(tmp_path, "6100")
    try:
        with TestClient(app) as client:
            data = {"action": "query", "remote_id": remote.id, "study_date": "2026-01-01"}
            monkeypatch.setattr(engine, "htj2k_available", lambda: True)
            monkeypatch.setattr(engine, "jpegls_available", lambda: True)
            page = client.post("/tools/dicom-image-edit/run", data=data).text
            assert 'value="htj2k"' in page and 'value="jls"' in page
            monkeypatch.setattr(engine, "htj2k_available", lambda: False)
            monkeypatch.setattr(engine, "jpegls_available", lambda: False)
            page = client.post("/tools/dicom-image-edit/run", data=data).text
            assert 'value="htj2k"' not in page and 'value="jls"' not in page and 'value="rle"' in page
    finally:
        server.shutdown()


def test_image_edit_jpegls_sent_to_a_pacs_that_takes_it() -> None:
    import pytest as _pytest

    _pytest.importorskip("imagecodecs")
    from pydicom.uid import ExplicitVRLittleEndian, JPEGLSLossless
    from pynetdicom import AE, evt

    from app.tools.image_edit import _send_edited
    from app.tools.image_edit_engine import EditOps, apply_ops

    port = _free_port()
    got = []

    def handle_store(event):
        ds = event.dataset
        ds.file_meta = event.file_meta
        got.append((str(event.file_meta.TransferSyntaxUID), ds.pixel_array.copy()))
        return 0x0000

    instance = _make_instance("1.2.3.6", "1.2.3.6.1", "1.2.3.6.1.1", rows=16, cols=16)
    ae = AE(ae_title="STORE_SCP")
    ae.add_supported_context(str(instance.SOPClassUID), [JPEGLSLossless, ExplicitVRLittleEndian])
    server = ae.start_server(("127.0.0.1", port), block=False, evt_handlers=[(evt.EVT_C_STORE, handle_store)])
    try:
        apply_ops(instance, EditOps(flip_v=True, output="jls"))
        expected = instance.pixel_array.copy()
        stored, error = _send_edited(
            LocalAE(ae_title="DICOMM", host="127.0.0.1", port=_free_port()),
            RemoteNode(name="x", ae_title="STORE_SCP", host="127.0.0.1", port=port), [instance],
        )
        assert (stored, error) == (1, "")
        assert got[0][0] == str(JPEGLSLossless) and (got[0][1] == expected).all()
    finally:
        server.shutdown()
