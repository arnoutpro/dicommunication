"""The downloadable text report of a node test."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.main import create_app
from app.models import LocalAE, RemoteNode
from app.node_report import KEEP, ReportStore, build_report, report_filename
from app.node_test import FAIL, OK, WARN, NodeTestResult
from app.store import ConfigStore

LOCAL = LocalAE(ae_title="DICOMM")


def _outcome() -> NodeTestResult:
    result = NodeTestResult(conclusion="The DICOM side could not be reached, so nothing else was tested.", duration_ms=135)
    result.add("Association", FAIL, "The node at 10.0.0.5:104 uses a self-signed certificate that is not trusted.")
    result.add("C-ECHO", WARN, "Skipped.")
    result.add("DICOMweb", OK, "Reachable.")
    return result


def test_the_report_has_the_node_the_checks_and_no_secrets() -> None:
    node = RemoteNode(
        name="Main PACS / prod", ae_title="MAIN", host="10.0.0.5", port=104, tls=True, tls_verify=False,
        tls_ca_file="/secret/ca.pem", tls_client_cert="/secret/c.pem", tls_client_key="/secret/c.key",
        dicomweb_url="https://pacs.example/dicom-web", dicomweb_authorization="Bearer hunter2", query_method="qido-rs",
    )
    when = datetime(2026, 12, 12, 16, 30, tzinfo=timezone.utc)
    text = build_report(node, LOCAL, _outcome(), when)
    assert "2026-12-12 16:30:00 UTC" in text and "Calling AE:   DICOMM" in text
    assert "Main PACS / prod" in text and "10.0.0.5:104" in text and "certificate not verified" in text
    assert "Result: FAILED (135 ms)" in text and "[FAIL] Association" in text and "[WARN] C-ECHO" in text and "[OK  ] DICOMweb" in text
    assert "https://pacs.example/dicom-web" in text and "query qido-rs" in text
    for secret in ("hunter2", "/secret", "Authorization"):
        assert secret not in text
    assert report_filename(node, when) == "node-test-Main-PACS-prod-20261212-1630.txt"


def test_the_store_keeps_only_the_latest_reports() -> None:
    store = ReportStore()
    tokens = [store.add(f"{n}.txt", str(n)) for n in range(KEEP + 3)]
    assert store.get(tokens[0]) is None and store.get(tokens[-1]) == (f"{KEEP + 2}.txt", str(KEEP + 2))
    assert len(set(tokens)) == len(tokens)


def test_the_test_result_offers_the_report_and_it_downloads(tmp_path) -> None:
    store = ConfigStore(tmp_path / "config")
    store.add_remote(RemoteNode(name="Dead node", ae_title="DEAD", host="127.0.0.1", port=1))
    node = store.load().remotes[0]
    with TestClient(create_app(store)) as client:
        body = client.post("/config/remotes/test", data={"remote_id": node.id}).text
        assert "Download a report" in body
        link = body.split('href="')[1].split('"')[0]
        reply = client.get(link)
        assert reply.status_code == 200 and reply.headers["content-type"].startswith("text/plain")
        assert "attachment" in reply.headers["content-disposition"] and "node-test-Dead-node" in reply.headers["content-disposition"]
        assert reply.headers["x-content-type-options"] == "nosniff"
        assert "Dead node" in reply.text and "[FAIL] Association" in reply.text
        assert client.get("/config/remotes/test/report/nonsense").status_code == 404
