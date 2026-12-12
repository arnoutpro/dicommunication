"""Each Dicom Import send writes one audit entry (app/import_session.py, _audit_send)."""

from __future__ import annotations

import re
import time
from pathlib import Path

from fastapi.testclient import TestClient

from app.models import RemoteNode
from app.store import ConfigStore
from test_dicom_import import Pacs
from test_dicom_import_page import HX, _form, _start, _wait, folder, pacs  # noqa: F401  (fixtures)


def _entries(client: TestClient, seconds: float = 8.0) -> list[dict]:
    deadline = time.time() + seconds
    while time.time() < deadline:
        rows = [row for row in client.app.state.audit.entries() if row.get("action") == "Run Dicom Import"]
        if rows:
            return rows
        time.sleep(0.05)
    return []


def _studies(client: TestClient, sid: str) -> list[str]:
    return re.findall(r'name="send_study" value="([^"]+)"', client.get(f"/tools/dicom-import/{sid}/body", headers=HX).text)


def test_a_send_writes_one_entry_with_counts_and_no_patient_data(client: TestClient, folder: Path, pacs: Pacs) -> None:
    sid = _start(client, folder)
    fields = _form(_wait(client, sid, "What was found"))
    fields.update({"p0_patient_id": "NEW1", "p0_name": "NEW^NAME"})
    studies = _studies(client, sid)
    client.post(f"/tools/dicom-import/{sid}/send", data={**fields, "remote_id": pacs.remote.id, "decompress": "on", "send_study": studies}, headers=HX)
    _wait(client, sid, "were stored")
    (entry,) = _entries(client)
    assert entry["action"] == "Run Dicom Import" and entry["status"] == "ok"
    assert entry["path"] == f"/tools/dicom-import/{sid}/send" and entry["method"] == "POST"
    detail = entry["detail"]
    assert f"node={pacs.remote.name}" in detail and "via=dimse" in detail and f"studies={len(studies)}" in detail
    assert "files=3 stored=3 failed=0 not_sent=0" in detail and "edits=" in detail and "result=pass" in detail
    for secret in ("NEW1", "NEW^NAME", "ROE", "P2", "IM1", str(folder), *studies):
        assert secret not in detail
    assert client.app.state.audit.verify() == (True, "")


def test_a_send_to_a_dead_pacs_is_recorded_as_failed(client: TestClient, folder: Path, store: ConfigStore) -> None:
    dead = RemoteNode(name="dead", ae_title="DEAD", host="127.0.0.1", port=1)
    store.add_remote(dead)
    sid = _start(client, folder)
    fields = _form(_wait(client, sid, "What was found"))
    client.post(f"/tools/dicom-import/{sid}/send", data={**fields, "remote_id": dead.id, "decompress": "on", "send_study": _studies(client, sid)}, headers=HX)
    _wait(client, sid, "Not sent (3)")
    (entry,) = _entries(client)
    assert entry["status"] == "failed" and "result=fail" in entry["detail"] and "stored=0" in entry["detail"]


def test_a_refused_send_is_not_a_run(client: TestClient, folder: Path, pacs: Pacs) -> None:
    sid = _start(client, folder)
    fields = _form(_wait(client, sid, "What was found"))
    client.post(f"/tools/dicom-import/{sid}/send", data={**fields, "remote_id": pacs.remote.id}, headers=HX)  # nothing ticked
    time.sleep(0.3)
    assert not [row for row in client.app.state.audit.entries() if row.get("action") == "Run Dicom Import"]
