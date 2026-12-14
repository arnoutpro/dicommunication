"""Store over STOW-RS: Pixel Redact/Dicom Send, Router, Tag Editor and Dicom Import on a node whose store method is stow-rs."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from pydicom import dcmread
from pydicom.dataset import Dataset

from app.models import LocalAE, RemoteNode
from app.stow import BATCH_INSTANCES, instance_bytes, stow_datasets
from tests.test_wado_retrieve import _file
import io

LOCAL = LocalAE(ae_title="DICOMM")


class Stow:
    """mode: ok, partial (reports the 2nd instance failed, 202), refuse (409), auth, down (500)."""

    def __init__(self, mode: str = "ok") -> None:
        self.mode, self.batches = mode, []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                body = self.rfile.read(int(self.headers["Content-Length"]))
                outer.batches.append((self.path, self.headers["Content-Type"], body.count(b"DICM")))
                if outer.mode == "auth" and self.headers.get("Authorization") != "Bearer sesame":
                    return self._send(401, {})
                if outer.mode == "down":
                    return self._send(500, {})
                if outer.mode == "refuse":
                    return self._send(409, {"00081198": {"vr": "SQ", "Value": [{"00081155": {"vr": "UI", "Value": ["1"]}, "00081197": {"vr": "US", "Value": [272]}}] * outer.batches[-1][2]}})
                if outer.mode == "partial":
                    return self._send(202, {"00081198": {"vr": "SQ", "Value": [{"00081197": {"vr": "US", "Value": [49666]}}]}})
                self._send(200, {})

            def _send(self, status, payload):
                data = json.dumps(payload).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/dicom+json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}/dicom-web"

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()


@pytest.fixture
def stow():
    made = []

    def make(mode="ok"):
        made.append(Stow(mode))
        return made[-1]

    yield make
    for item in made:
        item.stop()


def _node(url: str, **extra) -> RemoteNode:
    return RemoteNode(name="dest", ae_title="DEST", host="127.0.0.1", port=1, dicomweb_url=url, store_method="stow-rs", **extra)


def _datasets(count: int, meta: bool = True) -> list[Dataset]:
    out = []
    for n in range(1, count + 1):
        ds = dcmread(io.BytesIO(_file(n)))
        if not meta:
            del ds.file_meta  # what a dataset received over C-STORE looks like
        out.append(ds)
    return out


def test_instances_are_posted_as_multipart_to_studies(stow) -> None:
    server = stow()
    assert stow_datasets(LOCAL, _node(server.url), _datasets(3)) == (3, "")
    path, content_type, count = server.batches[0]
    assert path == "/dicom-web/studies" and content_type.startswith('multipart/related; type="application/dicom"') and count == 3


def test_a_dataset_without_file_meta_is_still_stored(stow) -> None:
    server = stow()
    ds = _datasets(1, meta=False)[0]
    assert stow_datasets(LOCAL, _node(server.url), [ds]) == (1, "")
    assert dcmread(io.BytesIO(instance_bytes(ds))).SOPInstanceUID == ds.SOPInstanceUID


def test_large_sets_go_in_batches(stow) -> None:
    server = stow()
    total = BATCH_INSTANCES + 5
    base = _datasets(1)[0]
    many = []
    for n in range(total):
        copy = dcmread(io.BytesIO(instance_bytes(base)))
        copy.SOPInstanceUID = f"1.2.3.{n}"
        many.append(copy)
    assert stow_datasets(LOCAL, _node(server.url), many) == (total, "")
    assert [b[2] for b in server.batches] == [BATCH_INSTANCES, 5]


def test_partial_and_refused_batches_are_reported(stow) -> None:
    stored, error = stow_datasets(LOCAL, _node(stow("partial").url), _datasets(3))
    assert stored == 2 and "refused 1 of 3" in error
    stored, error = stow_datasets(LOCAL, _node(stow("refuse").url), _datasets(2))
    assert stored == 0 and "refused 2 of 2" in error and "cannot understand" not in error and "processing failure" in error
    assert stow_datasets(LOCAL, _node(stow("down").url), _datasets(1)) == (0, "STOW-RS: HTTP 500")


def test_authorization_is_sent_and_missing_one_is_explained(stow) -> None:
    server = stow("auth")
    stored, error = stow_datasets(LOCAL, _node(server.url), _datasets(1))
    assert stored == 0 and "wants authentication" in error
    assert stow_datasets(LOCAL, _node(server.url, dicomweb_authorization="Bearer sesame"), _datasets(1)) == (1, "")


def test_pixel_redact_and_router_send_over_stow(stow) -> None:
    from app.router_scheduler import _forward
    from app.tools.pixel_redact import _send_back

    server = stow()
    node = _node(server.url)
    assert _send_back(LOCAL, node, _datasets(2)) == (2, "")
    assert _forward(LOCAL, node, _datasets(2)) == (2, "")
    assert len(server.batches) == 2


def test_dicom_import_sends_each_file_over_stow(stow, tmp_path) -> None:
    from app.dicom_import import SendOptions, SendProgress, ImportEdits, scan_folder, send_import

    server = stow()
    for n in (1, 2):
        (tmp_path / f"f{n}.dcm").write_bytes(_file(n))
    scan = scan_folder(str(tmp_path)) if callable(scan_folder) else None
    progress = send_import(scan, ImportEdits(), LOCAL, _node(server.url), SendOptions(), SendProgress())
    assert progress.stored == 2 and progress.failed == 0 and len(server.batches) == 2


def test_send_image_stores_its_black_image_over_stow(stow) -> None:
    from app.tools.send_image import SendImageTool

    server = stow()
    node = RemoteNode(name="web", ae_title="WEB", host="127.0.0.1", port=1, dicomweb_url=server.url, store_method="stow-rs")
    options = {"action": "run", "modality": "CT", "order": {"PatientName": "DOE^JANE", "PatientID": "P1"}}
    result = SendImageTool().run(LOCAL, node, options)
    assert result.ok and [step.name for step in result.steps] == ["STOW-RS"], result.summary
    assert result.records[0]["status"] == "stored" and server.batches[0][0].endswith("/studies")
    refused = SendImageTool().run(LOCAL, node.model_copy(update={"dicomweb_url": stow("down").url}), options)
    assert not refused.ok and refused.records[0]["status"] == "failed"
