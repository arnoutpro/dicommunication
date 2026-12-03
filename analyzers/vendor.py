#!/usr/bin/env python3
"""Take a build of hl7-fhir-message-analyzers into Dicommunication.

    python3 analyzers/vendor.py /path/to/dist/dicommunication [--changelog] [--release-url URL]

The folder is either ``dist/dicommunication`` of a checkout of
https://github.com/arnoutpro/hl7-fhir-message-analyzers after ``npm run build``, or the files attached to one of its
releases, together with its ``manifest.json``. Every file is checked against the manifest's SHA-256, copied to the
place Dicommunication serves it from, and recorded in ``analyzers/UPSTREAM.json`` (version, commit and the checksum of
every file), which ``tests/test_analyzers.py`` checks the files against. With ``--changelog`` it also adds a line about the
new version under "Unreleased" in CHANGELOG.md.

The release workflow of hl7-fhir-message-analyzers runs this itself and opens a pull request here with the result.

The files are committed, so running, testing and packaging Dicommunication needs neither Node nor that repository.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# file in the build -> where Dicommunication has it
DESTINATIONS = {
    "hl7-analyzer.js": "app/static/js/analyzers/hl7-analyzer.js",
    "fhir-analyzer.js": "app/static/js/analyzers/fhir-analyzer.js",
    "analyzer.css": "app/static/css/analyzer.css",
    "analyzer-page.css": "app/static/css/analyzer-page.css",
    "hl7.html": "app/templates/partials/hl7_analyzer_body.html",
    "fhir.html": "app/templates/partials/fhir_analyzer_body.html",
}
TARGET = "dicommunication"
SOURCE = "arnoutpro/hl7-fhir-message-analyzers"


def digest(data: bytes) -> str:
    """SHA-256 of the text with LF line endings, so a Windows checkout (CRLF) gives the same value."""
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def add_changelog_note(text: str, version: str, release_url: str = "") -> str:
    """A line about the new analyzers under "Unreleased" > "Changes" (both are created when missing)."""
    link = f" ([release notes]({release_url}))" if release_url else ""
    note = (
        f"- **The HL7 and FHIR analyzers are updated to version {version}.** Taken from the `{version}` release of "
        f"`hl7-fhir-message-analyzers` (see `analyzers/UPSTREAM.json`){link}."
    )
    if f"updated to version {version}." in text:
        return text  # already there (a second run for the same version)
    unreleased = re.search(r"^## Unreleased[ \t]*\n", text, re.M)
    if not unreleased:
        heading = re.search(r"^# Changelog[ \t]*\n+", text, re.M)
        at = heading.end() if heading else 0
        return text[:at] + f"## Unreleased\n\n### Changes\n\n{note}\n\n" + text[at:]
    start = unreleased.end()
    following = re.search(r"^## ", text[start:], re.M)
    end = start + following.start() if following else len(text)
    section = text[start:end]
    changes = re.search(r"^### Changes[ \t]*\n+", section, re.M)
    if changes:
        at = start + changes.end()
        return text[:at] + note + "\n" + text[at:]
    block = f"### Changes\n\n{note}\n"
    if following:
        return text[:start] + section.rstrip("\n") + "\n\n" + block + "\n" + text[end:]
    return text[:start] + section.rstrip("\n") + "\n\n" + block


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Take a build of hl7-fhir-message-analyzers into Dicommunication.")
    parser.add_argument("build", type=Path, help="dist/dicommunication of a build, or the files of a release")
    parser.add_argument("--changelog", action="store_true", help="add a line about the new version to CHANGELOG.md")
    parser.add_argument("--release-url", default="", help="the release, linked from that line")
    args = parser.parse_args(argv)
    build = args.build
    manifest = json.loads((build / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("target") != TARGET:
        print(f"This build is for {manifest.get('target')!r}, not {TARGET!r}.", file=sys.stderr)
        return 1
    previous = None
    try:
        previous = json.loads((ROOT / "analyzers" / "UPSTREAM.json").read_text(encoding="utf-8")).get("version")
    except (OSError, ValueError):
        pass
    recorded: dict[str, str] = {}
    for name, destination in DESTINATIONS.items():
        data = (build / name).read_bytes()
        if digest(data) != manifest["files"].get(name):
            print(f"{name} does not match the checksum in manifest.json.", file=sys.stderr)
            return 1
        target = ROOT / destination
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data.replace(b"\r\n", b"\n"))
        recorded[destination] = digest(data)
    upstream = {
        "source": SOURCE,
        "version": manifest["version"],
        "commit": manifest["commit"],
        "files": dict(sorted(recorded.items())),
    }
    (ROOT / "analyzers" / "UPSTREAM.json").write_text(json.dumps(upstream, indent=2) + "\n", encoding="utf-8")
    if args.changelog and previous != manifest["version"]:  # a note is for a new version, not for taking the same one again
        changelog = ROOT / "CHANGELOG.md"
        changelog.write_text(add_changelog_note(changelog.read_text(encoding="utf-8"), manifest["version"], args.release_url), encoding="utf-8")
    print(f"Took {SOURCE} {manifest['version']} ({manifest['commit'][:7]}): {len(recorded)} files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
