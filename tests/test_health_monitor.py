"""Scheduled node health checks: state changes, alerts, the schedule, and the pages."""

from __future__ import annotations

import json
import threading
import time
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient
from pynetdicom import AE
from pynetdicom.sop_class import Verification

from app.audit import AuditLog
from app.health_monitor import HISTORY_LIMIT, HealthMonitor, HealthSettings, _now
from app.main import create_app
from app.models import LocalAE, RemoteNode
from app.store import ConfigStore
from tests.test_router_scheduler import _free_port


class Hook:
    """A webhook receiver that keeps what it was sent."""

    def __init__(self, status: int = 200) -> None:
        self.posts: list[dict] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                outer.posts.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self.send_response(status)
                self.send_header("Content-Length", "0")
                self.end_headers()

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}/hook"

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()


@pytest.fixture()
def hook():
    made = []

    def make(status=200):
        made.append(Hook(status))
        return made[-1]

    yield make
    for item in made:
        item.stop()


class Echo:
    """A node that answers C-ECHO, and can be switched off and on."""

    def __init__(self) -> None:
        self.port = _free_port()
        self.server = None

    def up(self):
        ae = AE(ae_title="PACS")
        ae.add_supported_context(Verification)
        self.server = ae.start_server(("127.0.0.1", self.port), block=False)
        time.sleep(0.05)

    def down(self):
        if self.server is not None:
            self.server.shutdown()
            self.server = None


@pytest.fixture()
def echo():
    node = Echo()
    yield node
    node.down()


def _setup(tmp_path, echo, hook=None, **settings):
    store = ConfigStore(tmp_path / "config")
    store.save_local(LocalAE(ae_title="DICOMM", timeout_seconds=2))
    store.add_remote(RemoteNode(name="Main PACS", ae_title="PACS", host="127.0.0.1", port=echo.port))
    monitor = HealthMonitor(store)
    monitor.audit = AuditLog(tmp_path / "audit")
    monitor.files.save_settings(HealthSettings(enabled=True, webhook_url=hook.url if hook else "", **settings))
    return store, monitor


def _state(monitor):
    return next(iter(monitor.files.load_state().values()))


def test_a_node_that_answers_is_up_and_one_that_stops_is_down_only_after_several_failures(tmp_path, echo, hook) -> None:
    receiver = hook()
    echo.up()
    store, monitor = _setup(tmp_path, echo, receiver, failures_before_alert=2)
    monitor.check_all()
    assert _state(monitor).status == "up" and receiver.posts == []

    echo.down()
    monitor.check_all()
    health = _state(monitor)
    assert health.status == "up" and health.consecutive_failures == 1 and receiver.posts == []  # one failure is not an alert
    monitor.check_all()
    health = _state(monitor)
    assert health.status == "down" and health.last_message
    assert len(receiver.posts) == 1 and receiver.posts[0]["state"] == "down" and "Main PACS" in receiver.posts[0]["text"]
    monitor.check_all()
    assert len(receiver.posts) == 1  # still down: no second alert

    echo.up()
    monitor.check_all()
    assert _state(monitor).status == "up" and _state(monitor).consecutive_failures == 0
    assert [post["state"] for post in receiver.posts] == ["down", "up"]
    entries = monitor.audit.entries()
    assert [entry["action"] for entry in entries] == ["Node health", "Node health"]
    assert entries[0]["status"] == "failed" and entries[1]["status"] == "ok" and entries[0]["user"] == "(health monitor)"
    assert monitor.audit.verify() == (True, "")


def test_recovery_messages_can_be_switched_off_and_a_failing_webhook_does_not_stop_the_checks(tmp_path, echo, hook) -> None:
    receiver = hook()
    echo.down()
    store, monitor = _setup(tmp_path, echo, receiver, failures_before_alert=1, notify_recovery=False)
    monitor.check_all()
    assert [post["state"] for post in receiver.posts] == ["down"]
    echo.up()
    monitor.check_all()
    assert [post["state"] for post in receiver.posts] == ["down"]  # no message for the recovery

    broken = hook(500)
    _, other = _setup(tmp_path / "b", echo, broken, failures_before_alert=1)
    echo.down()
    other.check_all()  # the webhook answers 500: logged, not raised
    assert _state(other).status == "down"


