"""The optional update check: it asks GitHub's release list, compares versions, and only ever tells."""

from __future__ import annotations

import json
import threading
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.store import ConfigStore
from app.update_check import (
    CHECK_EVERY, RETRY_AFTER_ERROR, UpdateChecker, UpdateSettings, _now, fetch_latest, is_newer, parse_version,
)


class FakeGitHub:
    def __init__(self, payload=None, status=200) -> None:
        self.payload = payload if payload is not None else {
            "tag_name": "v9.9.9", "html_url": "https://github.com/arnoutpro/dicommunication/releases/tag/v9.9.9",
            "published_at": "2030-01-02T03:04:05Z", "body": "<script>alert(1)</script>",
        }
        self.status = status
        self.requests: list[dict] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                outer.requests.append(dict(self.headers))
                body = json.dumps(outer.payload).encode()
                self.send_response(outer.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}/latest"

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()


@pytest.fixture()
def github():
    made = []

    def make(**kw):
        made.append(FakeGitHub(**kw))
        return made[-1]

    yield make
    for item in made:
        item.stop()


def test_versions_compare_numerically_not_as_text() -> None:
    assert parse_version("v0.20.1") == (0, 20, 1) and parse_version("0.20.1-rc1") == (0, 20, 1) and parse_version("latest") is None
    assert is_newer("0.20.10", "0.20.9") and is_newer("v1.0.0", "0.99.99") and not is_newer("0.20.1", "0.20.1")
    assert not is_newer("0.19.0", "0.20.1") and not is_newer("garbage", "0.20.1") and not is_newer("0.21.0", "dev")


def test_the_latest_release_is_read_and_the_request_carries_nothing_about_this_install(github) -> None:
    server = github()
    state, error = fetch_latest(server.url)
    assert error == "" and state.latest_version == "9.9.9" and state.published == "2030-01-02"
    assert state.release_url.endswith("/releases/tag/v9.9.9")
    sent = server.requests[0]
    assert sent["User-Agent"] == "Dicommunication" and "Authorization" not in sent and "Cookie" not in sent


def test_bad_answers_give_a_reason_and_a_foreign_link_is_dropped(github) -> None:
    assert "limiting" in fetch_latest(github(status=403).url)[1]
    assert "no release" in fetch_latest(github(status=404).url)[1]
    assert "answered 500" in fetch_latest(github(status=500).url)[1]
    assert "not a release" in fetch_latest(github(payload={"nope": 1}).url)[1]
    assert "cannot read" in fetch_latest(github(payload={"tag_name": "nightly"}).url)[1]
    for link in ("http://github.com/x", "https://evil.example/x", "javascript:alert(1)"):
        state, _ = fetch_latest(github(payload={"tag_name": "v1.2.3", "html_url": link}).url)
        assert state.release_url == ""
    assert fetch_latest("http://127.0.0.1:9/")[0] is None  # nothing listens there: a reason, not an exception


def test_it_checks_only_when_on_and_due_and_keeps_the_last_answer_on_a_failure(tmp_path, github) -> None:
    server = github()
    checker = UpdateChecker(tmp_path, "0.20.1", server.url)
    assert checker.tick() is False and server.requests == []  # off by default: no request at all
    checker.files.save_settings(UpdateSettings(enabled=True))
    start = _now()
    assert checker.tick(start) is True and len(server.requests) == 1
    assert checker.tick(start + CHECK_EVERY - timedelta(minutes=1)) is False
    assert checker.available().latest_version == "9.9.9"

    server.status = 500
    assert checker.tick(start + CHECK_EVERY + timedelta(seconds=1)) is True
    assert checker.state.error and checker.state.latest_version == "9.9.9"  # the earlier answer is kept
    assert checker.tick(start + CHECK_EVERY + RETRY_AFTER_ERROR - timedelta(minutes=5)) is False
    assert checker.tick(start + CHECK_EVERY + RETRY_AFTER_ERROR + timedelta(minutes=1)) is True  # retried after an hour, not a day

    again = UpdateChecker(tmp_path, "0.20.1", server.url)  # the state survives a restart
    assert again.state.latest_version == "9.9.9"
    checker.files.save_settings(UpdateSettings(enabled=False))
    assert checker.available() is None  # switched off: nothing is shown


def test_nothing_is_shown_when_this_is_the_latest_version(tmp_path, github) -> None:
    checker = UpdateChecker(tmp_path, "9.9.9", github().url)
    checker.files.save_settings(UpdateSettings(enabled=True))
    checker.check_now()
    assert checker.available() is None


