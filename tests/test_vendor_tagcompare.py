"""tagcompare/vendor.py: taking a build of dicomtagcompare into Dicommunication."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "tagcompare" / "vendor.py"
FILES = ["dicom-compare.js", "compare.css", "compare-page.css", "compare.html"]


@pytest.fixture
def vendor(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("tagcompare_vendor", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    (tmp_path / "tagcompare").mkdir()
    (tmp_path / "CHANGELOG.md").write_text("# Changelog\n\n## 0.1.0\n\n- old\n", encoding="utf-8")
    monkeypatch.setattr(module, "ROOT", tmp_path)
    return module


def _build(folder: Path, *, target: str = "dicommunication", version: str = "0.2.0", crlf: bool = False) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    files = {}
    for name in FILES:
        text = f"/* {name} {version} */\nline two\n"
        (folder / name).write_bytes(text.replace("\n", "\r\n").encode() if crlf else text.encode())
        files[name] = hashlib.sha256(text.encode()).hexdigest()
    manifest = {"name": "dicomtagcompare", "version": version, "target": target, "commit": "b" * 40, "files": files}
    (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return folder


def test_a_build_is_copied_into_place_and_recorded(vendor, tmp_path) -> None:
    assert vendor.main([str(_build(tmp_path / "build"))]) == 0
    assert (tmp_path / "app/static/js/tagcompare/dicom-compare.js").read_text() == "/* dicom-compare.js 0.2.0 */\nline two\n"
    assert (tmp_path / "app/templates/partials/dicom_compare_body.html").exists()
    upstream = json.loads((tmp_path / "tagcompare/UPSTREAM.json").read_text())
    assert upstream["source"] == "arnoutpro/dicomtagcompare" and upstream["version"] == "0.2.0"
    assert set(upstream["files"]) == set(vendor.DESTINATIONS.values()) and len(upstream["files"]) == 4


def test_windows_line_endings_are_taken_as_the_same_files(vendor, tmp_path) -> None:
    assert vendor.main([str(_build(tmp_path / "build", crlf=True))]) == 0
    assert b"\r" not in (tmp_path / "app/static/css/dicom-compare.css").read_bytes()


def test_a_file_that_does_not_match_the_manifest_or_a_build_for_another_site_is_refused(vendor, tmp_path, capsys) -> None:
    build = _build(tmp_path / "build")
    (build / "compare.html").write_text("tampered", encoding="utf-8")
    assert vendor.main([str(build)]) == 1 and "does not match" in capsys.readouterr().err
    assert vendor.main([str(_build(tmp_path / "other", target="website"))]) == 1
    assert not (tmp_path / "tagcompare/UPSTREAM.json").exists()


def test_the_changelog_line_names_the_tool_goes_under_changes_and_is_not_added_twice(vendor, tmp_path) -> None:
    vendor.main([str(_build(tmp_path / "one")), "--changelog", "--release-url", "https://example.org/r"])
    text = (tmp_path / "CHANGELOG.md").read_text()
    assert text.startswith("# Changelog\n\n## Unreleased\n\n### Changes\n\n- **DICOM Tag Compare is updated to version 0.2.0.**")
    assert "[release notes](https://example.org/r)" in text
    vendor.main([str(_build(tmp_path / "again")), "--changelog"])  # the same version again
    assert (tmp_path / "CHANGELOG.md").read_text() == text
    vendor.main([str(_build(tmp_path / "next", version="0.3.0")), "--changelog"])
    assert (tmp_path / "CHANGELOG.md").read_text().count("DICOM Tag Compare is updated") == 2
