#!/usr/bin/env python3
"""Take a build of hl7-fhir-message-analyzers into Dicommunication.

    python3 analyzers/vendor.py /path/to/dist/dicommunication

The folder is either ``dist/dicommunication`` of a checkout of
https://github.com/arnoutpro/hl7-fhir-message-analyzers after ``npm run build``, or the files attached to one of its
releases, together with its ``manifest.json``. Every file is checked against the manifest's SHA-256, copied to the
place Dicommunication serves it from, and recorded in ``analyzers/UPSTREAM.json`` (version, commit and the checksum of
every file), which ``tests/test_analyzers.py`` checks the files against.

The files are committed, so running, testing and packaging Dicommunication needs neither Node nor that repository.
"""

from __future__ import annotations

import hashlib
import json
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


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    build = Path(sys.argv[1])
    manifest = json.loads((build / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("target") != TARGET:
        print(f"This build is for {manifest.get('target')!r}, not {TARGET!r}.", file=sys.stderr)
        return 1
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
    print(f"Took {SOURCE} {manifest['version']} ({manifest['commit'][:7]}): {len(recorded)} files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
