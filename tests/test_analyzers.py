"""The HL7 Analyzer page and its built script (analyzers/, app/static/js/analyzers/)."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "app" / "static"
BUNDLE = STATIC / "js" / "analyzers" / "hl7-analyzer.js"
FHIR_BUNDLE = STATIC / "js" / "analyzers" / "fhir-analyzer.js"
BUNDLES = (BUNDLE, FHIR_BUNDLE)


def test_the_hl7_analyzer_is_a_page_in_the_hl7_menu(client) -> None:
    page = client.get("/tools/hl7-analyzer")
    assert page.status_code == 200
    html = page.text
    assert "HL7 Analyzer" in html
    assert 'id="hl7-workbench"' in html and "data-hl7-input" in html
    assert "css/analyzer.css" in html and "js/analyzers/hl7-analyzer.js" in html
    # In the sidebar next to HL7 send, under the HL7 group.
    assert re.search(r'href="[^"]*/tools/hl7-send"', html) and re.search(r'href="[^"]*/tools/hl7-analyzer"', html)
    assert client.get("/tools/hl7-analyzer").status_code == 200


def test_the_page_and_its_files_are_served_and_load_nothing_from_elsewhere(client) -> None:
    html = client.get("/tools/hl7-analyzer").text
    for path in re.findall(r'(?:src|href)="(/static/[^"?]+)', html):
        assert client.get(path).status_code == 200, path
    assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", html)  # no inline script: the CSP allows scripts from /static only
    assert not re.search(r'(?:src|href)="https?://', html)
    css = (STATIC / "css" / "analyzer.css").read_text(encoding="utf-8")
    assert "http://" not in css.replace("http://www.w3.org", "") and "https://" not in css and "@import" not in css


def test_nothing_is_kept_in_the_browser_and_nothing_is_uploaded() -> None:
    for bundle in BUNDLES:
        js = bundle.read_text(encoding="utf-8")
        assert "localStorage" not in js, bundle.name  # no remembered message, no saved snippets
        assert "fetch(" not in js and "XMLHttpRequest" not in js and "sendBeacon" not in js, bundle.name
        assert "pacsadministration" not in js, bundle.name


def test_the_page_has_no_remember_snippet_worklist_or_config_controls(client) -> None:
    html = client.get("/tools/hl7-analyzer").text
    for gone in ("data-hl7-persist", "data-hl7-snippet", "data-hl7-bridge", "data-hl7-config", "Remember last message", "pacsadministration"):
        assert gone not in html, gone
    # The HL7 analyzer can open the FHIR analyzer, which exists now.
    assert "data-hl7-fhir-open" in html and 'data-fhir-url="/tools/fhir-analyzer"' in html


def test_a_message_can_be_handed_to_hl7_send_and_the_send_page_picks_it_up(client) -> None:
    html = client.get("/tools/hl7-analyzer").text
    assert html.count("data-hl7-send-from=") == 3
    assert 'data-send-url="/tools/hl7-send"' in html
    key = "az-handoff-hl7-send"
    assert key in BUNDLE.read_text(encoding="utf-8")  # the analyzer stores it ...
    assert key in (STATIC / "js" / "app.js").read_text(encoding="utf-8")  # ... and the send page reads it


def _source_fingerprint() -> str:
    """The same recipe as analyzers/build.mjs: files sorted by path relative to src, each as path, NUL, bytes, NUL."""
    root = ROOT / "analyzers" / "src"
    digest = hashlib.sha256()
    for path in sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()):
        # CRLF to LF: a Windows checkout may have converted the line endings, and the build hashed the LF text.
        digest.update(path.encode("utf-8") + b"\0" + (root / path).read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return digest.hexdigest()


def test_the_built_script_is_what_the_sources_say() -> None:
    """The committed bundle is built from analyzers/src. This fails when a source was edited and `npm run build`
    in analyzers/ was not run, so the page would still serve the old script."""
    fingerprint = _source_fingerprint()
    for bundle in BUNDLES:
        match = re.search(r"source-sha256: ([0-9a-f]{64})", bundle.read_text(encoding="utf-8")[:400])
        assert match, f"{bundle.name} has no source fingerprint"
        assert match.group(1) == fingerprint, "analyzers/src changed: run `npm install && npm run build` in analyzers/"


def test_the_analyzer_page_is_for_operators_like_the_other_tool_pages() -> None:
    from app.auth import ADMIN, OPERATOR, policy_for

    assert policy_for("GET", "/tools/hl7-analyzer").role == OPERATOR
    assert policy_for("GET", "/tools/hl7-send").role == OPERATOR
    assert OPERATOR != ADMIN


def test_the_fhir_analyzer_is_a_page_in_a_new_fhir_menu(client) -> None:
    page = client.get("/tools/fhir-analyzer")
    assert page.status_code == 200
    html = page.text
    assert "FHIR Analyzer" in html and 'id="fhir-workbench"' in html and "data-fhir-input" in html
    assert "js/analyzers/fhir-analyzer.js" in html and "css/analyzer.css" in html
    # Its own group in the sidebar, after HL7.
    assert re.search(r">\s*FHIR\s*<", html) and re.search(r'href="[^"]*/tools/fhir-analyzer"', html)
    assert html.index("/tools/hl7-analyzer") < html.index("/tools/fhir-analyzer")  # in the sidebar, after the HL7 group
    for path in re.findall(r'(?:src|href)="(/static/[^"?]+)', html):
        assert client.get(path).status_code == 200, path
    assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", html)
    assert not re.search(r'(?:src|href)="https?://', html)
    for gone in ("data-fhir-persist", "data-fhir-snippet", "data-fhir-config", "Remember last message", "pacsadministration"):
        assert gone not in html, gone
    assert 'data-hl7-url="/tools/hl7-analyzer"' in html


def test_a_bundle_goes_from_the_hl7_analyzer_to_the_fhir_analyzer() -> None:
    key = "az-handoff-fhir"
    assert key in BUNDLE.read_text(encoding="utf-8") and key in FHIR_BUNDLE.read_text(encoding="utf-8")


def test_the_fhir_analyzer_is_for_operators_too() -> None:
    from app.auth import OPERATOR, policy_for

    assert policy_for("GET", "/tools/fhir-analyzer").role == OPERATOR


def test_the_fhir_tool_is_listed_with_the_other_tools(client) -> None:
    ids = {tool["id"] for tool in client.get("/api/tools").json()}
    assert {"hl7-analyzer", "fhir-analyzer"} <= ids
    result = client.post("/api/tools/fhir-analyzer/run", json={}).json()
    assert result["ok"] is True and "browser" in result["summary"]
