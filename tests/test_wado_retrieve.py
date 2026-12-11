"""Retrieve over WADO-RS: the Retriever with a node whose retrieve method is wado-rs."""

from __future__ import annotations

import io
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from pydicom import dcmwrite
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage

from app.dicomweb_client import multipart_parts
from app.models import LocalAE, RemoteNode
from app.mwl_scp import STORAGE_INBOX
from app.retrieve import Retriever, method_plan, retrieve_gate

STUDY, SERIES = "1.2.826.0.1.3680043.8.498.61", "1.2.826.0.1.3680043.8.498.62"


def _file(number: int) -> bytes:
    ds = Dataset()
    ds.file_meta = FileMetaDataset()
    sop = f"1.2.826.0.1.3680043.8.498.63.{number}"
    ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    ds.file_meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
    ds.file_meta.MediaStorageSOPInstanceUID = sop
    ds.SOPClassUID, ds.SOPInstanceUID = SecondaryCaptureImageStorage, sop
    ds.StudyInstanceUID, ds.SeriesInstanceUID = STUDY, SERIES
    ds.PatientName, ds.PatientID, ds.Modality = "DOE^JANE", "1", "OT"
    ds.Rows = ds.Columns = 2
    ds.SamplesPerPixel, ds.PhotometricInterpretation = 1, "MONOCHROME2"
    ds.BitsAllocated = ds.BitsStored = 8
    ds.HighBit, ds.PixelRepresentation = 7, 0
    ds.PixelData = b"\x01\x02\x03\x04"
    buffer = io.BytesIO()
    dcmwrite(buffer, ds, enforce_file_format=True)
    return buffer.getvalue()


class Web:
    """mode: ok (3 instances), flat (one application/dicom body), auth, empty (404), picky (406 unless transfer-syntax=*), bad (garbage part)."""

    def __init__(self, mode: str = "ok") -> None:
        self.mode, self.requests, self.accepts = mode, [], []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                outer.requests.append(self.path)
                outer.accepts.append(self.headers.get("Accept", ""))
                if outer.mode == "auth" and self.headers.get("Authorization") != "Bearer sesame":
                    return self._send(401, b"", "text/plain")
                if outer.mode == "empty":
                    return self._send(404, b"", "text/plain")
                if outer.mode == "picky" and "transfer-syntax=*" not in self.headers.get("Accept", ""):
                    return self._send(406, b"", "text/plain")
                count = 1 if self.path.endswith(".1") else 3
                if outer.mode == "flat":
                    return self._send(200, _file(1), "application/dicom")
                parts = [_file(n) for n in range(1, count + 1)]
                if outer.mode == "bad":
                    parts[1] = b"not dicom at all"
                body = b"".join(b"--BOUND\r\nContent-Type: application/dicom\r\n\r\n" + part + b"\r\n" for part in parts) + b"--BOUND--\r\n"
                self._send(200, body, 'multipart/related; type="application/dicom"; boundary=BOUND')

            def _send(self, status, body, content_type):
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}/dicom-web"

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()


@pytest.fixture
def web():
    made = []

    def make(mode="ok"):
        made.append(Web(mode))
        return made[-1]

    yield make
    for item in made:
        item.stop()


def _node(url: str, **extra) -> RemoteNode:
    return RemoteNode(name="pacs", ae_title="PACS", host="127.0.0.1", port=1, dicomweb_url=url, retrieve_method="wado-rs", **extra)


def _fetch(node: RemoteNode, **ids):
    identifier = Dataset()
    identifier.QueryRetrieveLevel = "STUDY"
    identifier.StudyInstanceUID = STUDY
    for key, value in ids.items():
        setattr(identifier, key, value)
    STORAGE_INBOX.begin()
    try:
        retriever = Retriever(LocalAE(ae_title="DICOMM"), node, "DICOMM")
        result = retriever.fetch(identifier)
    finally:
        got = STORAGE_INBOX.finish()
    return result, got, retriever


def test_a_study_is_retrieved_over_wado_rs_with_no_association(web) -> None:
    server = web()
    result, got, retriever = _fetch(_node(server.url))
    assert (result.got, result.error, result.method) == (3, "", "wado-rs")
    assert sorted(str(ds.SOPInstanceUID) for ds in got) == [f"1.2.826.0.1.3680043.8.498.63.{n}" for n in (1, 2, 3)]
    assert server.requests == [f"/dicom-web/studies/{STUDY}"]
    assert "transfer-syntax=1.2.840.10008.1.2.1" in server.accepts[0]
    assert retriever.plan == ["wado-rs"] and retriever.used == ["wado-rs"]


def test_series_and_instance_selections_build_the_right_urls(web) -> None:
    server = web()
    _fetch(_node(server.url), SeriesInstanceUID=SERIES)
    _fetch(_node(server.url), SeriesInstanceUID=SERIES, SOPInstanceUID="1.2.826.0.1.3680043.8.498.63.1")
    assert server.requests == [
        f"/dicom-web/studies/{STUDY}/series/{SERIES}",
        f"/dicom-web/studies/{STUDY}/series/{SERIES}/instances/1.2.826.0.1.3680043.8.498.63.1",
    ]


def test_a_server_that_only_sends_the_object_itself_still_works(web) -> None:
    result, got, _ = _fetch(_node(web("flat").url))
    assert result.got == 1 and len(got) == 1


def test_a_server_that_cannot_transcode_is_asked_again_as_stored(web) -> None:
    server = web("picky")
    result, got, _ = _fetch(_node(server.url))
    assert result.got == 3 and len(server.accepts) == 2 and "transfer-syntax=*" in server.accepts[1]


def test_authentication_is_used_and_its_absence_is_explained(web) -> None:
    server = web("auth")
    refused, _, _ = _fetch(_node(server.url))
    assert refused.got == 0 and "wants authentication" in refused.error and refused.fatal
    allowed, _, _ = _fetch(_node(server.url, dicomweb_authorization="Bearer sesame"))
    assert allowed.got == 3


def test_nothing_found_and_a_bad_part_are_reported(web) -> None:
    empty, _, _ = _fetch(_node(web("empty").url))
    assert empty.got == 0 and "nothing for that selection" in empty.error
    bad, got, _ = _fetch(_node(web("bad").url))
    assert bad.got == 2 and len(got) == 2 and "not a DICOM file" in bad.error


def test_a_closed_port_is_a_failed_connect() -> None:
    result, _, _ = _fetch(_node("http://127.0.0.1:1/dicom-web"))
    assert result.got == 0 and result.open_failed and result.error


def test_wado_is_never_blocked_by_the_storage_scp_and_is_not_part_of_auto() -> None:
    node = _node("https://x/dicom-web")
    assert retrieve_gate(node, "Accept C-STORE is off")[0] is None
    assert method_plan(node) == ["wado-rs"]
    assert "wado-rs" not in method_plan(RemoteNode(name="p", ae_title="P", host="h", port=1))


def test_the_multipart_reader_copes_with_boundaries_split_across_reads() -> None:
    body = b"".join(b"--B\r\nContent-Type: application/dicom\r\n\r\n" + part + b"\r\n" for part in (b"A" * 5000, b"B" * 3, b"")) + b"--B--\r\n"
    for chunk in (1, 7, 100, 1 << 20):
        parts = [part for _h, part in multipart_parts(io.BytesIO(body), 'multipart/related; boundary="B"', chunk=chunk)]
        assert parts == [b"A" * 5000, b"B" * 3, b""], chunk
