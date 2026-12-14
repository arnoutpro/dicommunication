from __future__ import annotations

from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.audit import AuditLog
from app.main import create_app
from app.models import LocalAE, RemoteNode, ToolResult, ToolStep
from app.run_audit import audit_run, describe_run, is_run
from app.store import ConfigStore


def _request(audit: AuditLog, user=None):
    return SimpleNamespace(
        app=SimpleNamespace(state=SimpleNamespace(audit=audit)),
        state=SimpleNamespace(user=user),
        client=SimpleNamespace(host="10.0.0.5"),
        method="POST",
        url=SimpleNamespace(path="/tools/anonymize/run"),
    )


def _result(ok: bool, records=None, steps=None) -> ToolResult:
    return ToolResult(tool_id="anonymize", tool_name="Dicom Anonymizer", ok=ok, summary="DOE^JANE 601 · secret series", records=records or [], steps=steps or [])


def test_only_runs_are_audited_not_queries() -> None:
    assert is_run("anonymize", {"action": "run"})
    assert not is_run("anonymize", {"action": "query"})
    assert is_run("dicom-pixel-redact", {"action": "run"})
    assert not is_run("tag-editor", {"action": "lookup"})
    assert is_run("tag-editor", {"action": "push"})
    assert is_run("send-image", {})
    assert not is_run("c-echo", {})


def test_the_entry_holds_counts_and_a_hash_but_no_patient_data(tmp_path) -> None:
    audit = AuditLog(tmp_path)
    remote = RemoteNode(name="Main PACS", ae_title="QR_SCP", host="h", port=104)
    options = {
        "action": "run", "mode": "nuke", "level": "STUDY", "output_dir": "D:/export",
        "entities_json": [{"study_uid": "1.2.3.4"}, {"study_uid": "1.2.3.5"}],
    }
    result = _result(False, records=[{"instances": 5, "status": "written"}, {"instances": 2, "status": "failed"}],
                     steps=[ToolStep(name="Verify", ok=False, message="x")])
    audit_run(_request(audit, SimpleNamespace(username="anna", role="operator")), "anonymize", options, result, remote)
    (entry,) = audit.entries()
    assert entry["user"] == "anna" and entry["ip"] == "10.0.0.5"
    assert entry["action"] == "Run Dicom Anonymizer" and entry["status"] == "failed"
    detail = entry["detail"]
    assert "node=Main PACS" in detail and "mode=nuke" in detail and "studies=2" in detail
    assert "items=7 failed=1" in detail and "result=fail (Verify)" in detail
    assert "1.2.3.4" not in detail and "DOE" not in detail and "secret" not in detail
    assert audit.verify() == (True, "")


def test_the_same_studies_give_the_same_fingerprint_in_any_order() -> None:
    remote = RemoteNode(name="p", ae_title="A", host="h", port=1)
    a = describe_run("anonymize", {"entities_json": [{"study_uid": "1"}, {"study_uid": "2"}]}, _result(True), remote)[1]
    b = describe_run("anonymize", {"entities_json": [{"study_uid": "2"}, {"study_uid": "1"}]}, _result(True), remote)[1]
    assert a == b and "result=pass" in a


def test_a_pixel_redact_run_names_the_destination_when_it_is_not_the_source() -> None:
    source = RemoteNode(name="PACS", ae_title="A", host="h", port=1)
    other = RemoteNode(name="Archive", ae_title="B", host="h", port=2)
    detail = describe_run(
        "dicom-pixel-redact",
        {"action": "run", "destination_remote_id": other.id, "_remotes": {other.id: other, source.id: source}, "study_uids": ["1"]},
        _result(True), source,
    )[1]
    assert "to=Archive" in detail


def test_a_failing_audit_log_does_not_break_the_run(tmp_path) -> None:
    class Broken:
        def record(self, **_kw):
            raise OSError("disk full")

    audit_run(_request(Broken()), "anonymize", {"action": "run"}, _result(True), None)  # must not raise


def test_a_run_through_the_app_writes_one_entry(tmp_path) -> None:
    store = ConfigStore(tmp_path / "config")
    store.save_local(LocalAE(ae_title="DICOMM", host="127.0.0.1", port=11112))
    remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=1)
    store.add_remote(remote)
    app = create_app(store)
    with TestClient(app) as client:
        client.post("/tools/anonymize/run", data={"action": "query", "remote_id": remote.id, "study_date": "2026-01-01"})
        client.post("/tools/anonymize/run", data={"action": "run", "remote_id": remote.id, "mode": "nuke"})
        runs = [row for row in app.state.audit.entries() if str(row.get("action", "")).startswith("Run ")]
    assert len(runs) == 1  # the query is not a run
    assert "node=pacs" in runs[0]["detail"] and "result=fail" in runs[0]["detail"]


def test_the_entry_says_whether_dicomweb_or_dimse_was_used() -> None:
    plain = RemoteNode(name="Main PACS", ae_title="QR_SCP", host="h", port=104)
    web = RemoteNode(
        name="Web PACS", ae_title="W", host="h", port=104, dicomweb_url="https://pacs.example/dicom-web",
        query_method="qido-rs", retrieve_method="wado-rs", store_method="stow-rs",
    )
    _, detail = describe_run("anonymize", {"action": "run"}, _result(True), plain)
    assert "via=dimse" in detail
    _, detail = describe_run("anonymize", {"action": "run"}, _result(True), web)
    assert "via=qido-rs,wado-rs" in detail  # the Anonymizer does not store over DICOMweb
    _, detail = describe_run("dicom-pixel-redact", {"action": "run"}, _result(True), web)
    assert "via=qido-rs,wado-rs,stow-rs" in detail
    sent = {"action": "run", "destination_remote_id": web.id, "_remotes": {web.id: web}}
    _, detail = describe_run("dicom-pixel-redact", sent, _result(True), plain)
    assert "to=Web PACS" in detail and "via=stow-rs" in detail  # reads over DIMSE, sends over STOW-RS
    _, detail = describe_run("send-image", {}, _result(True), web)
    assert "via=stow-rs" in detail
    _, detail = describe_run("pdf-store", {}, _result(True), web)
    assert "via=" not in detail  # DIMSE-only tools say nothing
    assert "pacs.example" not in detail and "Authorization" not in detail
