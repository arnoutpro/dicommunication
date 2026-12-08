#!/usr/bin/env python3
"""Write THIRD-PARTY-NOTICES.txt from the packages that are installed in this Python environment.

    python packaging/generate_notices.py            # writes THIRD-PARTY-NOTICES.txt in the repository root
    python packaging/generate_notices.py --check    # exits 1 if the file on disk is out of date

Why: the installers and the Docker image contain other people's software. Their licences (MIT, BSD, Apache,
LGPL and others) require the copyright notice and the licence text to travel with the program. This script finds every
package that requirements.txt pulls in (and, for the Windows installer, requirements-desktop.txt), reads the licence
text that each package ships in its own metadata, and writes it all to one file. The file is copied next to the program
by the installer specs and by the Dockerfile.

Run it in an environment that has everything installed, including the packages that only exist on one platform
(colorama, pythonnet, clr-loader for Windows; uvloop for macOS and Linux; pywebview for the Windows desktop extras).
Packages that are missing from this environment are listed in a warning and left out of the file: install them and run
the script again. Run it again whenever requirements.txt changes.

It needs the `packaging` library (installed with pip and PyInstaller).
"""

from __future__ import annotations

import argparse
import builtins
import hashlib
import re
import sys
from importlib import metadata as md
from pathlib import Path

from packaging.markers import default_environment
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "THIRD-PARTY-NOTICES.txt"

# The build targets. Markers in requirements are evaluated for each of them, so a package that only exists on one
# platform still gets a notice, whichever machine runs this script.
PYTHON = "3.12"
TARGETS = {
    "windows": {"sys_platform": "win32", "platform_system": "Windows", "os_name": "nt", "platform_machine": "AMD64"},
    "macos": {"sys_platform": "darwin", "platform_system": "Darwin", "os_name": "posix", "platform_machine": "arm64"},
    "linux": {"sys_platform": "linux", "platform_system": "Linux", "os_name": "posix", "platform_machine": "x86_64"},
}
# requirements.txt goes into every build. The desktop-window extras only into the Windows installer.
REQUIREMENT_FILES = [("requirements.txt", list(TARGETS)), ("requirements-desktop.txt", ["windows"])]

LICENSE_FILE = re.compile(r"(^|/)(LICEN[CS]E|LICENCE|COPYING|COPYRIGHT|NOTICE|AUTHORS)([-_.][^/]*)?$", re.IGNORECASE)
MAX_LICENSE_BYTES = 200_000
RULE = "=" * 78
THIN = "-" * 78


def environment(target: str, extra: str = "") -> dict[str, str]:
    env = dict(default_environment())
    env.update(TARGETS[target])
    env["python_version"] = PYTHON
    env["python_full_version"] = f"{PYTHON}.0"
    env["extra"] = extra
    return env


def read_requirements(path: Path) -> list[Requirement]:
    found = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split(" #")[0].strip()
        if line and not line.startswith(("#", "-")):
            found.append(Requirement(line))
    return found


def closure() -> tuple[dict[str, set[str]], set[str]]:
    """Every distribution the builds contain: {canonical name: the targets that contain it}, and the names not installed."""
    wanted: dict[str, set[str]] = {}
    missing: set[str] = set()

    def walk(requirement: Requirement, target: str, seen: set[tuple[str, str]], checked: bool = False) -> None:
        name = canonicalize_name(requirement.name)
        if not checked and requirement.marker and not requirement.marker.evaluate(environment(target)):
            return
        wanted.setdefault(name, set()).add(target)
        try:
            dist = md.distribution(requirement.name)
        except md.PackageNotFoundError:
            missing.add(name)
            return
        extras = sorted(requirement.extras) or [""]
        key = (name, ",".join(extras))
        if key in seen:
            return
        seen.add(key)
        for child in dist.requires or []:
            sub = Requirement(child)
            # A marker such as `extra == "standard"` only holds for the extras that were asked for.
            if sub.marker and not any(sub.marker.evaluate(environment(target, extra)) for extra in extras):
                continue
            walk(sub, target, seen, checked=True)

    for filename, targets in REQUIREMENT_FILES:
        path = ROOT / filename
        if not path.exists():
            continue
        for requirement in read_requirements(path):
            for target in targets:
                walk(requirement, target, set())
    return wanted, missing


