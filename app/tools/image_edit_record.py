"""Helpers for Dicom Image Edit that deal with the other objects in a study: structured reports, presentation
states, key object selections and segmentations.

- ``is_editable_image`` tells an image from such an object, so a study-level run skips them instead of failing on them.
- ``referenced_sop_uids`` finds the images an object points at, so the run can warn that an edit leaves those
  references (and any coordinates in them) as they were.
- ``build_edit_record`` writes a small Basic Text SR that says what was done and which original image became which edited
  one, to be stored in the same study as an audit trail that outlives this program's own log.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterable

from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.sequence import Sequence
from pydicom.uid import BasicTextSRStorage, ExplicitVRLittleEndian

from app import __version__
from app.viewer import NON_IMAGE_MODALITIES
from app.uids import new_uid

RECORD_CODING_SCHEME = "99DICOMM"  # "99" marks a private coding scheme
RECORD_TITLE = ("IMAGE-EDIT", "Image edit record")
# Patient and study attributes the record copies from an edited image, so it lands in the same study.
_COPIED = (
    "SpecificCharacterSet", "PatientName", "PatientID", "PatientBirthDate", "PatientSex", "StudyInstanceUID",
    "StudyDate", "StudyTime", "StudyID", "AccessionNumber", "StudyDescription", "ReferringPhysicianName",
)


def is_editable_image(ds: Dataset) -> bool:
    """An instance that holds pixels this tool can edit: not a report, presentation state or segmentation."""
    return "PixelData" in ds and str(getattr(ds, "Modality", "")) not in NON_IMAGE_MODALITIES


def referenced_sop_uids(ds: Dataset) -> set[str]:
    """Every SOP Instance UID that ``ds`` refers to anywhere in its sequences (reports, presentation states, key objects)."""
    found: set[str] = set()

    def walk(dataset: Dataset) -> None:
        for element in dataset:
            if element.VR == "SQ":
                for item in element.value:
                    walk(item)
            elif element.keyword in ("ReferencedSOPInstanceUID", "RefSOPInstanceUID"):
                found.add(str(element.value))

    walk(ds)
    return found


def _text(code: str, meaning: str, value: str) -> Dataset:
    item = Dataset()
    item.RelationshipType = "CONTAINS"
    item.ValueType = "TEXT"
    item.ConceptNameCodeSequence = [_code(code, meaning)]
    item.TextValue = value
    return item


def _code(value: str, meaning: str) -> Dataset:
    code = Dataset()
    code.CodeValue = value
    code.CodingSchemeDesignator = RECORD_CODING_SCHEME
    code.CodeMeaning = meaning
    return code


def build_edit_record(
    description: str,
    pairs: Iterable[tuple[Dataset, str]],
    *,
    when: dt.datetime | None = None,
) -> Dataset:
    """A Basic Text SR for one study. ``pairs`` are (the edited image as stored, its original SOP Instance UID);
    they must all belong to the same study."""
    pairs = list(pairs)
    if not pairs:
        raise ValueError("No edited images to record.")
    first = pairs[0][0]
    when = when or dt.datetime.now()
    sop_uid = new_uid()

    ds = Dataset()
    for keyword in _COPIED:
        if keyword in first:
            setattr(ds, keyword, first[keyword].value)
    ds.SOPClassUID = BasicTextSRStorage
    ds.SOPInstanceUID = sop_uid
    ds.Modality = "SR"
    ds.SeriesInstanceUID = new_uid()
    ds.SeriesNumber = "999"
    ds.SeriesDescription = RECORD_TITLE[1]
    ds.InstanceNumber = "1"
    ds.Manufacturer = "Arnout.pro"
    ds.ManufacturerModelName = "Dicommunication"
    ds.SoftwareVersions = __version__
    ds.ContentDate = when.strftime("%Y%m%d")
    ds.ContentTime = when.strftime("%H%M%S")
    ds.InstanceCreationDate, ds.InstanceCreationTime = ds.ContentDate, ds.ContentTime
    ds.CompletionFlag = "COMPLETE"
    ds.VerificationFlag = "UNVERIFIED"
    ds.PerformedProcedureCodeSequence = Sequence()
    ds.ReferencedRequestSequence = Sequence()
    ds.ValueType = "CONTAINER"
    ds.ContinuityOfContent = "SEPARATE"
    ds.ConceptNameCodeSequence = [_code(*RECORD_TITLE)]

    mapping = "\n".join(f"{original} -> {image.SOPInstanceUID}" for image, original in pairs)
    ds.ContentSequence = [
        _text("EDIT-DESCRIPTION", "Edit", f"Edited with Dicommunication {__version__} on {when:%Y-%m-%d %H:%M}: {description}."),
        _text("EDIT-IMAGES", "Edited images", f"{len(pairs)} image(s). Original SOP Instance UID -> edited SOP Instance UID:\n{mapping}"),
    ]

    # The images the record is about, in the standard place for that (grouped per series).
    by_series: dict[str, list[Dataset]] = {}
    for image, _original in pairs:
        by_series.setdefault(str(image.SeriesInstanceUID), []).append(image)
    evidence = Dataset()
    evidence.StudyInstanceUID = str(first.StudyInstanceUID)
    evidence.ReferencedSeriesSequence = []
    for series_uid, images in by_series.items():
        series = Dataset()
        series.SeriesInstanceUID = series_uid
        series.ReferencedSOPSequence = []
        for image in images:
            ref = Dataset()
            ref.ReferencedSOPClassUID = str(image.SOPClassUID)
            ref.ReferencedSOPInstanceUID = str(image.SOPInstanceUID)
            series.ReferencedSOPSequence.append(ref)
        evidence.ReferencedSeriesSequence.append(series)
    ds.CurrentRequestedProcedureEvidenceSequence = [evidence]

    ds.file_meta = FileMetaDataset()
    ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    ds.file_meta.MediaStorageSOPClassUID = ds.SOPClassUID
    ds.file_meta.MediaStorageSOPInstanceUID = sop_uid
    return ds
