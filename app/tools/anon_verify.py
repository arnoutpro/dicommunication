"""Check that an anonymized export does not still carry what it was meant to remove.

The Anonymizer changes tags by a list (or by mode), so anything outside that
list survives: a patient name in a sequence, in a private tag, in a free-text
field. This re-reads the files that were written and looks for the *values*
of the original patient and study, wherever they sit, not for particular tags.

What it looks for, taken from the datasets before they are anonymized:
  * text values (Patient Name and its family name, Patient ID, Other Patient
    IDs, Accession Number) as a case-insensitive substring of any text value;
  * short or date-like values (under 4 characters, and the birth date) only as
    a whole value, so "7" or "19800101" do not match inside other text;
  * every original Study, Series, SOP Instance and Frame of Reference UID, as a
    whole value.

Pixel data is not read: burned-in text is the Dicom Pixel Redact's job. The report
only says when the originals were flagged as having it.

The report names the tag and keyword that still holds a value, never the
value itself.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from pydicom import dcmread
from pydicom.dataset import Dataset

MIN_SUBSTRING = 4
_UID_KEYWORDS = ("StudyInstanceUID", "SeriesInstanceUID", "SOPInstanceUID", "FrameOfReferenceUID")
_TEXT_KEYWORDS = ("PatientName", "PatientID", "AccessionNumber")
_LIST_TEXT_KEYWORDS = ("OtherPatientIDs",)


def _values(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple)) or type(value).__name__ == "MultiValue":
        out: list[str] = []
        for item in value:
            out.extend(_values(item))
        return out
    text = str(value).strip()
    return [text] if text else []


@dataclass
class Fingerprint:
    """What the originals contained, collected before they are anonymized."""

    text: set[str] = field(default_factory=set)  # lower-case, substring match
    exact: set[str] = field(default_factory=set)  # lower-case, whole-value match
    uids: set[str] = field(default_factory=set)
    burned_in: bool = False

    def _add_text(self, value: str) -> None:
        value = value.strip().lower()
        if not value:
            return
        (self.text if len(value) >= MIN_SUBSTRING else self.exact).add(value)

    def add(self, ds: Dataset) -> None:
        for keyword in _TEXT_KEYWORDS + _LIST_TEXT_KEYWORDS:
            for value in _values(ds.get(keyword)):
                self._add_text(value)
                if keyword == "PatientName":
                    family = value.split("^")[0].strip()
                    if family != value:
                        self._add_text(family)
        for value in _values(ds.get("PatientBirthDate")):
            self.exact.add(value.lower())
        for keyword in _UID_KEYWORDS:
            self.uids.update(_values(ds.get(keyword)))
        if str(ds.get("BurnedInAnnotation", "")).upper() == "YES":
            self.burned_in = True


@dataclass
class VerifyReport:
    files: int = 0
    unreadable: int = 0
    leaks: dict[str, int] = field(default_factory=dict)  # "(gggg,eeee) Keyword" -> files holding it
    files_with_leaks: int = 0
    burned_in: bool = False

    @property
    def clean(self) -> bool:
        return not self.leaks and not self.unreadable


def _scan(ds: Dataset, fp: Fingerprint, found: set[str]) -> None:
    for elem in ds:
        if elem.tag == 0x7FE00010:  # Pixel Data
            continue
        if elem.VR == "SQ":
            for item in elem.value or []:
                _scan(item, fp, found)
            continue
        raw = elem.value
        if isinstance(raw, (bytes, bytearray)):
            strings = [bytes(raw).decode("latin-1", errors="replace").strip("\x00 ")]
        else:
            strings = _values(raw)
        label = f"({elem.tag.group:04X},{elem.tag.element:04X}) {elem.keyword or 'private'}"
        for text in strings:
            lowered = text.lower()
            if elem.VR == "UI":
                if text in fp.uids:
                    found.add(label)
                continue
            if lowered in fp.exact or text in fp.uids:
                found.add(label)
            elif any(needle in lowered for needle in fp.text):
                found.add(label)


def verify_files(paths: Iterable[Path], fp: Fingerprint) -> VerifyReport:
    """Re-read each written file (without its pixels) and look for the originals' values."""
    report = VerifyReport(burned_in=fp.burned_in)
    for path in paths:
        report.files += 1
        try:
            ds = dcmread(path, stop_before_pixels=True, force=True)
        except Exception:  # noqa: BLE001
            report.unreadable += 1
            continue
        if not len(ds):  # force=True reads garbage and empty files as an empty dataset
            report.unreadable += 1
            continue
        found: set[str] = set()
        try:
            _scan(ds, fp, found)
        except Exception:  # noqa: BLE001
            report.unreadable += 1
            continue
        if found:
            report.files_with_leaks += 1
        for label in found:
            report.leaks[label] = report.leaks.get(label, 0) + 1
    return report


def describe(report: VerifyReport, mode: str) -> tuple[bool, str]:
    """(ok, message) for the Verify step. Custom mode keeps what you did not change, so there it is a note, not a failure."""
    tail = (
        " The originals are flagged as having burned-in annotation: the pixels were not changed, use Dicom Pixel Redact for those."
        if report.burned_in else ""
    )
    if report.unreadable:
        return False, f"Could not re-read {report.unreadable} of {report.files} exported file(s) to check them." + tail
    if not report.leaks:
        return True, (
            f"Re-read {report.files} exported file(s): none still holds the original patient name, IDs, "
            "accession number or UIDs." + tail
        )
    shown = sorted(report.leaks.items(), key=lambda item: (-item[1], item[0]))
    what = "; ".join(f"{label} in {count} file(s)" for label, count in shown[:8])
    more = f" (and {len(shown) - 8} more)" if len(shown) > 8 else ""
    base = f"{report.files_with_leaks} of {report.files} exported file(s) still hold original values: {what}{more}."
    if mode == "custom":
        return True, base + " Custom mode leaves what you did not change as it was." + tail
    return False, base + tail
