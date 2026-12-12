from __future__ import annotations

import threading
import time

import pytest
from fastapi.testclient import TestClient
from pynetdicom import AE, evt
from pynetdicom.sop_class import StudyRootQueryRetrieveInformationModelFind

from app.audit import AuditLog
from app.main import create_app
from app.models import RemoteNode, RouteRule
from app.mwl_scp import WorklistSCP
from app.router_scheduler import MANUAL_ACTOR, SCHEDULER_ACTOR, RouterScheduler
from app.store import ConfigStore
from tests.test_router_scheduler import _free_port, _study_ds


@pytest.fixture()
def store(tmp_path) -> ConfigStore:
    return ConfigStore(tmp_path / "config")


def _find_server(port: int):
    def handle_find(event):
        yield 0xFF00, _study_ds("1.2.826.0.1.3680043.8.498.777")
        yield 0x0000, None

    scp = AE(ae_title="QR_SCP")
    scp.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
    server = scp.start_server(("127.0.0.1", port), block=False, evt_handlers=[(evt.EVT_C_FIND, handle_find)])
    time.sleep(0.05)
    return server


def _setup(store: ConfigStore, port: int, tmp_path):
    remote = store.add_remote(RemoteNode(name="Main PACS", ae_title="QR_SCP", host="127.0.0.1", port=port)).remotes[-1]
    rule = store.add_route_rule(RouteRule(name="Nightly CT", source_remote_id=remote.id, modality="CT", date_scope="all"))
    scheduler = RouterScheduler(store, WorklistSCP(store))
    scheduler.audit = AuditLog(tmp_path / "audit")
    return rule, scheduler


def test_a_scheduled_run_writes_one_entry_without_patient_data(store, tmp_path) -> None:
    port = _free_port()
    server = _find_server(port)
    try:
        rule, scheduler = _setup(store, port, tmp_path)
        scheduler._run_audited(rule, threading.Event(), SCHEDULER_ACTOR)
        (entry,) = scheduler.audit.entries()
    finally:
        server.shutdown()
    assert entry["user"] == "(scheduler)" and entry["action"] == "Run Dicom Router" and entry["status"] == "ok"
    detail = entry["detail"]
    assert "rule=Nightly CT" in detail and "trigger=schedule" in detail and "node=Main PACS" in detail and "via=dimse" in detail
    assert "matched=1 new=1" in detail and "found=1" in detail and "result=pass" in detail
    for secret in ("DOE", "1001", "ACC1", "1.2.826", "CT CHEST"):
        assert secret not in detail
    assert scheduler.audit.verify() == (True, "")


def test_a_manual_run_carries_who_started_it(store, tmp_path) -> None:
    port = _free_port()
    server = _find_server(port)
    try:
        rule, scheduler = _setup(store, port, tmp_path)
        actor = {**MANUAL_ACTOR, "user": "anna", "role": "operator", "ip": "10.0.0.5", "method": "POST", "path": "/router/x/run-now"}
        scheduler._run_audited(rule, threading.Event(), actor)
        (entry,) = scheduler.audit.entries()
    finally:
        server.shutdown()
    assert (entry["user"], entry["role"], entry["ip"], entry["path"]) == ("anna", "operator", "10.0.0.5", "/router/x/run-now")
    assert "trigger=manual" in entry["detail"]


def test_a_failed_run_is_recorded_as_failed(store, tmp_path) -> None:
    rule, scheduler = _setup(store, _free_port(), tmp_path)  # nothing listens there
    scheduler._run_audited(rule, threading.Event(), SCHEDULER_ACTOR)
    (entry,) = scheduler.audit.entries()
    assert entry["status"] == "failed" and "result=fail" in entry["detail"]


def test_a_run_that_crashes_is_recorded_and_still_raises(store, tmp_path, monkeypatch) -> None:
    rule, scheduler = _setup(store, _free_port(), tmp_path)

    def boom(*_a, **_k):
        raise RuntimeError("boom")

    monkeypatch.setattr(scheduler, "run_rule", boom)
    with pytest.raises(RuntimeError):
        scheduler._run_audited(rule, threading.Event(), SCHEDULER_ACTOR)
    (entry,) = scheduler.audit.entries()
    assert "crashed" in entry["detail"] and "boom" not in entry["detail"]


def test_without_an_audit_log_or_with_a_broken_one_the_run_still_happens(store, tmp_path) -> None:
    rule, scheduler = _setup(store, _free_port(), tmp_path)
    scheduler.audit = None
    assert scheduler._run_audited(rule, threading.Event(), SCHEDULER_ACTOR).ok is False

    class Broken:
        def record(self, **_kw):
            raise OSError("disk full")

    scheduler.audit = Broken()
    scheduler._run_audited(rule, threading.Event(), SCHEDULER_ACTOR)  # must not raise


def test_run_now_from_the_page_records_the_trigger_and_the_request(store, tmp_path) -> None:
    port = _free_port()
    server = _find_server(port)
    try:
        remote = store.add_remote(RemoteNode(name="Main PACS", ae_title="QR_SCP", host="127.0.0.1", port=port)).remotes[-1]
        rule = store.add_route_rule(RouteRule(name="Nightly CT", source_remote_id=remote.id, modality="CT", date_scope="all", status="paused"))
        app = create_app(store)
        with TestClient(app) as client:
            client.post(f"/router/{rule.id}/run-now", follow_redirects=False)
            deadline = time.time() + 10
            runs: list[dict] = []
            while time.time() < deadline and not runs:
                runs = [row for row in app.state.audit.entries() if row.get("action") == "Run Dicom Router"]
                time.sleep(0.1)
    finally:
        server.shutdown()
    assert len(runs) == 1
    assert runs[0]["path"] == f"/router/{rule.id}/run-now" and "trigger=manual" in runs[0]["detail"]


def test_the_entry_names_the_dicomweb_methods_of_the_nodes(store, tmp_path) -> None:
    source = store.add_remote(RemoteNode(
        name="Web PACS", ae_title="W", host="127.0.0.1", port=1, dicomweb_url="https://pacs.example/dicom-web",
        query_method="qido-rs", retrieve_method="wado-rs",
    )).remotes[-1]
    target = store.add_remote(RemoteNode(
        name="Archive", ae_title="A", host="127.0.0.1", port=2, dicomweb_url="https://archive.example/dicom-web", store_method="stow-rs",
    )).remotes[-1]
    rule = store.add_route_rule(RouteRule(name="Web", source_remote_id=source.id, destination_remote_ids=[target.id], modality="CT", date_scope="all"))
    scheduler = RouterScheduler(store, WorklistSCP(store))
    scheduler.audit = AuditLog(tmp_path / "audit")
    scheduler._audit_run(rule, None, SCHEDULER_ACTOR)
    (entry,) = scheduler.audit.entries()
    assert "via=qido-rs,wado-rs,stow-rs" in entry["detail"] and "example" not in entry["detail"]