def clean(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n").strip("\n") + "\n"


def licence_files(dist: md.Distribution) -> list[tuple[str, str]]:
    """The licence texts a package ships: [(file name, text)], without duplicates."""
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    for file in dist.files or []:
        if not LICENSE_FILE.search(str(file).replace("\\", "/")):
            continue
        path = dist.locate_file(file)
        try:
            if not path.is_file() or path.stat().st_size > MAX_LICENSE_BYTES:
                continue
            text = clean(path.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
        digest = hashlib.sha256(text.encode()).hexdigest()
        if digest not in seen:
            seen.add(digest)
            out.append((Path(str(file)).name, text))
    return out


def licence_name(meta: md.PackageMetadata) -> str:
    expression = (meta.get("License-Expression") or "").strip()
    if expression:
        return expression
    value = (meta.get("License") or "").strip().replace("\n", " ")
    if value and len(value) <= 80:
        return value
    classifiers = [c.split("::")[-1].strip() for c in (meta.get_all("Classifier") or []) if c.startswith("License")]
    return ", ".join(classifiers) or "see the licence text below"


def homepage(meta: md.PackageMetadata) -> str:
    for entry in meta.get_all("Project-URL") or []:
        label, _, url = entry.partition(",")
        if label.strip().lower() in {"homepage", "home", "source", "repository", "source code"}:
            return url.strip()
    return (meta.get("Home-page") or "").strip()


MIT_TEXT = """MIT License

Copyright (c) the authors of {name}

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
documentation files (the "Software"), to deal in the Software without restriction, including without limitation the
rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit
persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the
Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""


def fallback_licence(name: str, licence: str) -> str:
    """For a package that ships no licence file: the standard text of the licence it declares, when that is the MIT licence."""
    if licence.strip().upper() in {"MIT", "MIT LICENSE"}:
        return "(This package ships no licence file. It declares the MIT licence; the standard text follows.)\n\n" + MIT_TEXT.format(name=name)
    return f"(This package ships no licence file. It declares: {licence}.)\n"


def python_licence() -> str:
    try:
        printer = builtins.license  # type: ignore[attr-defined]
        printer._Printer__setup()  # noqa: SLF001
        return clean("\n".join(printer._Printer__lines))  # noqa: SLF001
    except Exception:  # noqa: BLE001
        return "See https://docs.python.org/3/license.html\n"


def read_text(path: Path, fallback: str) -> str:
    try:
        return clean(path.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return fallback


ZERO_CLAUSE_BSD = """Zero-Clause BSD

Permission to use, copy, modify, and/or distribute this software for any purpose with or without fee is hereby
granted.

THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH REGARD TO THIS SOFTWARE INCLUDING ALL
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY SPECIAL, DIRECT,
INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN
ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF
THIS SOFTWARE.
"""


def other_components() -> list[tuple[str, str, str, str, str]]:
    """Software that is not a Python package: (name, version, licence, where, text)."""
    winsw = read_text(ROOT / "packaging" / "windows" / "WinSW-LICENSE.txt", "MIT licence, see https://github.com/winsw/winsw")
    gpl2 = read_text(Path("/usr/share/common-licenses/GPL-2"), "The GNU General Public License, version 2: https://www.gnu.org/licenses/old-licenses/gpl-2.0.txt")
    return [
        (
            "Python",
            f"{PYTHON} (the runtime in every build)",
            "PSF-2.0",
            "https://www.python.org/",
            python_licence(),
        ),
        (
            "htmx",
            "2.0.4 (app/static/vendor/htmx-2.0.4.min.js)",
            "0BSD",
            "https://htmx.org/",
            ZERO_CLAUSE_BSD,
        ),
        (
            "WinSW",
            "the Windows service host (dicommunication-service.exe, Windows installer only)",
            "MIT",
            "https://github.com/winsw/winsw",
            winsw,
        ),
        (
            "PyInstaller",
            "the tool that freezes the Windows and macOS builds; its bootloader is part of them",
            "GPL-2.0-or-later with a special exception",
            "https://pyinstaller.org/",
            "PyInstaller is licensed under the GNU General Public License, version 2 or later, with an exception that\n"
            "allows programs frozen with it to be distributed under any licence, which is how it is used here.\n"
            "Read the exception at https://github.com/pyinstaller/pyinstaller/blob/develop/COPYING.txt\n",
        ),
        (
            "BusyBox",
            "1.37.0 (the ping program in the Docker image only)",
            "GPL-2.0-only",
            "https://busybox.net/",
            "The Docker image contains one unmodified BusyBox binary (/usr/local/bin/ping). It is a separate program that\n"
            "is not linked with Dicommunication. You may obtain its complete source code, under the licence below, at\n"
            "https://busybox.net/downloads/busybox-1.37.0.tar.bz2\n\n" + gpl2,
        ),
    ]


def build() -> tuple[str, set[str]]:
    wanted, missing = closure()
    chunks: list[str] = []
    chunks.append(
        f"""{RULE}
THIRD-PARTY NOTICES for Dicommunication
{RULE}

Dicommunication contains and uses software written by other people. Each component stays under its own licence,
which is printed below together with its copyright notice. None of the terms of the Dicommunication Licence (the file
LICENSE) limits your rights under these licences.

This file is generated by packaging/generate_notices.py from the packages that the builds contain. It has two parts:
the other software (Python, htmx, WinSW, PyInstaller, BusyBox), then the Python packages in alphabetical order.

The analyzer scripts (HL7 Analyzer, FHIR Analyzer and DICOM Tag Compare) are part of Dicommunication itself and are
covered by the Dicommunication Licence.

"""
    )
    chunks.append(f"{RULE}\nPART 1: OTHER SOFTWARE\n{RULE}\n\n")
    for name, version, licence, where, text in other_components():
        chunks.append(f"{THIN}\n{name}  {version}\nLicence: {licence}\nSource: {where}\n{THIN}\n\n{text}\n")
    chunks.append(f"{RULE}\nPART 2: PYTHON PACKAGES\n{RULE}\n\n")
    for name in sorted(wanted):
        if name in missing:
            continue
        dist = md.distribution(name)
        meta = dist.metadata
        shown = meta.get("Name") or name
        where = ", ".join(sorted(wanted[name])) if len(wanted[name]) < len(TARGETS) else "all builds"
        chunks.append(f"{THIN}\n{shown}  {dist.version}\nLicence: {licence_name(meta)}\n")
        url = homepage(meta)
        if url:
            chunks.append(f"Source: {url}\n")
        chunks.append(f"Used in: {where}\n{THIN}\n\n")
        texts = licence_files(dist)
        if not texts:
            texts = [("licence", fallback_licence(shown, licence_name(meta)))]
        for filename, text in texts:
            if len(texts) > 1:
                chunks.append(f"[{filename}]\n")
            chunks.append(text + "\n")
    return "".join(chunks), missing


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="exit 1 if THIRD-PARTY-NOTICES.txt is out of date")
    args = parser.parse_args()
    text, missing = build()
    if missing:
        print("Not installed here, so left out: " + ", ".join(sorted(missing)), file=sys.stderr)
        print("Install them (pip install <name>) and run this again.", file=sys.stderr)
    if args.check:
        current = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
        if current != text or missing:
            print("THIRD-PARTY-NOTICES.txt is out of date. Run: python packaging/generate_notices.py", file=sys.stderr)
            return 1
        return 0
    OUTPUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"Wrote {OUTPUT.relative_to(ROOT)} ({len(text.encode()) // 1024} KB)")
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
