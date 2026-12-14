"""Query over QIDO-RS: the study finders on a node whose query method is qido-rs."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import pytest
from pydicom.dataset import Dataset

from app.models import LocalAE, RemoteNode
from app.qido import qido_datasets, query_path, query_string
from app.tools.find_keys import build_identifier

STUDY, SERIES = "1.2.3.4", "1.2.3.4.5"
STUDY_JSON = {
    "0020000D": {"vr": "UI", "Value": [STUDY]},
    "00100010": {"vr": "PN", "Value": [{"Alphabetic": "DOE^JANE"}]},
    "00100020": {"vr": "LO", "Value": ["P1"]},
    "00080050": {"vr": "SH", "Value": ["ACC1"]},
    "00080020": {"vr": "DA", "Value": ["20260101"]},
}


class Qido:
    def __init__(self, mode: str = "ok") -> None:
        self.mode, self.requests, self.auth = mode, [], []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                outer.requests.append(self.path)
                outer.auth.append(self.headers.get("Authorization"))
                if outer.mode == "auth" and self.headers.get("Authorization") != "Bearer sesame":
                    return self._send(401, b"")
                if outer.mode == "empty":
                    return self._send(204, b"")
                if outer.mode == "html":
                    return self._send(200, b"<html>")
                path = urlsplit(self.path).path
                if outer.mode in ("paged", "ignores-offset", "breaks"):
                    q = parse_qs(urlsplit(self.path).query)
                    offset = int(q.get("offset", ["0"])[0]) if outer.mode != "ignores-offset" else 0
                    if outer.mode == "breaks" and offset >= 3:
                        return self._send(500, b"")
                    rows = [{"0020000D": {"vr": "UI", "Value": [f"1.{n}"]}} for n in range(7)]
                    return self._send(200, json.dumps(rows[offset : offset + 3]).encode())  # the server's own page size is 3
                if path.endswith("/instances"):
                    body = [{"00080018": {"vr": "UI", "Value": [f"{SERIES}.{n}"]}} for n in (1, 2, 3)]
                elif path.endswith("/series"):
                    body = [{"0020000E": {"vr": "UI", "Value": [SERIES]}, "00080060": {"vr": "CS", "Value": ["OT"]}}]
                else:
                    body = [STUDY_JSON, {**STUDY_JSON, "0020000D": {"vr": "UI", "Value": ["9.9"]}}]
                self._send(200, json.dumps(body).encode())

            def _send(self, status, body):
                self.send_response(status)
                self.send_header("Content-Type", "application/dicom+json")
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
def qido():
    made = []

    def make(mode="ok"):
        made.append(Qido(mode))
        return made[-1]

    yield make
    for item in made:
        item.stop()


def _node(url: str, **extra) -> RemoteNode:
    return RemoteNode(name="pacs", ae_title="PACS", host="127.0.0.1", port=1, dicomweb_url=url, query_method="qido-rs", **extra)


LOCAL = LocalAE(ae_title="DICOMM")


def test_identifiers_become_qido_requests() -> None:
    ident = build_identifier("STUDY", {"PatientName": "DOE*", "StudyDate": "20260101-20260131"}, ["PatientID", "StudyInstanceUID", "AccessionNumber"])
    path, used = query_path(ident)
    query = parse_qs(query_string(ident, used, 50))
    assert path == "/studies" and used == {}
    assert query["00100010"] == ["DOE*"] and query["00080020"] == ["20260101-20260131"]
    assert "00100020" in query["includefield"] and "0020000D" in query["includefield"] and query["limit"] == ["50"]

    series = build_identifier("SERIES", {"StudyInstanceUID": STUDY}, ["SeriesInstanceUID", "Modality"])
    path, used = query_path(series)
    assert path == f"/studies/{STUDY}/series" and "0020000D" not in query_string(series, used, 5)

    image = build_identifier("IMAGE", {"StudyInstanceUID": STUDY, "SeriesInstanceUID": SERIES}, ["SOPInstanceUID"])
    assert query_path(image)[0] == f"/studies/{STUDY}/series/{SERIES}/instances"


def test_matches_come_back_as_datasets_and_the_key_is_sent(qido) -> None:
    server = qido("auth")
    ident = build_identifier("STUDY", {"PatientName": "DOE*"}, ["PatientID", "StudyInstanceUID"])
    refused, error = qido_datasets(LOCAL, _node(server.url), ident, 10)
    assert refused == [] and "wants authentication" in error
    found, error = qido_datasets(LOCAL, _node(server.url, dicomweb_authorization="Bearer sesame"), ident, 10)
    assert error is None and [str(ds.StudyInstanceUID) for ds in found] == [STUDY, "9.9"]
    assert str(found[0].PatientName) == "DOE^JANE"
    assert "00100010=DOE*" in server.requests[-1]
    capped, _ = qido_datasets(LOCAL, _node(server.url, dicomweb_authorization="Bearer sesame"), ident, 1)
    assert len(capped) == 1


def test_no_content_and_garbage_are_handled(qido) -> None:
    ident = build_identifier("STUDY", {}, ["StudyInstanceUID"])
    assert qido_datasets(LOCAL, _node(qido("empty").url), ident, 10) == ([], None)
    found, error = qido_datasets(LOCAL, _node(qido("html").url), ident, 10)
    assert found == [] and "not DICOM JSON" in error
    found, error = qido_datasets(LOCAL, _node("http://127.0.0.1:1/dicom-web"), ident, 10)
    assert found == [] and error.startswith("QIDO-RS:")


def test_the_anonymizer_pixel_redact_and_tag_editor_queries_use_qido_without_dimse(qido) -> None:
    from app.tools import anonymize, pixel_redact, tag_editor

    server = qido()
    node = _node(server.url)
    for module in (anonymize, pixel_redact):
        rows, error, contexts = module._study_query(LOCAL, node, {"PatientName": "DOE*"})
        assert error is None and contexts == [] and [r["StudyInstanceUID"] for r in rows] == [STUDY, "9.9"]
        assert rows[0]["PatientID"] == "P1"
        series, error, _ = module._browse(LOCAL, node, [STUDY], "SERIES")
        assert error is None and series and series[0]["SeriesInstanceUID"] == SERIES
        images, error, _ = module._browse(LOCAL, node, [STUDY], "IMAGE")
        assert error is None and [i["SOPInstanceUID"] for i in images] == [f"{SERIES}.{n}" for n in (1, 2, 3)]
    rows, error, _ = tag_editor._lookup_study(LOCAL, node, "ACC1", "20260101")
    assert error is None and rows and "00080050=ACC1" in server.requests[-1]


def test_the_pixel_redact_read_back_checks_over_qido(qido) -> None:
    from app.tools.pixel_redact import _read_back

    ds = Dataset()
    ds.StudyInstanceUID, ds.SeriesInstanceUID = STUDY, SERIES
    sent = []
    for n in (1, 2, 3, 4):
        item = Dataset()
        item.StudyInstanceUID, item.SeriesInstanceUID, item.SOPInstanceUID = STUDY, SERIES, f"{SERIES}.{n}"
        sent.append(item)
    import app.tools.pixel_redact as pixel_redact
    old, pixel_redact.READ_BACK_RETRY_SECONDS = pixel_redact.READ_BACK_RETRY_SECONDS, 0
    try:
        missing, why = _read_back(LOCAL, _node(qido().url), sent)
    finally:
        pixel_redact.READ_BACK_RETRY_SECONDS = old
    assert why == "" and missing == {f"{SERIES}.4"}


def test_the_router_find_uses_qido(qido) -> None:
    from app.router_scheduler import _run_find

    ident = build_identifier("STUDY", {}, ["StudyInstanceUID"])
    ok, found, error = _run_find(LOCAL, _node(qido().url), ident)
    assert ok and error == "" and len(found) == 2


def test_dicomtag_analytics_runs_over_qido(qido) -> None:
    from app.tools.find_advanced import CFindAdvancedTool

    server = qido()
    result = CFindAdvancedTool().run(LOCAL, _node(server.url), {"level": "STUDY", "StudyDate": "20260101", "PatientName": "DOE*", "return_keys": ["PatientID", "StudyInstanceUID"]})
    assert result.ok, result.summary
    assert "2 studies" in result.summary or "returned 2" in result.summary
    assert "00100010=DOE*" in server.requests[-1]


def test_every_page_is_fetched_with_offset_until_the_server_runs_out(qido) -> None:
    server = qido("paged")
    ident = build_identifier("STUDY", {}, ["StudyInstanceUID"])
    found, error = qido_datasets(LOCAL, _node(server.url), ident, 1000)
    assert error is None and [str(ds.StudyInstanceUID) for ds in found] == [f"1.{n}" for n in range(7)]
    assert "offset" not in server.requests[0] and "offset=3" in server.requests[1] and "offset=6" in server.requests[2]
    assert len(server.requests) == 4  # the last, empty page ends it


def test_paging_stops_at_the_cap(qido) -> None:
    server = qido("paged")
    ident = build_identifier("STUDY", {}, ["StudyInstanceUID"])
    found, error = qido_datasets(LOCAL, _node(server.url), ident, 4)
    assert error is None and len(found) == 4
    assert len(server.requests) == 2 and "limit=1" in server.requests[1]


def test_a_server_that_ignores_offset_does_not_loop(qido) -> None:
    server = qido("ignores-offset")
    ident = build_identifier("STUDY", {}, ["StudyInstanceUID"])
    found, error = qido_datasets(LOCAL, _node(server.url), ident, 1000)
    assert error is None and len(found) == 3 and len(server.requests) == 2


def test_a_failing_later_page_says_the_list_is_incomplete(qido) -> None:
    ident = build_identifier("STUDY", {}, ["StudyInstanceUID"])
    found, error = qido_datasets(LOCAL, _node(qido("breaks").url), ident, 1000)
    assert len(found) == 3 and "HTTP 500" in error and "incomplete" in error


def test_the_plain_c_find_and_send_image_queries_run_over_qido(qido) -> None:
    from app.tools.find import CFindTool
    from app.tools.send_image import SendImageTool

    server = qido()
    node = _node(server.url)
    found = CFindTool().run(LOCAL, node, {"patient_name": "DOE*"})
    assert found.ok and [step.name for step in found.steps] == ["QIDO-RS"] and len(found.records) == 2
    assert found.records[0]["patient_name"] == "DOE^JANE" and "00100010=DOE*" in server.requests[-1]
    assert "QIDO-RS returned 2 studies" in found.summary

    studies = SendImageTool().run(LOCAL, node, {"action": "query", "patient_name": "DOE*"})
    assert studies.ok and studies.steps[0].name == "QIDO-RS" and len(studies.records) == 2
    patients = SendImageTool().run(LOCAL, node, {"action": "patient", "patient_name": "DOE*"})
    assert patients.ok and [r["PatientID"] for r in patients.records] == ["P1"]  # both studies are the same patient
    assert "QIDO-RS found 1 patient" in patients.summary

    broken = CFindTool().run(LOCAL, _node("http://127.0.0.1:1/dicom-web"), {})
    assert not broken.ok and broken.steps[0].name == "QIDO-RS" and broken.summary.startswith("QIDO-RS:")


def test_dicomtag_analytics_names_its_step_after_the_query_method(qido) -> None:
    from app.tools.find_advanced import CFindAdvancedTool

    server = qido()
    result = CFindAdvancedTool().run(LOCAL, _node(server.url), {"level": "STUDY", "StudyDate": "20260101", "return_keys": ["PatientID"]})
    assert result.ok and result.summary.startswith("QIDO-RS (")
    names = [step.name for step in result.steps]
    assert "QIDO-RS" in names and "C-FIND" not in names
    assert "Study Root FIND SOP Class" not in " ".join(step.message for step in result.steps)