def test_the_pages_the_banner_and_the_switch(tmp_path, github) -> None:
    server = github()
    store = ConfigStore(tmp_path / "config")
    app = create_app(store)
    app.state.update_checker.url = server.url
    with TestClient(app) as client:
        assert "available" not in client.get("/about").text and server.requests == []
        assert "Updates" in client.get("/config/updates").text

        assert client.post("/config/updates", data={"enabled": "on"}, follow_redirects=False).status_code == 303
        assert len(server.requests) == 1  # turning it on checks at once
        about = client.get("/about").text
        assert "v9.9.9 is available" in about and "releases/tag/v9.9.9" in about
        assert "<script>alert(1)" not in about  # the release body is never shown
        assert "v9.9.9 is available" in client.get("/").text  # the sidebar note, on every page

        status = client.get("/config/updates").text
        assert "v9.9.9" in status and "published 2030-01-02" in status

        client.post("/config/updates", data={}, follow_redirects=False)  # unticked: off
        assert "Install it the same way" not in client.get("/about").text  # no banner while it is off
        assert "is available" not in client.get("/").text  # and no sidebar note
        assert client.post("/config/updates/check", follow_redirects=False).status_code == 303  # an explicit click still asks
        assert len(server.requests) == 2
        assert "Checked." in client.get("/config/updates?checked=1").text


def test_the_about_page_has_a_check_button_that_works_while_the_daily_check_is_off(tmp_path, github) -> None:
    server = github()
    app = create_app(ConfigStore(tmp_path / "config"))
    app.state.update_checker.url = server.url
    with TestClient(app) as client:
        about = client.get("/about").text
        assert "Check for updates" in about and "Not checked yet" in about and server.requests == []

        reply = client.post("/about/check-updates", follow_redirects=False)
        assert reply.status_code == 303 and reply.headers["location"] == "/about?update=checked"
        assert len(server.requests) == 1 and not app.state.update_checker.files.load_settings().enabled  # still off
        after = client.get("/about?update=checked").text
        assert "v9.9.9 is available." in after and "releases/tag/v9.9.9" in after
        assert "is available" not in client.get("/").text  # no sidebar note while the daily check is off

        server.payload = {"tag_name": "v0.0.1"}
        client.post("/about/check-updates")
        assert "This is the latest release (v0.0.1)" in client.get("/about?update=checked").text
        server.status = 500
        client.post("/about/check-updates")
        assert "answered 500" in client.get("/about?update=checked").text


def test_only_an_administrator_may_press_the_button(tmp_path, github) -> None:
    from app.auth import ADMIN, policy_for

    rule = policy_for("POST", "/about/check-updates")
    assert rule is not None and rule.role == ADMIN


BASE = "https://github.com/arnoutpro/dicommunication/releases/download/v9.9.9/"


def _asset(name: str, url: str | None = None, size: int = 42 * 1024 * 1024) -> dict:
    return {"name": name, "browser_download_url": url or BASE + name, "size": size}


def test_only_installers_on_this_projects_release_downloads_become_links(github) -> None:
    payload = {
        "tag_name": "v9.9.9", "html_url": "https://github.com/arnoutpro/dicommunication/releases/tag/v9.9.9",
        "assets": [
            _asset("Dicommunication-9.9.9.msi"),
            _asset("Dicommunication-9.9.9.dmg", size=0),
            _asset("notes.txt"),  # not an installer
            _asset("evil.msi", "https://example.com/arnoutpro/dicommunication/releases/download/v9.9.9/evil.msi"),
            _asset("other.msi", "https://github.com/someone-else/repo/releases/download/v1/other.msi"),
            _asset("plain.msi", "http://github.com/arnoutpro/dicommunication/releases/download/v9.9.9/plain.msi"),
            "not a dict",
        ],
    }
    state, _ = fetch_latest(github(payload=payload).url)
    assert [d.name for d in state.downloads] == ["Dicommunication-9.9.9.msi", "Dicommunication-9.9.9.dmg"]
    assert [d.label for d in state.downloads] == ["Windows installer", "macOS installer"]
    assert state.downloads[0].megabytes == "42 MB" and state.downloads[1].megabytes == ""


def test_a_release_without_assets_has_no_download_links(github) -> None:
    state, _ = fetch_latest(github().url)
    assert state.downloads == []
    state, _ = fetch_latest(github(payload={"tag_name": "v9.9.9", "assets": "nope"}).url)
    assert state.downloads == []


def test_the_download_links_show_on_about_the_dashboard_and_the_updates_page(tmp_path, github) -> None:
    payload = {
        "tag_name": "v9.9.9", "html_url": "https://github.com/arnoutpro/dicommunication/releases/tag/v9.9.9",
        "assets": [_asset("Dicommunication-9.9.9.msi"), _asset("Dicommunication-9.9.9.dmg")],
    }
    server = github(payload=payload)
    app = create_app(ConfigStore(tmp_path / "config"))
    app.state.update_checker.url = server.url
    with TestClient(app) as client:
        client.post("/config/updates", data={"enabled": "on"}, follow_redirects=False)
        for path in ("/about", "/", "/config/updates"):
            html = client.get(path).text
            assert f'href="{BASE}Dicommunication-9.9.9.msi"' in html, path
            assert "Download the Windows installer (42 MB)" in html and "Download the macOS installer" in html, path
