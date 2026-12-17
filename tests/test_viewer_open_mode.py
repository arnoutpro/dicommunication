"""Quick View setting: open in the same tab, a new tab or a new window (Configuration > Quick View)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app
from app.models import ViewerSettings
from app.store import ConfigStore


def _client(tmp_path) -> tuple[TestClient, ConfigStore]:
    store = ConfigStore(tmp_path / "config")
    return TestClient(create_app(store)), store


def test_the_default_is_the_dialog_and_it_survives_a_reload(tmp_path) -> None:
    client, store = _client(tmp_path)
    with client:
        assert store.load().viewer.open_mode == "dialog"
        page = client.get("/config/viewer").text
        assert 'value="dialog" checked' in page
        assert client.post("/config/viewer", data={"open_mode": "window"}, follow_redirects=False).status_code == 303
    assert ConfigStore(tmp_path / "config").load().viewer.open_mode == "window"


def test_an_unknown_mode_is_refused_and_nothing_changes(tmp_path) -> None:
    client, store = _client(tmp_path)
    with client:
        response = client.post("/config/viewer", data={"open_mode": "popup-of-doom"})
        assert response.status_code == 400
    assert store.load().viewer == ViewerSettings()


def test_the_standalone_viewer_page_asks_for_the_viewer_on_load(tmp_path) -> None:
    client, _store = _client(tmp_path)
    with client:
        page = client.get(
            "/tools/c-find-advanced/view/page",
            params={"remote_id": "r1", "study_uid": "1.2.3", "series_uid": "1.2.3.4"},
        ).text
    assert "data-viewer-page" in page and 'hx-trigger="load"' in page
    assert 'hx-post="/tools/c-find-advanced/view"' in page
    assert "1.2.3.4" in page and "<aside" not in page  # no sidebar


def test_the_result_carries_the_chosen_mode_for_the_view_button(tmp_path) -> None:
    from test_viewer import STUDY, _app

    server, app, remote = _app(tmp_path)
    try:
        with TestClient(app) as client:
            client.post("/config/viewer", data={"open_mode": "tab"})
            data = {"remote_id": remote.id, "level": "STUDY", "include": ["StudyInstanceUID"], "key_StudyDate": "20260101"}
            html = client.post("/tools/c-find-advanced/run", data=data, headers={"HX-Request": "true"}).text
            assert 'data-viewer-mode="tab"' in html and "data-viewer-page-url=" in html
    finally:
        server.shutdown()


def test_tags_and_retrieve_details_have_header_buttons_and_panes_in_place_of_the_images(tmp_path) -> None:
    from test_viewer import STUDY, _app

    server, app, remote = _app(tmp_path)
    try:
        with TestClient(app) as client:
            data = {"remote_id": remote.id, "level": "STUDY", "include": ["StudyInstanceUID"], "key_StudyDate": "20260101"}
            result = client.post("/tools/c-find-advanced/run", data=data, headers={"HX-Request": "true"}).text
            assert 'data-viewer-show="tags"' in result and 'data-viewer-show="details"' in result  # next to Close
            opened = client.post("/tools/c-find-advanced/view", data={"remote_id": remote.id, "study_uid": STUDY}).text
            assert 'data-viewer-pane="images"' in opened
            assert 'data-viewer-pane="tags"' in opened and "data-viewer-tags-load" in opened
            assert 'data-viewer-pane="details"' in opened and "Retrieve details" in opened
            page = client.get("/tools/c-find-advanced/view/page", params={"study_uid": STUDY}).text
            assert 'data-viewer-show="tags"' in page and 'data-viewer-show="details"' in page
    finally:
        server.shutdown()
