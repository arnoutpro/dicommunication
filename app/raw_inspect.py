"""Look inside a DICOM object the quick viewer has no picture for (Raw Data Storage, a private object, ...).

Lists what the object holds and picks out the big values (private blobs, encapsulated
documents) and sniffs what each is: a PDF or PNG/JPEG the browser can show, XML or plain text
to read, or binary to just count. Values are never guessed at beyond that, and the values of
elements that identify a person are not printed in the list (the text of a blob can still name
the patient, and the viewer says so).
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from pydicom.dataelem import DataElement
from pydicom.dataset import Dataset

MAX_ELEMENTS = 400
MAX_DEPTH = 3
MIN_PAYLOAD = 64
TEXT_CAP = 20000
PREVIEW_CHARS = 80
BINARY_VRS = frozenset({"OB", "OW", "OF", "OD", "OL", "OV", "UN", "UT", "LT"})
IDENTIFYING = (
    "Patient", "Physician", "Operator", "Institution", "Accession", "Birth", "Address", "Telephone",
    "Occupation", "Insurance", "Religious", "Ethnic", "Responsible", "Requesting", "Performing", "Reading",
)
PIXEL_DATA = 0x7FE00010
SHOWABLE = {"pdf": "application/pdf", "png": "image/png", "jpeg": "image/jpeg"}


def sniff(data: bytes) -> str:
    """What a blob is: pdf, png, jpeg, zip, xml, text or binary."""
    head = data[:16].lstrip()
    if head.startswith(b"%PDF"):
        return "pdf"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data.startswith(b"PK\x03\x04"):
        return "zip"
    sample = data[:4000].rstrip(b"\x00 \r\n\t")
    if sample:
        try:
            text = sample.decode("utf-8")
        except UnicodeDecodeError:
            text = sample.decode("latin-1") if all(b >= 9 for b in sample[:200]) else ""
        printable = sum(1 for ch in text if ch.isprintable() or ch in "\r\n\t")
        if text and printable / len(text) > 0.95:
            return "xml" if text.lstrip().startswith("<") else "text"
    return "binary"


def _walk(ds: Dataset, depth: int = 0, path: str = "") -> Iterator[tuple[str, DataElement, int]]:
    for elem in ds:
        if int(elem.tag) == PIXEL_DATA:
            continue
        here = f"{path}{elem.tag}"
        yield here, elem, depth
        if elem.VR == "SQ" and depth < MAX_DEPTH:
            for index, item in enumerate(elem.value or []):
                yield from _walk(item, depth + 1, f"{here}[{index}].")


def _unwrap(data: bytes) -> bytes:
    """A PDF that was stored as base64 text ("JVBERi0" is "%PDF-") is returned as the PDF itself."""
    head = data[:8].lstrip()
    if head.startswith(b"JVBERi0"):
        import base64
        import binascii

        try:
            decoded = base64.b64decode(b"".join(data.split()), validate=False)
        except (binascii.Error, ValueError):
            return data
        if decoded.lstrip()[:4] == b"%PDF":
            return decoded
    return data


def _bytes_of(elem: DataElement) -> bytes | None:
    value = elem.value
    if isinstance(value, (bytes, bytearray)):
        return _unwrap(bytes(value))
    if isinstance(value, str) and elem.VR in BINARY_VRS:
        return _unwrap(value.encode("utf-8", errors="replace"))
    return None


def _identifying(elem: DataElement) -> bool:
    keyword = elem.keyword or ""
    return any(word in keyword for word in IDENTIFYING)


def _preview(elem: DataElement) -> str:
    if elem.VR == "SQ":
        return f"{len(elem.value or [])} item(s)"
    if _identifying(elem):
        return "(not shown: identifies a person)"
    if _bytes_of(elem) is not None:
        return ""
    try:
        text = str(elem.value)
    except Exception:  # noqa: BLE001
        return ""
    return text if len(text) <= PREVIEW_CHARS else text[:PREVIEW_CHARS] + "…"


def payloads(ds: Dataset) -> list[dict[str, Any]]:
    """The big values of the object, in a fixed order (the ``number`` is stable for a given object)."""
    found: list[dict[str, Any]] = []
    for path, elem, _depth in _walk(ds):
        if len(found) >= 20:
            break
        data = _bytes_of(elem) if elem.VR != "SQ" else None
        if data is None or len(data) < MIN_PAYLOAD:
            continue
        found.append(
            {"number": len(found), "path": path, "name": elem.name, "size": len(data), "kind": sniff(data), "private": elem.tag.is_private}
        )
    # A document first: a PDF, then a picture, then text, then the rest (numbers stay those of the fixed order).
    order = {"pdf": 0, "png": 1, "jpeg": 1, "xml": 2, "text": 2}
    return sorted(found, key=lambda blob: order.get(blob["kind"], 3))


def payload_bytes(ds: Dataset, number: int) -> bytes | None:
    index = 0
    for _path, elem, _depth in _walk(ds):
        data = _bytes_of(elem) if elem.VR != "SQ" else None
        if data is None or len(data) < MIN_PAYLOAD:
            continue
        if index == number:
            return data
        index += 1
        if index >= 20:
            break
    return None


def payload_text(data: bytes) -> tuple[str, bool]:
    """The text of a blob and whether it was cut at TEXT_CAP characters."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = data.decode("latin-1")
    text = text.rstrip("\x00 \r\n\t")
    return text[:TEXT_CAP], len(text) > TEXT_CAP


def inventory(ds: Dataset) -> tuple[list[dict[str, Any]], bool]:
    """Every attribute of the object (without Pixel Data) as tag, name, VR, size and a short value."""
    rows: list[dict[str, Any]] = []
    cut = False
    for _path, elem, depth in _walk(ds):
        if len(rows) >= MAX_ELEMENTS:
            cut = True
            break
        data = _bytes_of(elem) if elem.VR != "SQ" else None
        rows.append(
            {
                "tag": str(elem.tag),
                "name": elem.name,
                "vr": elem.VR,
                "depth": depth,
                "size": len(data) if data is not None else None,
                "kind": sniff(data) if data is not None and len(data) >= MIN_PAYLOAD else "",
                "value": _preview(elem),
                "private": elem.tag.is_private,
            }
        )
    return rows, cut
