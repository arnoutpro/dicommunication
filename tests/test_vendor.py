"""analyzers/vendor.py: taking a build of hl7-fhir-message-analyzers into Dicommunication."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "analyzers" / "vendor.py"


@pytest.fixture
def vendor(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("analyzers_vendor", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    (tmp_path / "analyzers").mkdir()
    (tmp_path / "CHANGELOG.md").write_text("# Changelog\n\n## 0.1.0\n\n- old\n", encoding="utf-8")
    monkeypatch.setattr(module, "ROOT", tmp_path)
    return module


def _build(folder: Path, *, target: str = "dicommunication", version: str = "0.2.0", crlf: bool = False) -> Path:
    from_names = ["hl7-analyzer.js", "fhir-analyzer.js", "analyzer.css", "analyzer-page.css", "hl7.html", "fhir.html"]
    files = {}
    folder.mkdir(parents=True, exist_ok=True)
    for name in from_names:
        text = f"/* {name} {version} */\nline two\n"
        data = text.replace("\n", "\r\n").encode() if crlf else text.encode()
        (folder / name).write_bytes(data)
        files[name] = hashlib.sha256(text.encode()).hexdigest()  # a manifest hashes the LF text
    manifest = {"name": "x", "version": version, "target": target, "commit": "a" * 40, "files": files}
    (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return folder


def test_a_build_is_copied_into_place_and_recorded(vendor, tmp_path) -> None:
    assert vendor.main([str(_build(tmp_path / "build"))]) == 0
    assert (tmp_path / "app/static/js/analyzers/hl7-analyzer.js").read_text() == "/* hl7-analyzer.js 0.2.0 */\nline two\n"
    assert (tmp_path / "app/templates/partials/fhir_analyzer_body.html").exists()
    upstream = json.loads((tmp_path / "analyzers/UPSTREAM.json").read_text())
    assert upstream["version"] == "0.2.0" and upstream["commit"] == "a" * 40
    assert set(upstream["files"]) == set(vendor.DESTINATIONS.values())


def test_files_with_windows_line_endings_are_taken_as_the_same_files(vendor, tmp_path) -> None:
    assert vendor.main([str(_build(tmp_path / "build", crlf=True))]) == 0
    written = (tmp_path / "app/static/css/analyzer.css").read_bytes()
    assert b"\r" not in written


def test_a_file_that_does_not_match_the_manifest_is_refused(vendor, tmp_path, capsys) -> None:
    build = _build(tmp_path / "build")
    (build / "hl7.html").write_text("tampered", encoding="utf-8")
    assert vendor.main([str(build)]) == 1
    assert "does not match" in capsys.readouterr().err
    assert not (tmp_path / "analyzers/UPSTREAM.json").exists()


def test_a_build_for_another_site_is_refused(vendor, tmp_path, capsys) -> None:
    assert vendor.main([str(_build(tmp_path / "build", target="website"))]) == 1
    assert "not 'dicommunication'" in capsys.readouterr().err


def test_the_changelog_note_goes_under_changes_in_unreleased(vendor) -> None:
    note = vendor.add_changelog_note
    plain = "# Changelog\n\n## 0.1.0\n\n- old\n"
    created = note(plain, "0.2.0", "https://example.org/r")
    assert created.startswith("# Changelog\n\n## Unreleased\n\n### Changes\n\n- **The HL7 and FHIR analyzers are updated to version 0.2.0.**")
    assert "[release notes](https://example.org/r)" in created and created.endswith("## 0.1.0\n\n- old\n")

    without_changes = "# Changelog\n\n## Unreleased\n\n### New\n\n- a thing\n\n## 0.1.0\n\n- old\n"
    added = note(without_changes, "0.2.0")
    assert added.index("### New") < added.index("### Changes") < added.index("## 0.1.0")
    assert added.count("### Changes") == 1

    with_changes = "# Changelog\n\n## Unreleased\n\n### Changes\n\n- earlier\n\n## 0.1.0\n\n- old\n"
    top = note(with_changes, "0.2.0")
    assert top.index("updated to version 0.2.0") < top.index("- earlier")
    assert top.count("### Changes") == 1

    only_unreleased = "# Changelog\n\n## Unreleased\n\n### New\n\n- a thing\n"
    assert note(only_unreleased, "0.2.0").endswith("updated to version 0.2.0.** Taken from the `0.2.0` release of `hl7-fhir-message-analyzers` (see `analyzers/UPSTREAM.json`).\n")


def test_the_changelog_note_is_not_added_twice(vendor) -> None:
    once = vendor.add_changelog_note("# Changelog\n\n## 0.1.0\n\n- old\n", "0.2.0")
    assert vendor.add_changelog_note(once, "0.2.0") == once
    assert vendor.add_changelog_note(once, "0.3.0").count("The HL7 and FHIR analyzers are updated") == 2


def test_the_changelog_is_changed_only_when_asked(vendor, tmp_path) -> None:
    before = (tmp_path / "CHANGELOG.md").read_text()
    vendor.main([str(_build(tmp_path / "build"))])
    assert (tmp_path / "CHANGELOG.md").read_text() == before
    vendor.main([str(_build(tmp_path / "build2", version="0.3.0")), "--changelog", "--release-url", "https://example.org/r"])
    assert "updated to version 0.3.0" in (tmp_path / "CHANGELOG.md").read_text()


def test_taking_the_same_version_again_adds_no_changelog_line(vendor, tmp_path) -> None:
    vendor.main([str(_build(tmp_path / "build")), "--changelog"])
    after_first = (tmp_path / "CHANGELOG.md").read_text()
    assert after_first.count("updated to version 0.2.0") == 1
    vendor.main([str(_build(tmp_path / "again")), "--changelog"])
    assert (tmp_path / "CHANGELOG.md").read_text() == after_first
    vendor.main([str(_build(tmp_path / "next", version="0.3.0")), "--changelog"])
    assert (tmp_path / "CHANGELOG.md").read_text().count("The HL7 and FHIR analyzers are updated") == 2