def test_the_schedule_the_history_and_the_opt_out(tmp_path, echo) -> None:
    echo.up()
    store, monitor = _setup(tmp_path, echo, interval_minutes=5)
    start = _now()
    assert monitor.tick(start) is True and monitor.tick(start + timedelta(minutes=4)) is False
    assert monitor.tick(start + timedelta(minutes=5, seconds=1)) is True
    assert len(_state(monitor).history) == 2 and _state(monitor).uptime_percent() == 100.0

    monitor.files.save_settings(HealthSettings(enabled=False))
    assert monitor.tick(start + timedelta(hours=1)) is False

    remote = store.load().remotes[0]
    store.update_remote(remote.id, remote.model_copy(update={"health_check": False}))
    monitor.files.save_settings(HealthSettings(enabled=True))
    state = monitor.check_all()
    assert len(state[remote.id].history) == 2  # a node that is left out is not checked

    for _ in range(3):
        monitor.files.save_state({remote.id: state[remote.id].model_copy(update={"history": state[remote.id].history * 200})})
        monitor.files.save_settings(HealthSettings(enabled=True))
        store.update_remote(remote.id, remote.model_copy(update={"health_check": True}))
        state = monitor.check_all()
    assert len(state[remote.id].history) == HISTORY_LIMIT


def test_a_deleted_node_leaves_the_state(tmp_path, echo) -> None:
    echo.up()
    store, monitor = _setup(tmp_path, echo)
    monitor.check_all()
    assert len(monitor.files.load_state()) == 1
    store.delete_remote(store.load().remotes[0].id)
    monitor.check_all()
    assert monitor.files.load_state() == {}


def test_the_webhook_url_must_be_http() -> None:
    with pytest.raises(ValueError):
        HealthSettings(webhook_url="ftp://x/y")
    assert HealthSettings(webhook_url=" https://hooks.example.org/a ").webhook_url == "https://hooks.example.org/a"


def test_the_pages_the_settings_and_the_kept_webhook(tmp_path, echo, hook) -> None:
    receiver = hook()
    echo.up()
    store = ConfigStore(tmp_path / "config")
    store.add_remote(RemoteNode(name="Main PACS", ae_title="PACS", host="127.0.0.1", port=echo.port))
    app = create_app(store)
    with TestClient(app) as client:
        page = client.get("/node-health").text
        assert "Node health" in page and "Main PACS" in page and "Not checked" in page and ">Off<" in page
        assert "Node health" in client.get("/config/node-health").text

        data = {"enabled": "on", "interval_minutes": "10", "failures_before_alert": "3", "notify_recovery": "on", "webhook_url": receiver.url, "webhook_verify_tls": "on"}
        assert client.post("/config/node-health", data=data, follow_redirects=False).status_code == 303
        saved = app.state.health_monitor.files.load_settings()
        assert saved.enabled and saved.interval_minutes == 10 and saved.webhook_url == receiver.url
        shown = client.get("/config/node-health").text
        assert receiver.url not in shown and "stored; leave empty to keep" in shown  # never shown again

        client.post("/config/node-health", data={**data, "webhook_url": ""}, follow_redirects=False)
        assert app.state.health_monitor.files.load_settings().webhook_url == receiver.url  # an empty field keeps it
        assert client.post("/config/node-health/test-webhook").status_code == 200 and receiver.posts[-1]["state"] == "test"
        refused = client.post("/config/node-health", data={**data, "webhook_url": "ftp://x"}, follow_redirects=False)
        assert refused.status_code == 400 and "http" in refused.text
        client.post("/config/node-health", data={**data, "webhook_url": "", "clear_webhook_url": "on"}, follow_redirects=False)
        assert app.state.health_monitor.files.load_settings().webhook_url == ""

        assert client.post("/node-health/run", follow_redirects=False).status_code == 303
        page = client.get("/node-health?checked=1").text
        assert ">Up<" in page and "All monitored nodes were checked" in page


def test_a_node_can_be_left_out_from_its_form(tmp_path) -> None:
    store = ConfigStore(tmp_path / "config")
    with TestClient(create_app(store)) as client:
        base = {"name": "Modality", "ae_title": "MOD", "host": "127.0.0.1", "port": "104"}
        client.post("/config/remotes", data=base, follow_redirects=False)
        client.post("/config/remotes", data={**base, "name": "Quiet", "ae_title": "QUIET", "skip_health_check": "on"}, follow_redirects=False)
    by_name = {remote.name: remote for remote in store.load().remotes}
    assert by_name["Modality"].health_check is True and by_name["Quiet"].health_check is False
