from __future__ import annotations

import io
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient
from pydicom import dcmread

from app.main import create_app
from app.models import LocalAE
from app.store import ConfigStore
from app.tools.dicomweb import DicomWebTool

STUDY, SERIES, SOP = "1.2.826.0.1.3680043.8.498.51", "1.2.826.0.1.3680043.8.498.52", "1.2.826.0.1.3680043.8.498.53"
CT = "application/dicom+json"


def _dicom_file() -> bytes:
    return b"\x00" * 128 + b"DICM" + b"rest-of-the-file"


class Server:
    """A small DICOMweb server. mode: ok, empty, auth (needs "Bearer sesame"), redirect."""

    def __init__(self, mode: str = "ok") -> None:
        self.mode = mode
        self.stored: list[bytes] = []
        self.auth_seen: list[str] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):  # silence
                pass

            def _send(self, status: int, body: bytes = b"", content_type: str = CT, extra: dict | None = None) -> None:
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                for key, value in (extra or {}).items():
                    self.send_header(key, value)
                self.end_headers()
                self.wfile.write(body)

            def _guard(self) -> bool:
                outer.auth_seen.append(self.headers.get("Authorization", ""))
                if outer.mode == "auth" and self.headers.get("Authorization") != "Bearer sesame":
                    self._send(401)
                    return False
                if outer.mode == "redirect":
                    self._send(302, extra={"Location": "https://elsewhere.example.org/dicom-web"})
                    return False
                return True

            def do_GET(self):
                if not self._guard():
                    return
                parts = urlsplit(self.path)
                path, query = parts.path, parse_qs(parts.query)
                if path in ("/dicom-web", "/dicom-web/"):
                    return self._send(200, b"ok", "text/plain")
                if path == "/dicom-web/studies":
                    if outer.mode == "empty":
                        return self._send(204)
                    wanted = query.get("StudyInstanceUID", [STUDY])[0]
                    known = {STUDY} | {s for s in outer.stored_study_uids()}
                    if wanted not in known:
                        return self._send(204)
                    row = {"0020000D": {"vr": "UI", "Value": [wanted]}, "00100010": {"vr": "PN", "Value": [{"Alphabetic": "DOE^JANE"}]}}
                    return self._send(200, json.dumps([row]).encode())
                if path == f"/dicom-web/studies/{STUDY}/series":
                    return self._send(200, json.dumps([{"0020000E": {"vr": "UI", "Value": [SERIES]}}]).encode())
                base = f"/dicom-web/studies/{STUDY}/series/{SERIES}/instances"
                if path == base:
                    return self._send(200, json.dumps([{"00080018": {"vr": "UI", "Value": [SOP]}, "00080016": {"vr": "UI", "Value": ["1.2.840.10008.5.1.4.1.1.7"]}}]).encode())
                if path == f"{base}/{SOP}/metadata":
                    return self._send(200, json.dumps([{"00080018": {"vr": "UI", "Value": [SOP]}}]).encode())
                if path == f"{base}/{SOP}":
                    body = b"--B\r\nContent-Type: application/dicom\r\n\r\n" + _dicom_file() + b"\r\n--B--\r\n"
                    return self._send(200, body, 'multipart/related; type="application/dicom"; boundary=B')
                self._send(404)

            def do_POST(self):
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length)
                if not self._guard():
                    return
                outer.stored.append(body)
                self._send(200, json.dumps({"00081199": {"vr": "SQ", "Value": [{}]}}).encode())

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}/dicom-web"

    def stored_study_uids(self) -> list[str]:
        uids = []
        for body in self.stored:
            start = body.find(b"\r\n\r\n") + 4
            end = body.rfind(b"\r\n--")
            uids.append(str(dcmread(io.BytesIO(body[start:end])).StudyInstanceUID))
        return uids

    def stop(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()


@pytest.fixture
def server():
    made: list[Server] = []

    def make(mode: str = "ok") -> Server:
        made.append(Server(mode))
        return made[-1]

    yield make
    for item in made:
        item.stop()


def _run(url: str, **options):
    return DicomWebTool().run(LocalAE(ae_title="DICOMM"), None, {"base_url": url, **options})


def _by_name(result):
    return {step.name: step for step in result.steps}


def test_a_healthy_server_passes_every_read_check_and_leaks_no_patient_data(server) -> None:
    s = server()
    result = _run(s.url)
    assert result.ok, result.summary
    steps = _by_name(result)
    for name in ("Connect", "QIDO-RS studies", "QIDO-RS series", "QIDO-RS instances", "WADO-RS metadata", "WADO-RS instance"):
        assert steps[name].ok and not steps[name].message.startswith("Skipped"), (name, steps[name].message)
    assert steps["STOW-RS"].message.startswith("Skipped")
    assert "DOE" not in result.model_dump_json() and STUDY not in result.model_dump_json()
    assert s.stored == []  # read-only unless asked


def test_a_server_without_studies_passes_and_skips_the_rest(server) -> None:
    result = _run(server("empty").url)
    assert result.ok
    steps = _by_name(result)
    assert "no studies" in steps["QIDO-RS studies"].message
    assert steps["WADO-RS instance"].message.startswith("Skipped")


def test_authentication_is_reported_and_the_header_is_used_but_never_kept(server) -> None:
    s = server("auth")
    refused = _run(s.url)
    assert not refused.ok and "wants authentication" in _by_name(refused)["QIDO-RS studies"].message
    allowed = _run(s.url, authorization="Bearer sesame")
    assert allowed.ok
    assert "Bearer sesame" in s.auth_seen
    assert "sesame" not in allowed.model_dump_json() and "sesame" not in refused.model_dump_json()


def test_redirects_are_not_followed_so_the_header_stays_with_the_named_host(server) -> None:
    s = server("redirect")
    result = _run(s.url, authorization="Bearer sesame")
    assert not result.ok
    assert "redirected to elsewhere.example.org" in _by_name(result)["QIDO-RS studies"].message
    assert "sesame" not in result.model_dump_json()


def test_stow_stores_a_test_instance_and_reads_it_back_only_when_asked(server) -> None:
    s = server()
    result = _run(s.url, store_test=True)
    assert result.ok, [(st.name, st.message) for st in result.steps if not st.ok]
    steps = _by_name(result)
    assert steps["STOW-RS"].ok and "stays on the server" in steps["STOW-RS"].message
    assert steps["STOW-RS read-back"].ok
    assert len(s.stored) == 1 and b"ARNPRO^TESTBENCH" in s.stored[0]


@pytest.mark.parametrize("url, expected", [
    ("", "base URL"),
    ("pacs.example.org/dicom-web", "starting with http"),
    ("ftp://pacs.example.org", "starting with http"),
    ("https://user:secret@pacs.example.org/dicom-web", "Authorization field"),
    ("https://pacs.example.org/dicom-web?token=abc", "no query string"),
])
def test_bad_urls_are_refused_before_anything_is_sent(url, expected) -> None:
    result = _run(url)
    assert not result.ok and expected in result.summary and not result.steps
    shown = result.model_dump_json(exclude={"id", "started_at"})  # the random id can hold "abc" by chance
    assert "secret" not in shown and "abc" not in shown


def test_a_closed_port_fails_at_connect() -> None:
    result = _run("http://127.0.0.1:1/dicom-web")
    assert not result.ok and "No answer from" in _by_name(result)["Connect"].message
    assert [step.name for step in result.steps] == ["Connect"]


def test_the_page_runs_the_checks_and_only_the_test_instance_is_an_audited_run(tmp_path, server) -> None:
    s = server()
    store = ConfigStore(tmp_path / "config")
    app = create_app(store)
    with TestClient(app) as client:
        assert "DICOMweb" in client.get("/tools/dicomweb").text
        read = client.post("/tools/dicomweb/run", data={"base_url": s.url, "verify_tls": "on"}, headers={"HX-Request": "true"})
        assert read.status_code == 200 and "all 6 check(s) passed" in read.text
        assert not [r for r in app.state.audit.entries() if str(r.get("action", "")).startswith("Run ")]
        write = client.post("/tools/dicomweb/run", data={"base_url": s.url, "verify_tls": "on", "store_test": "on"}, headers={"HX-Request": "true"})
        assert write.status_code == 200
        runs = [r for r in app.state.audit.entries() if str(r.get("action", "")).startswith("Run ")]
    assert [r["action"] for r in runs] == ["Run DICOMweb checks"]
