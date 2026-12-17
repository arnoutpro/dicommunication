"""Every tag of the images of one series, for the "All tags" panel of the quick viewer.

Dicomtag Analytics only asks the PACS for the keys of its presets. The images themselves hold
everything the modality sent, so this reads the retrieved objects (all instances of a series,
already held in memory by ``app.viewer``) and lists:

* the **union** of the tags over all instances, with how many instances carry each tag and
  whether its value differs between instances (a sequence's items are merged by tag path);
* a **dump** of one instance in the pydicom text layout, which DICOM Tag Compare reads as is.

Nothing is written to disk and nothing from the objects is logged. Values of elements that
identify a person can be masked; the text of a private value can still name the patient.
"""

from __future__ import annotations

import zlib
from dataclasses import dataclass, field
from typing import Any

from pydicom.dataelem import DataElement
from pydicom.dataset import Dataset
from pydicom.multival import MultiValue

from app.raw_inspect import IDENTIFYING, PIXEL_DATA
from app.tools.find_keys import private_keyword

MAX_DEPTH = 8
MAX_ROWS = 4000
MAX_DISTINCT = 25  # distinct values remembered per tag; the count keeps going up
VALUE_CHARS = 160
MASK = "(hidden: identifies a person)"
HASH_LIMIT = 1_000_000


def identifying(elem: DataElement) -> bool:
    keyword = elem.keyword or ""
    return any(word in keyword for word in IDENTIFYING)


def _is_blob(value: Any) -> bool:
    return isinstance(value, (bytes, bytearray))


def value_text(elem: DataElement, limit: int = VALUE_CHARS) -> str:
    """A value for the table: plain text, multiple values joined by a backslash, big data as its size."""
    if int(elem.tag) == PIXEL_DATA:
        return "(pixel data)"
    if elem.VR == "SQ":
        return f"{len(elem.value or [])} item(s)"
    value = elem.value
    if _is_blob(value):
        return f"({len(value):,} bytes)"
    if isinstance(value, MultiValue):
        text = "\\".join(str(item) for item in value)
    else:
        try:
            text = str(value)
        except Exception:  # noqa: BLE001
            text = ""
    return text if len(text) <= limit else text[:limit] + "…"


def _signature(elem: DataElement) -> str:
    """What makes two values 'the same' across instances (a big blob by length and checksum)."""
    if elem.VR == "SQ":
        return f"SQ:{len(elem.value or [])}"
    value = elem.value
    if _is_blob(value):
        if len(value) > HASH_LIMIT:
            return f"blob:{len(value)}"
        return f"blob:{len(value)}:{zlib.crc32(bytes(value))}"
    return value_text(elem, limit=10_000)


def _walk(ds: Dataset, depth: int = 0, path: str = ""):
    """Every element with its tag path ("0008,1140 > 0008,1150"); sequence items are merged."""
    for elem in ds:
        tag = f"{elem.tag.group:04X},{elem.tag.element:04X}"
        here = f"{path} > {tag}" if path else tag
        yield here, elem, depth
        if elem.VR == "SQ" and depth < MAX_DEPTH:
            for item in elem.value or []:
                yield from _walk(item, depth + 1, here)


@dataclass
class TagRow:
    path: str
    tag: str
    name: str
    vr: str
    depth: int
    private: bool
    hidden: bool  # identifies a person
    keyword: str = ""  # the Dicomtag Analytics key for this tag (top level only); empty when it cannot be one
    instances: int = 0
    first: str = ""
    distinct: dict[str, str] = field(default_factory=dict)  # signature -> shown value (capped)
    distinct_count: int = 0

    @property
    def varies(self) -> bool:
        return self.distinct_count > 1


@dataclass
class TagReport:
    instances: int
    rows: list[TagRow]
    cut: bool

    @property
    def private_count(self) -> int:
        return sum(1 for row in self.rows if row.private)

    @property
    def varying_count(self) -> int:
        return sum(1 for row in self.rows if row.varies)

    @property
    def partial_count(self) -> int:
        return sum(1 for row in self.rows if row.instances < self.instances)


