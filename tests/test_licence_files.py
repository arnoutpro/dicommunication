"""The licence files that ship with the program.

The installers and the Docker image must carry the Dicommunication Licence and the notices of the components inside
them. These checks fail when a dependency is added to requirements.txt and THIRD-PARTY-NOTICES.txt is not regenerated
(python packaging/generate_notices.py), or when a file that the packaging copies goes missing.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _requirement_names(filename: str) -> set[str]:
    names = set()
    for raw in (ROOT / filename).read_text(encoding="utf-8").splitlines():
        line = raw.split(" #")[0].strip()
        if line and not line.startswith(("#", "-")):
            names.add(re.split(r"[\[<>=!~; ]", line, maxsplit=1)[0].lower().replace("_", "-"))
    return names


def test_the_licence_exists_and_names_itself() -> None:
    text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert text.startswith("Dicommunication Licence")
    assert "THIRD-PARTY-NOTICES.txt" in text


def test_every_requirement_has_a_notice() -> None:
    notices = (ROOT / "THIRD-PARTY-NOTICES.txt").read_text(encoding="utf-8").lower().replace("_", "-")
    missing = [name for name in sorted(_requirement_names("requirements.txt")) if name not in notices]
    assert not missing, f"not in THIRD-PARTY-NOTICES.txt: {missing}. Run: python packaging/generate_notices.py"


def test_the_gpl_components_are_not_part_of_the_program() -> None:
    notices = (ROOT / "THIRD-PARTY-NOTICES.txt").read_text(encoding="utf-8")
    assert "pylibjpeg-libjpeg" not in notices


def test_the_packaging_copies_the_files_that_exist() -> None:
    for name in ("LICENSE", "THIRD-PARTY-NOTICES.txt", "packaging/windows/License.rtf"):
        assert (ROOT / name).is_file(), name
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "COPY LICENSE THIRD-PARTY-NOTICES.txt" in dockerfile
    assert "LEGAL_FILES" in (ROOT / "packaging" / "macos" / "make_pkg.py").read_text(encoding="utf-8")
    assert "THIRD-PARTY-NOTICES.txt" in (ROOT / "packaging" / "windows" / "Dicommunication.wxs").read_text(encoding="utf-8")
