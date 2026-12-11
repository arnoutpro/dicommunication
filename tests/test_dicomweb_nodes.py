"""A DICOMweb URL on a saved remote node: validation, saving, export, node test and the checks page."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import create_app
from app.models import RemoteNode
from app.settings_transfer import export_settings
from app.store import ConfigStore
from tests.test_dicomweb import Server  # noqa: F401  (the fake DICOMweb server)


def _node(**extra) -> RemoteNode:
    return RemoteNode(name="pacs", ae_title="PACS", host="127.0.0.1", port=104, **extra)


@pytest.mark.parametrize("url", ["ftp://x", "pacs.example.org", "https://u:p@x/dicom-web", "https://x/dicom-web?a=1"])
def test_a_bad_dicomweb_url_is_refused(url) -> None:
    with pytest.raises(ValidationError):
        _node(dicomweb_url=url)


def test_a_web_method_needs_the_url_and_the_url_loses_its_trailing_slash() -> None:
    for field in ({"query_method": "qido-rs"}, {"store_method": "stow-rs"}, {"retrieve_method": "wado-rs"}):
        with pytest.raises(ValidationError):
            _node(**field)
    assert _node(dicomweb_url="https://x/dicom-web/", query_method="qido-rs").dicomweb_url == "https://x/dicom-web"
    with pytest.raises(ValidationError):
        _node(dicomweb_url="https://x/d", dicomweb_authorization="a\nb")


def test_the_authorization_is_kept_when_the_form_leaves_it_empty_and_never_exported(tmp_path) -> None:
    store = ConfigStore(tmp_path / "config")
    app = create_app(store)
    data = {"name": "pacs", "ae_title": "PACS", "host": "127.0.0.1", "port": "104", "dicomweb_url": "https://x/dicom-web",
            "dicomweb_authorization": "Bearer sesame", "dicomweb_verify_tls": "on", "query_method": "qido-rs", "store_method": "c-store"}
    with TestClient(app) as client:
        assert client.post("/config/remotes", data=data, follow_redirects=False).status_code == 303
        node = store.load().remotes[0]
        assert node.dicomweb_authorization == "Bearer sesame" and node.query_method == "qido-rs"
        page = client.get(f"/config/remotes?edit={node.id}").text
        assert "sesame" not in page and "stored; leave empty to keep" in page
        client.post("/config/remotes", data={**data, "remote_id": node.id, "dicomweb_authorization": ""}, follow_redirects=False)
        assert store.load().remotes[0].dicomweb_authorization == "Bearer sesame"
        client.post("/config/remotes", data={**data, "remote_id": node.id, "dicomweb_authorization": "", "clear_dicomweb_authorization": "on"}, follow_redirects=False)
        assert store.load().remotes[0].dicomweb_authorization == ""
        client.post("/config/remotes", data={**data, "remote_id": node.id, "dicomweb_authorization": "Bearer again"}, follow_redirects=False)
    exported = json.dumps(export_settings(store, ["remotes"]))
    assert "again" not in exported and "dicomweb_url" in exported


def test_the_node_test_runs_the_dicomweb_checks_for_a_node_with_a_url(tmp_path) -> None:
    server = Server()
    try:
        store = ConfigStore(tmp_path / "config")
        with TestClient(create_app(store)) as client:
            body = client.post("/config/remotes/test", data={
                "name": "x", "ae_title": "PACS", "host": "127.0.0.1", "port": "1", "dicomweb_url": server.url, "dicomweb_verify_tls": "on",
            }).text
    finally:
        server.stop()
    assert "DICOMweb: QIDO-RS studies" in body and "DICOMweb: WADO-RS instance" in body
    assert "The DICOM side could not be reached" in body and "The DICOMweb checks above ran" in body


def test_the_checks_page_runs_a_saved_node_with_its_own_url_and_authorization(tmp_path) -> None:
    server = Server("auth")
    try:
        store = ConfigStore(tmp_path / "config")
        store.add_remote(_node(dicomweb_url=server.url, dicomweb_authorization="Bearer sesame"))
        node = store.load().remotes[0]
        with TestClient(create_app(store)) as client:
            page = client.get("/tools/dicomweb").text
            assert "Saved node" in page and "sesame" not in page
            result = client.post("/tools/dicomweb/run", data={"node_id": node.id}, headers={"HX-Request": "true"}).text
    finally:
        server.stop()
    assert "all 6 check(s) passed" in result and "sesame" not in result
    assert "Bearer sesame" in server.auth_seen