def analytics_keyword(ds: Dataset, elem: DataElement) -> str:
    """The key string Dicomtag Analytics uses for ``elem`` of ``ds``, or "" if it cannot ask for it.

    A standard tag is its DICOM keyword. A private tag is ``(gggg,eeee)@CREATOR:VR`` and needs the creator
    element of its block, which the dataset holds at (gggg, 00xx).
    """
    tag = elem.tag
    if not tag.is_private:
        return elem.keyword or ""
    if tag.is_private_creator or tag.element < 0x1000:
        return ""
    creator = ds.get((tag.group, tag.element >> 8))
    name = str(creator.value).strip() if creator is not None and creator.value else ""
    return private_keyword(f"{tag.group:04X}", f"{tag.element:04X}", name, elem.VR) if name else ""


def collect(datasets: list[Dataset]) -> TagReport:
    """The union of the tags of all ``datasets``, in tag order."""
    rows: dict[str, TagRow] = {}
    cut = False
    for ds in datasets:
        seen: set[str] = set()
        for path, elem, depth in _walk(ds):
            row = rows.get(path)
            if row is None:
                if len(rows) >= MAX_ROWS:
                    cut = True
                    continue
                row = rows[path] = TagRow(
                    path=path,
                    tag=f"({elem.tag.group:04X},{elem.tag.element:04X})",
                    name=elem.name if not elem.tag.is_private or elem.name else "Private tag",
                    vr=elem.VR,
                    depth=depth,
                    private=elem.tag.is_private,
                    hidden=identifying(elem),
                    keyword=analytics_keyword(ds, elem) if depth == 0 else "",
                )
            if path in seen:
                continue  # a second item of the same sequence: its tags are merged into the first
            seen.add(path)
            row.instances += 1
            shown = value_text(elem)
            if not row.first:
                row.first = shown
            key = _signature(elem)
            if key not in row.distinct:
                row.distinct_count += 1
                if len(row.distinct) < MAX_DISTINCT:
                    row.distinct[key] = shown
    return TagReport(instances=len(datasets), rows=sorted(rows.values(), key=_order), cut=cut)


def _order(row: TagRow) -> list[tuple[int, int, bool]]:
    """Sort by tag path so a sequence is followed by its own items."""
    parts = []
    for piece in row.path.split(" > "):
        group, element = piece.split(",")
        parts.append((int(group, 16), int(element, 16)))
    return parts


# -- the dump (pydicom layout) ---------------------------------------------------------


def _repr_value(elem: DataElement) -> str:
    value = elem.value
    if int(elem.tag) == PIXEL_DATA or _is_blob(value):
        size = len(value) if _is_blob(value) else 0
        return f"Array of {size} bytes"
    if isinstance(value, MultiValue):
        items = [repr(item) if isinstance(item, str) else str(item) for item in value]
        text = "[" + ", ".join(items) + "]"
    elif isinstance(value, str) or elem.VR in ("PN", "UI"):
        text = repr(str(value))
    else:
        text = str(value)
    return text if len(text) <= 1000 else text[:1000] + "…"


def dump(ds: Dataset, *, mask: bool = True, _indent: int = 0) -> str:
    """The object as pydicom prints it, ``(0008, 0060) Modality   CS: 'CT'``, without the pixels.

    Tag Compare reads this layout directly, so the text can be pasted into dataset A or B."""
    lines: list[str] = []
    pad = "   " * _indent
    for elem in ds:
        tag = f"({elem.tag.group:04X}, {elem.tag.element:04X})"
        name = elem.name if elem.name else "Private tag"
        if elem.VR == "SQ":
            items = list(elem.value or [])
            lines.append(f"{pad}{tag} {name:<35} SQ: {len(items)} item(s) ---- ")
            if _indent < MAX_DEPTH:
                for item in items:
                    body = dump(item, mask=mask, _indent=_indent + 1)
                    if body:
                        lines.append(body)
                    lines.append(f"{pad}---------")
            continue
        text = f"'{MASK}'" if mask and identifying(elem) else _repr_value(elem)
        lines.append(f"{pad}{tag} {name:<35} {elem.VR}: {text}")
    return "\n".join(lines)


def instance_label(index: int, ds: Dataset) -> str:
    number = str(getattr(ds, "InstanceNumber", "") or "").strip()
    return f"#{index + 1}" + (f" (instance number {number})" if number else "")
