"""The DICOM Tag Compare page and its files (tagcompare/, app/static/js/tagcompare/)."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "app" / "static" / "js" / "tagcompare" / "dicom-compare.js"


def test_dicom_tag_compare_is_a_page_in_the_sidebar(client) -> None:
    page = client.get("/tools/dicom-compare")
    assert page.status_code == 200
    html = page.text
    assert "DICOM Tag Compare" in html and 'id="dcmp-workbench"' in html
    assert "data-dcmp-input=\"a\"" in html and "data-dcmp-compare" in html
    assert "css/dicom-compare.css" in html and "js/tagcompare/dicom-compare.js" in html
    assert re.search(r'href="[^"]*/tools/dicom-compare"', html)


def test_the_page_and_its_files_are_served_and_load_nothing_from_elsewhere(client) -> None:
    html = client.get("/tools/dicom-compare").text
    for path in re.findall(r'(?:src|href)="(/static/[^"?]+)', html):
        assert client.get(path).status_code == 200, path
    assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", html)  # no inline script: the CSP allows scripts from /static only
    assert not re.search(r'(?:src|href)="https?://', html)
    css = (ROOT / "app" / "static" / "css" / "dicom-compare.css").read_text(encoding="utf-8")
    assert "https://" not in css and "@import" not in css and "http://" not in css.replace("http://www.w3.org", "")


def test_nothing_is_kept_in_the_browser_and_nothing_is_uploaded() -> None:
    js = SCRIPT.read_text(encoding="utf-8")
    assert "localStorage" not in js and "sessionStorage" not in js
    assert "fetch(" not in js and "XMLHttpRequest" not in js and "sendBeacon" not in js
    assert "pacsadministration" not in js


def test_the_page_has_no_website_chrome_and_keeps_help_and_privacy(client) -> None:
    html = client.get("/tools/dicom-compare").text
    for gone in ("data-dcmp-config", "sim-brand", "pacsadministration", "/privacy/", "PACS Administration"):
        assert gone not in html, gone
    assert "data-dcmp-help-open" in html and "data-dcmp-privacy-open" in html  # the dialogs can still be opened


def _digest(path: Path) -> str:
    """SHA-256 of the text with LF line endings, as tagcompare/vendor.py records it (a Windows checkout has CRLF)."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def test_the_files_are_the_ones_taken_from_the_dicomtagcompare_repository() -> None:
    """The script, stylesheets and page markup are not edited here: `tagcompare/vendor.py` takes a build of
    arnoutpro/dicomtagcompare and records its checksums in tagcompare/UPSTREAM.json."""
    upstream = json.loads((ROOT / "tagcompare" / "UPSTREAM.json").read_text(encoding="utf-8"))
    assert upstream["source"] == "arnoutpro/dicomtagcompare"
    assert upstream["version"] and upstream["commit"]
    assert len(upstream["files"]) == 4
    for name, expected in upstream["files"].items():
        assert _digest(ROOT / name) == expected, f"{name} differs from the recorded build: change it in dicomtagcompare and run tagcompare/vendor.py"


def test_the_tool_is_for_operators_and_listed_with_the_other_tools(client) -> None:
    from app.auth import OPERATOR, policy_for

    assert policy_for("GET", "/tools/dicom-compare").role == OPERATOR
    ids = {tool["id"] for tool in client.get("/api/tools").json()}
    assert "dicom-compare" in ids
    result = client.post("/api/tools/dicom-compare/run", json={}).json()
    assert result["ok"] is True and "browser" in result["summary"]
