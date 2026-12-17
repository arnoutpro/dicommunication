"""Add as preset: a tag of the All tags panel becomes a default column of Dicomtag Analytics."""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from app import tag_dump, viewer
from test_tag_dump import _with_extras
from test_viewer import STUDY, _app


@pytest.fixture(autouse=True)
def _empty_store():
    viewer.VIEWS.clear()
    yield
    viewer.VIEWS.clear()


def test_a_tag_gets_its_analytics_key_only_at_the_top_level() -> None:
    report = tag_dump.collect([_with_extras(1, private=True)])
    by_tag = {row.tag: row for row in report.rows}
    assert by_tag["(0018,1030)"].keyword == "ProtocolName"
    private = next(row for row in report.rows if row.private and row.first == "secret setting")
    assert private.keyword == "(0019,1010)@ACME_TEST:LO"
    nested = next(row for row in report.rows if row.depth == 1)
    assert nested.keyword == ""
    creator = next(row for row in report.rows if row.tag == "(0019,0010)")
    assert creator.keyword == ""


def test_add_and_remove_a_preset_and_it_shows_on_a_blank_analytics_form(tmp_path) -> None:
    server, app, remote = _app(tmp_path)
    try:
        with TestClient(app) as client:
            opened = client.post("/tools/c-find-advanced/view", data={"remote_id": remote.id, "study_uid": STUDY}).text
            token = re.search(r'data-viewer-src="[^"]*/view/([A-Za-z0-9_-]+)/"', opened).group(1)
            panel = client.get(f"/tools/c-find-advanced/view/{token}/tags").text
            assert "Add as preset" in panel

            added = client.post("/tools/c-find-advanced/presets", data={"keyword": "ProtocolName", "action": "add"})
            assert added.status_code == 200 and "Remove" in added.text and "preset" in added.text
            assert app.state.store.load().analytics_tags == ["ProtocolName"]
            client.post("/tools/c-find-advanced/presets", data={"keyword": "ProtocolName", "action": "add"})
            assert app.state.store.load().analytics_tags == ["ProtocolName"]  # no duplicate

            form = client.get("/tools/c-find-advanced").text
            assert 'data-keyword="ProtocolName"' in form
            assert "<code>ProtocolName</code>" in client.get("/config/viewer").text

            gone = client.post("/tools/c-find-advanced/presets", data={"keyword": "ProtocolName", "action": "remove"})
            assert gone.status_code == 200 and "Add as preset" in gone.text
            assert app.state.store.load().analytics_tags == []
            assert 'data-keyword="ProtocolName"' not in client.get("/tools/c-find-advanced").text
    finally:
        server.shutdown()


def test_a_tag_that_cannot_be_a_key_is_refused_and_config_removal_works(tmp_path) -> None:
    server, app, remote = _app(tmp_path)
    try:
        with TestClient(app) as client:
            assert client.post("/tools/c-find-advanced/presets", data={"keyword": "PixelData"}).status_code == 400
            assert client.post("/tools/c-find-advanced/presets", data={"keyword": "nonsense"}).status_code == 400
            assert app.state.store.load().analytics_tags == []
            client.post("/tools/c-find-advanced/presets", data={"keyword": "PatientWeight"})
            moved = client.post("/config/viewer/tags/remove", data={"keyword": "PatientWeight"}, follow_redirects=False)
            assert moved.status_code == 303 and app.state.store.load().analytics_tags == []
    finally:
        server.shutdown()


def test_the_tag_list_offers_every_addable_tag_and_the_vendor_fields(tmp_path) -> None:
    server, app, remote = _app(tmp_path)
    try:
        with TestClient(app) as client:
            body = client.get("/tools/c-find-advanced/tag-catalog").json()
            tags = {item["keyword"]: item for item in body["tags"]}
            assert len(tags) > 3000 and tags["PatientWeight"]["tag"] == "(0010,1030)"
            assert "PixelData" not in tags and "ReferencedStudySequence" not in tags  # not queryable
            assert tags["PatientName"].get("in_form") == 1  # already a field of the form
            vendor = [item for item in body["tags"] if item.get("creator") == "ELSCINT1"]
            assert vendor and all(item["in_form"] == 1 for item in vendor)
            page = client.get("/tools/c-find-advanced").text
            assert "data-find-tag-filter" in page and "data-find-presets=" in page
    finally:
        server.shutdown()
