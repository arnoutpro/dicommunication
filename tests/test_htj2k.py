"""HTJ2K lossless: offered for C-STORE / C-GET, asked for over WADO-RS, kept or decompressed when the Router forwards."""

from __future__ import annotations

import socket

from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.encaps import encapsulate
from pydicom.uid import ExplicitVRLittleEndian, HTJ2KLossless, generate_uid
from pynetdicom import AE, DEFAULT_TRANSFER_SYNTAXES, evt
from pynetdicom.sop_class import CTImageStorage

from app import retrieve
from app.dicom_client import associate_store, send_fitted, storage_transfer_syntaxes
from app.dicomweb_client import Reply
from app.models import LocalAE, RemoteNode


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _htj2k_ct() -> Dataset:
    """A CT image whose pixel data is HTJ2K-encapsulated (the bytes are not decoded on the way)."""
    ds = Dataset()
    ds.SOPClassUID = CTImageStorage
    ds.SOPInstanceUID = generate_uid()
    ds.StudyInstanceUID = generate_uid()
    ds.SeriesInstanceUID = generate_uid()
    ds.Rows, ds.Columns = 2, 2
    ds.BitsAllocated, ds.BitsStored, ds.HighBit = 16, 16, 15
    ds.SamplesPerPixel, ds.PixelRepresentation = 1, 0
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.PixelData = encapsulate([b"\xff\x4f\xff\x51" + b"\x00" * 12])
    ds["PixelData"].VR = "OB"
    ds.file_meta = FileMetaDataset()
    ds.file_meta.TransferSyntaxUID = HTJ2KLossless
    ds.file_meta.MediaStorageSOPClassUID = ds.SOPClassUID
    ds.file_meta.MediaStorageSOPInstanceUID = ds.SOPInstanceUID
    return ds


def _scp(syntaxes: list[str], received: list[str]):
    ae = AE(ae_title="DEST")
    ae.add_supported_context(CTImageStorage, syntaxes)

    def on_store(event):
        received.append(str(event.context.transfer_syntax))
        return 0x0000

    port = _free_port()
    server = ae.start_server(("127.0.0.1", port), block=False, evt_handlers=[(evt.EVT_C_STORE, on_store)])
    return server, port


def test_storage_syntaxes_put_htj2k_lossless_first_only_when_it_is_on() -> None:
    plain = [str(ts) for ts in DEFAULT_TRANSFER_SYNTAXES]
    assert storage_transfer_syntaxes(LocalAE()) == plain
    on = storage_transfer_syntaxes(LocalAE(htj2k=True))
    assert on[:2] == ["1.2.840.10008.1.2.4.201", "1.2.840.10008.1.2.4.202"]
    assert on[2:] == plain
    assert "1.2.840.10008.1.2.4.203" not in on  # HTJ2K that may be lossy is never asked for


def test_router_forwards_htj2k_as_it_is_to_a_destination_that_accepts_it() -> None:
    received: list[str] = []
    server, port = _scp([str(HTJ2KLossless), str(ExplicitVRLittleEndian)], received)
    try:
        remote = RemoteNode(name="dest", ae_title="DEST", host="127.0.0.1", port=port)
        _ae, assoc = associate_store(LocalAE(), remote, [_htj2k_ct()])
        assert assoc.is_established
        status = send_fitted(assoc, _htj2k_ct())
        assoc.release()
    finally:
        server.shutdown()
    assert status.Status == 0x0000
    assert received == [str(HTJ2KLossless)]


def test_router_decompresses_for_a_destination_without_htj2k(monkeypatch) -> None:
    received: list[str] = []
    server, port = _scp([str(ExplicitVRLittleEndian)], received)
    ds = _htj2k_ct()

    def fake_decompress(*_args, **_kwargs):
        ds.PixelData = b"\x00" * 8
        ds["PixelData"].VR = "OW"
        ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian

    monkeypatch.setattr(ds, "decompress", fake_decompress, raising=False)
    try:
        remote = RemoteNode(name="dest", ae_title="DEST", host="127.0.0.1", port=port)
        _ae, assoc = associate_store(LocalAE(), remote, [ds])
        assert assoc.is_established
        status = send_fitted(assoc, ds)
        assoc.release()
    finally:
        server.shutdown()
    assert status.Status == 0x0000
    assert received == [str(ExplicitVRLittleEndian)]


def _wado_accepts(monkeypatch, local: LocalAE) -> list[str]:
    asked: list[str] = []

    def fake_open_stream(url, *, headers, timeout, verify_tls):
        asked.append(headers["Accept"].split("transfer-syntax=")[1])
        return None, Reply(status=406)

    monkeypatch.setattr(retrieve, "open_stream", fake_open_stream)
    remote = RemoteNode(name="web", ae_title="WEB", host="127.0.0.1", port=104, dicomweb_url="http://127.0.0.1:1/dicomweb")
    identifier = Dataset()
    identifier.StudyInstanceUID = "1.2.3"
    retrieve.Retriever(local, remote, "DICOMM")._wado(identifier)
    return asked


def test_wado_asks_for_htj2k_lossless_first_when_it_is_on(monkeypatch) -> None:
    assert _wado_accepts(monkeypatch, LocalAE(htj2k=True)) == [
        "1.2.840.10008.1.2.4.201",
        "1.2.840.10008.1.2.4.202",
        "1.2.840.10008.1.2.1",
        "*",
    ]


def test_wado_is_unchanged_when_htj2k_is_off(monkeypatch) -> None:
    assert _wado_accepts(monkeypatch, LocalAE()) == ["1.2.840.10008.1.2.1", "*"]


def test_the_settings_page_saves_the_htj2k_switch(client, store) -> None:
    form = {"ae_title": "DICOMM", "host": "0.0.0.0", "port": "11112", "htj2k": "on"}
    response = client.post("/config/local", data=form, follow_redirects=False)
    assert response.status_code == 303
    assert store.load().local.htj2k is True
