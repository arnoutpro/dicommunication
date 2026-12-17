"""Study Root C-FIND keys at STUDY, SERIES, and IMAGE.

Catalog follows DICOM Q/R required/unique keys plus optional keys commonly
offered by PACS (including Philips Vue PACS 12.2.8). Hierarchical FIND is
assumed: no relational queries. Series keys need Study Instance UID; image
keys need Study Instance UID and Series Instance UID.
"""

from __future__ import annotations

import csv
import io
import json
import re
from dataclasses import asdict, dataclass
from functools import lru_cache
from typing import Any, Iterable, Mapping

from pydicom.datadict import DicomDictionary, dictionary_VR, tag_for_keyword
from pydicom.dataset import Dataset
from pydicom.multival import MultiValue
from pydicom.tag import Tag
from pydicom.valuerep import PersonName

LEVELS = ("STUDY", "SERIES", "IMAGE")
LEVEL_LABELS = {"STUDY": "Study", "SERIES": "Series", "IMAGE": "Image"}
LEVEL_PARENTS: dict[str, tuple[str, ...]] = {
    "STUDY": (),
    "SERIES": ("StudyInstanceUID",),
    "IMAGE": ("StudyInstanceUID", "SeriesInstanceUID"),
}
GROUPS: tuple[dict[str, Any], ...] = (
    {"id": "patient", "label": "Patient", "experimental": False, "hint": ""},
    {"id": "study", "label": "Study", "experimental": False, "hint": ""},
    {
        "id": "vue-study",
        "label": "Vue PACS · Study (ELSCINT1)",
        "experimental": True,
        "hint": (
            "Tamar / ELSCINT1 private study tags. Vue’s C-FIND DCS does not list them. "
            "Assign To Doctor is a confirmed matching key on Vue 12.2.8 (with Modalities in Study); "
            "other tags may still be omitted. Sequences (such as the Grid Token ones) are not sent. Off by default."
        ),
    },
    {"id": "series", "label": "Series", "experimental": False, "hint": ""},
    {
        "id": "vue-series",
        "label": "Vue PACS · Series (ELSCINT1)",
        "experimental": True,
        "hint": (
            "Tamar / ELSCINT1 private series tags. Same rule: Vue may ignore them on C-FIND. Off by default."
        ),
    },
    {"id": "image", "label": "Image", "experimental": False, "hint": ""},
    {
        "id": "gleamer",
        "label": "Gleamer AI results",
        "experimental": False,
        "hint": (
            "Private tags of the Gleamer AI result objects (DICOM Conformance Statement, \u201cResults GLEAMER private fields\u201d). "
            "They sit on the result images, so they are image-level keys. Gleamer writes Implicit VR, so the types are assumed."
        ),
    },
)
VUE_CREATOR = "ELSCINT1"
GLEAMER_RESULTS_CREATOR = "AI_RESULTS_02"
MAX_RECORDS = 2000
HTML_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
HTML_DATE_RANGE = re.compile(r"^(\d{4}-\d{2}-\d{2})\s*-\s*(\d{4}-\d{2}-\d{2})$")
HTML_TIME = re.compile(r"^(\d{2}):(\d{2})(?::(\d{2}(?:\.\d+)?))?$")


@dataclass(frozen=True)
class FindKey:
    keyword: str
    tag: str
    label: str
    vr: str
    group: str
    levels: tuple[str, ...]
    role: str = "optional"
    placeholder: str = ""
    hint: str = ""
    default_return: bool = True
    requires: tuple[str, ...] = ()
    modality_in: tuple[str, ...] = ()
    private_creator: str = ""
    match_required: bool = False
    raw_tag: bool = False  # a private tag addressed by its full number, because its creator text is not fixed


def _key(
    keyword: str,
    tag: str,
    label: str,
    vr: str,
    group: str,
    *levels: str,
    role: str = "optional",
    placeholder: str = "",
    hint: str = "",
    default_return: bool = True,
    requires: tuple[str, ...] = (),
    modality_in: tuple[str, ...] = (),
    private_creator: str = "",
    match_required: bool = False,
    raw_tag: bool = False,
) -> FindKey:
    return FindKey(
        keyword=keyword,
        tag=tag,
        label=label,
        vr=vr,
        group=group,
        levels=levels,
        role=role,
        placeholder=placeholder,
        hint=hint,
        default_return=default_return,
        requires=requires,
        modality_in=modality_in,
        private_creator=private_creator,
        match_required=match_required,
        raw_tag=raw_tag,
    )


def _vue(
    keyword: str,
    tag: str,
    label: str,
    vr: str,
    group: str,
    *levels: str,
    placeholder: str = "",
    hint: str = "Vue / ELSCINT1 private tag. Not in the DCS C-FIND table; the SCP may omit it.",
    requires: tuple[str, ...] = (),
) -> FindKey:
    return _key(
        keyword,
        tag,
        label,
        vr,
        group,
        *levels,
        placeholder=placeholder,
        hint=hint,
        default_return=False,
        requires=requires,
        private_creator=VUE_CREATOR,
    )


def _gleamer(
    keyword: str,
    tag: str,
    label: str,
    vr: str,
    *,
    creator: str = "",
    placeholder: str = "",
    hint: str = "",
) -> FindKey:
    """A Gleamer AI result tag. With a ``creator`` it is a normal private tag of that block; without one
    (the ``(3679,xxxx)`` tags) it is addressed by its full number, because the block's creator text is the
    product description and differs per Gleamer product."""
    return _key(
        keyword,
        tag,
        label,
        vr,
        "gleamer",
        "IMAGE",
        placeholder=placeholder,
        hint=hint or "Gleamer private tag. It is on the AI result object, not on the original images; the PACS may omit it.",
        default_return=False,
        requires=IMAGE_CHILD,
        private_creator=creator,
        raw_tag=not creator,
    )


SERIES_CHILD = ("StudyInstanceUID",)
IMAGE_CHILD = ("StudyInstanceUID", "SeriesInstanceUID")
SERIES_UID = ("StudyInstanceUID",)

KEYS: tuple[FindKey, ...] = (
    _key(
        "PatientName",
        "(0010,0010)",
        "Patient Name",
        "PN",
        "patient",
        "STUDY",
        role="required",
        placeholder="DOE*",
        hint="Person name. Literal, case-insensitive on Vue. Wildcards * and ?.",
    ),
    _key(
        "PatientID",
        "(0010,0020)",
        "Patient ID",
        "LO",
        "patient",
        "STUDY",
        role="unique",
        placeholder="1001 or *123*",
        hint="Exact, or with wildcards: * is any characters, ? is one character. *123* finds every ID that contains 123; % works like *.",
    ),
    _key(
        "PatientBirthDate",
        "(0010,0030)",
        "Patient Birth Date",
        "DA",
        "patient",
        "STUDY",
        placeholder="YYYYMMDD",
    ),
    _key(
        "PatientSex",
        "(0010,0040)",
        "Patient Sex",
        "CS",
        "patient",
        "STUDY",
        placeholder="M / F / O",
    ),
    _key(
        "IssuerOfPatientID",
        "(0010,0021)",
        "Issuer of Patient ID",
        "LO",
        "patient",
        "STUDY",
        default_return=False,
    ),
    _key(
        "NumberOfPatientRelatedStudies",
        "(0020,1200)",
        "Number of Patient Related Studies",
        "IS",
        "patient",
        "STUDY",
        role="optional",
        default_return=False,
        hint="Usually a return key. Leave empty.",
    ),
    _key(
        "NumberOfPatientRelatedSeries",
        "(0020,1202)",
        "Number of Patient Related Series",
        "IS",
        "patient",
        "STUDY",
        default_return=False,
    ),
    _key(
        "NumberOfPatientRelatedInstances",
        "(0020,1204)",
        "Number of Patient Related Images",
        "IS",
        "patient",
        "STUDY",
        default_return=False,
    ),
    _key(
        "StudyDate",
        "(0008,0020)",
        "Study Date",
        "DA",
        "study",
        "STUDY",
        role="required",
        placeholder="YYYYMMDD or YYYYMMDD-YYYYMMDD",
        hint="Required. Single day or a DICOM date range.",
        match_required=True,
    ),
    _key(
        "StudyTime",
        "(0008,0030)",
        "Study Time",
        "TM",
        "study",
        "STUDY",
        role="required",
        placeholder="HHMMSS",
        default_return=False,
    ),
    _key(
        "AccessionNumber",
        "(0008,0050)",
        "Accession Number",
        "SH",
        "study",
        "STUDY",
        role="required",
        placeholder="ACC1",
    ),
    _key(
        "ReferringPhysicianName",
        "(0008,0090)",
        "Referring Physician",
        "PN",
        "study",
        "STUDY",
        placeholder="SMITH*",
    ),
    _key(
        "StudyDescription",
        "(0008,1030)",
        "Study Description",
        "LO",
        "study",
        "STUDY",
        placeholder="CHEST",
    ),
    _key(
        "ModalitiesInStudy",
        "(0008,0061)",
        "Modalities in Study",
        "CS",
        "study",
        "STUDY",
        placeholder="CT",
        hint="Study-level modality list. Use Modality at Series.",
    ),
    _key(
        "StudyID",
        "(0020,0010)",
        "Study ID",
        "SH",
        "study",
        "STUDY",
        role="required",
        default_return=False,
    ),
    _key(
        "StudyInstanceUID",
        "(0020,000D)",
        "Study Instance UID",
        "UI",
        "study",
        "STUDY",
        "SERIES",
        "IMAGE",
        role="unique",
        placeholder="1.2.840…",
        hint="Unique study key. Required to query Series or Image.",
    ),
    _key(
        "NumberOfStudyRelatedSeries",
        "(0020,1206)",
        "Number of Study Related Series",
        "IS",
        "study",
        "STUDY",
        default_return=False,
    ),
    _key(
        "NumberOfStudyRelatedInstances",
        "(0020,1208)",
        "Number of Study Related Images",
        "IS",
        "study",
        "STUDY",
        default_return=False,
    ),
    _key(
        "Modality",
        "(0008,0060)",
        "Modality",
        "CS",
        "series",
        "SERIES",
        role="required",
        placeholder="CT",
        requires=SERIES_CHILD,
        hint="Series modality. SR is Structured Report (same Study UID, different Series UID).",
    ),
    _key(
        "SeriesDate",
        "(0008,0021)",
        "Series Date",
        "DA",
        "series",
        "SERIES",
        placeholder="YYYYMMDD",
        requires=SERIES_CHILD,
    ),
    _key(
        "SeriesTime",
        "(0008,0031)",
        "Series Time",
        "TM",
        "series",
        "SERIES",
        placeholder="HHMMSS",
        default_return=False,
        requires=SERIES_CHILD,
    ),
    _key(
        "SeriesDescription",
        "(0008,103E)",
        "Series Description",
        "LO",
        "series",
        "SERIES",
        placeholder="AXIAL",
        requires=SERIES_CHILD,
    ),
    _key(
        "BodyPartExamined",
        "(0018,0015)",
        "Body Part Examined",
        "CS",
        "series",
        "SERIES",
        placeholder="CHEST",
        requires=SERIES_CHILD,
        hint="Series matching key on Vue. Not searchable archive-wide without a Study UID.",
    ),
    _key(
        "RepetitionTime",
        "(0018,0080)",
        "Repetition Time",
        "DS",
        "series",
        "SERIES",
        default_return=False,
        requires=SERIES_CHILD,
        modality_in=("MR",),
        hint="MR series key. Available when Modality is MR or empty.",
    ),
    _key(
        "SeriesInstanceUID",
        "(0020,000E)",
        "Series Instance UID",
        "UI",
        "series",
        "SERIES",
        "IMAGE",
        role="unique",
        placeholder="1.2.840…",
        requires=SERIES_UID,
        hint="Unique series key. Required (with Study UID) to query Image.",
    ),
    _key(
        "SeriesNumber",
        "(0020,0011)",
        "Series Number",
        "IS",
        "series",
        "SERIES",
        role="required",
        placeholder="1",
        requires=SERIES_CHILD,
    ),
    _key(
        "NumberOfSeriesRelatedInstances",
        "(0020,1209)",
        "Number of Series Related Images",
        "IS",
        "series",
        "SERIES",
        default_return=False,
        requires=SERIES_CHILD,
    ),
    _key(
        "SOPClassUID",
        "(0008,0016)",
        "SOP Class UID",
        "UI",
        "image",
        "IMAGE",
        placeholder="1.2.840.10008.5.1.4.1.1…",
        requires=IMAGE_CHILD,
    ),
    _key(
        "SOPInstanceUID",
        "(0008,0018)",
        "SOP Instance UID",
        "UI",
        "image",
        "IMAGE",
        role="unique",
        placeholder="1.2.840…",
        requires=IMAGE_CHILD,
    ),
    _key(
        "InstanceCreationDate",
        "(0008,0012)",
        "Instance Creation Date",
        "DA",
        "image",
        "IMAGE",
        default_return=False,
        requires=IMAGE_CHILD,
    ),
    _key(
        "InstanceCreationTime",
        "(0008,0013)",
        "Instance Creation Time",
        "TM",
        "image",
        "IMAGE",
        default_return=False,
        requires=IMAGE_CHILD,
    ),
    _key(
        "AcquisitionDate",
        "(0008,0022)",
        "Acquisition Date",
        "DA",
        "image",
        "IMAGE",
        default_return=False,
        requires=IMAGE_CHILD,
    ),
    _key(
        "ContentDate",
        "(0008,0023)",
        "Image Date",
        "DA",
        "image",
        "IMAGE",
        placeholder="YYYYMMDD",
        requires=IMAGE_CHILD,
    ),
    _key(
        "AcquisitionTime",
        "(0008,0032)",
        "Acquisition Time",
        "TM",
        "image",
        "IMAGE",
        default_return=False,
        requires=IMAGE_CHILD,
    ),
    _key(
        "ContentTime",
        "(0008,0033)",
        "Image Time",
        "TM",
        "image",
        "IMAGE",
        placeholder="HHMMSS",
        default_return=False,
        requires=IMAGE_CHILD,
    ),
    _key(
        "ImageType",
        "(0008,0008)",
        "Image Type",
        "CS",
        "image",
        "IMAGE",
        placeholder="ORIGINAL\\PRIMARY",
        requires=IMAGE_CHILD,
    ),
    _key(
        "InstanceNumber",
        "(0020,0013)",
        "Instance Number",
        "IS",
        "image",
        "IMAGE",
        role="required",
        placeholder="1",
        requires=IMAGE_CHILD,
    ),
    _key(
        "FrameOfReferenceUID",
        "(0020,0052)",
        "Frame of Reference UID",
        "UI",
        "image",
        "IMAGE",
        default_return=False,
        requires=IMAGE_CHILD,
    ),
    _key(
        "SliceLocation",
        "(0020,1041)",
        "Slice Location",
        "DS",
        "image",
        "IMAGE",
        default_return=False,
        requires=IMAGE_CHILD,
    ),
    _key(
        "SamplesPerPixel",
        "(0028,0002)",
        "Samples per Pixel",
        "US",
        "image",
        "IMAGE",
        default_return=False,
        requires=IMAGE_CHILD,
    ),
    _key(
        "NumberOfFrames",
        "(0028,0008)",
        "Number of Frames",
        "IS",
        "image",
        "IMAGE",
        default_return=False,
        requires=IMAGE_CHILD,
    ),
    _key(
        "Rows",
        "(0028,0010)",
        "Rows",
        "US",
        "image",
        "IMAGE",
        requires=IMAGE_CHILD,
    ),
    _key(
        "Columns",
        "(0028,0011)",
        "Columns",
        "US",
        "image",
        "IMAGE",
        requires=IMAGE_CHILD,
    ),
    _key(
        "BitsAllocated",
        "(0028,0100)",
        "Bits Allocated",
        "US",
        "image",
        "IMAGE",
        default_return=False,
        requires=IMAGE_CHILD,
    ),
    _key(
        "ContrastBolusAgent",
        "(0018,0010)",
        "Contrast Bolus Agent",
        "LO",
        "image",
        "IMAGE",
        default_return=False,
        requires=IMAGE_CHILD,
    ),
    _key(
        "ScanningSequence",
        "(0018,0020)",
        "Scanning Sequence",
        "CS",
        "image",
        "IMAGE",
        default_return=False,
        requires=IMAGE_CHILD,
        modality_in=("MR",),
    ),
    _key(
        "SequenceVariant",
        "(0018,0021)",
        "Sequence Variant",
        "CS",
        "image",
        "IMAGE",
        default_return=False,
        requires=IMAGE_CHILD,
        modality_in=("MR",),
    ),
    _key(
        "ScanOptions",
        "(0018,0022)",
        "Scan Options",
        "CS",
        "image",
        "IMAGE",
        default_return=False,
        requires=IMAGE_CHILD,
    ),
    _key(
        "MRAcquisitionType",
        "(0018,0023)",
        "MR Acquisition Type",
        "CS",
        "image",
        "IMAGE",
        default_return=False,
        requires=IMAGE_CHILD,
        modality_in=("MR",),
    ),
    _key(
        "SequenceName",
        "(0018,0024)",
        "Sequence Name",
        "SH",
        "image",
        "IMAGE",
        default_return=False,
        requires=IMAGE_CHILD,
        modality_in=("MR",),
    ),
    _key(
        "EchoTime",
        "(0018,0081)",
        "Echo Time",
        "DS",
        "image",
        "IMAGE",
        default_return=False,
        requires=IMAGE_CHILD,
        modality_in=("MR",),
    ),
    _key(
        "InversionTime",
        "(0018,0082)",
        "Inversion Time",
        "DS",
        "image",
        "IMAGE",
        default_return=False,
        requires=IMAGE_CHILD,
        modality_in=("MR",),
    ),
    _key(
        "EchoNumbers",
        "(0018,0086)",
        "Echo Number",
        "IS",
        "image",
        "IMAGE",
        default_return=False,
        requires=IMAGE_CHILD,
        modality_in=("MR",),
    ),
    _key(
        "EchoTrainLength",
        "(0018,0091)",
        "Echo Train Length",
        "IS",
        "image",
        "IMAGE",
        default_return=False,
        requires=IMAGE_CHILD,
        modality_in=("MR",),
    ),
    _key(
        "TriggerTime",
        "(0018,1060)",
        "Trigger Time",
        "DS",
        "image",
        "IMAGE",
        default_return=False,
        requires=IMAGE_CHILD,
    ),
    _vue(
        "TamarStudyStatus",
        "(07a1,102a)",
        "Tamar Study Status",
        "CS",
        "vue-study",
        "STUDY",
        placeholder="UNREAD",
    ),
    _vue(
        "TamarStudyBodyPart",
        "(07a1,1040)",
        "Tamar Study Body Part",
        "CS",
        "vue-study",
        "STUDY",
        placeholder="PELVIS",
    ),
    _vue(
        "TamarAssignToDoctor",
        "(07a1,1042)",
        "Tamar Assign To Doctor",
        "SH",
        "vue-study",
        "STUDY",
        placeholder="user@site",
        hint=(
            "Confirmed matching key on Vue PACS 12.2.8 (used with Modalities in Study). "
            "Vue assign-to-doctor id, often user@site. Not in the DCS C-FIND table."
        ),
    ),
    _vue(
        "TamarStudyPriority",
        "(07a1,1043)",
        "Tamar Study Priority",
        "IS",
        "vue-study",
        "STUDY",
        placeholder="2",
    ),
    _vue(
        "TamarSiteId",
        "(07a1,1050)",
        "Tamar Site Id",
        "US",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarStudyPublished",
        "(07a1,1058)",
        "Tamar Study Published",
        "CS",
        "vue-study",
        "STUDY",
        placeholder="A",
    ),
    _vue(
        "TamarStudyCreationDate",
        "(07a1,105d)",
        "Tamar Study Creation Date",
        "DT",
        "vue-study",
        "STUDY",
        placeholder="YYYYMMDDHHMMSS",
    ),
    _vue(
        "TamarStudyHasBookmark",
        "(07a1,105f)",
        "Tamar Study Has Bookmark",
        "CS",
        "vue-study",
        "STUDY",
        placeholder="Y",
    ),
    _vue(
        "TamarStudyReferredBy",
        "(07a1,10a7)",
        "Tamar Study Referred By",
        "LO",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarStudyHasStickyNote",
        "(07a3,1003)",
        "Tamar Study Has Sticky Note",
        "CS",
        "vue-study",
        "STUDY",
        placeholder="N",
    ),
    _vue(
        "TamarProcedureCode",
        "(07a3,1014)",
        "Tamar Procedure Code",
        "ST",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarPatientClass",
        "(07a3,1013)",
        "Tamar Patient Class",
        "SH",
        "vue-study",
        "STUDY",
        placeholder="I",
    ),
    _vue(
        "TamarPatientLocation",
        "(07a3,1015)",
        "Tamar Patient Location",
        "ST",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarOrderStatus",
        "(07a3,1017)",
        "Tamar Order Status",
        "SH",
        "vue-study",
        "STUDY",
        placeholder="CM",
    ),
    _vue(
        "TamarStudyReason",
        "(07a3,1018)",
        "Tamar Study Reason",
        "ST",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarReadingPhysicianId",
        "(07a3,101b)",
        "Tamar Reading Physician Id",
        "ST",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarMiscString4",
        "(07a3,1022)",
        "Tamar Misc String 4",
        "ST",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarMiscString5",
        "(07a3,1023)",
        "Tamar Misc String 5",
        "ST",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarStudyHasMammoCad",
        "(07a3,1055)",
        "Tamar Study Has Mammo CAD",
        "SH",
        "vue-study",
        "STUDY",
        placeholder="N",
    ),
    _vue(
        "TamarPracticeSettingsCode",
        "(07a3,105c)",
        "Tamar Practice Settings Code",
        "ST",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarReportIsPendingSign",
        "(07a3,108c)",
        "Tamar Report Is Pending Sign",
        "CS",
        "vue-study",
        "STUDY",
        placeholder="N",
    ),
    _vue(
        "TamarStudyHasNondicomData",
        "(07a3,108f)",
        "Tamar Study Has Non-DICOM Data",
        "CS",
        "vue-study",
        "STUDY",
        placeholder="N",
    ),
    _vue(
        "TamarStudyHasKeyImage",
        "(07a3,109c)",
        "Tamar Study Has Key Image",
        "CS",
        "vue-study",
        "STUDY",
        placeholder="Y",
    ),
    _vue(
        "TamarStudyHasKeySeries",
        "(07a3,10bb)",
        "Tamar Study Has Key Series",
        "CS",
        "vue-study",
        "STUDY",
        placeholder="N",
    ),
    _vue(
        "TamarReferringPhysiciansStudyRead",
        "(07a5,1056)",
        "Tamar Referring Physicians Study Read",
        "CS",
        "vue-study",
        "STUDY",
        placeholder="N",
    ),
    _vue(
        "TamarStudyInsertTime",
        "(07a5,1072)",
        "Tamar Study Insert Time",
        "DT",
        "vue-study",
        "STUDY",
        placeholder="YYYYMMDDHHMMSS",
    ),
    _vue(
        "TamarStudyHasDicomData",
        "(07a5,10c8)",
        "Tamar Study Has DICOM Data",
        "CS",
        "vue-study",
        "STUDY",
        placeholder="Y",
    ),
    _vue(
        "TamarStudySla",
        "(07a5,10dc)",
        "Tamar Study SLA",
        "UL",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarStudyRvu",
        "(07a5,10dd)",
        "Tamar Study RVU",
        "FL",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarStudySubspecialtyId",
        "(07a5,10de)",
        "Tamar Study Subspecialty Id",
        "LO",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarAssignmentRuleId",
        "(07a5,10e7)",
        "Tamar Assignment Rule Id",
        "LO",
        "vue-study",
        "STUDY",
        placeholder="manual_assignment",
    ),
    _vue(
        "TamarAssignmentRulePriority",
        "(07a5,10e8)",
        "Tamar Assignment Rule Priority",
        "IS",
        "vue-study",
        "STUDY",
        placeholder="0",
    ),
    _vue(
        "TamarNumberOfImagesInSeries",
        "(07a1,1002)",
        "Tamar Number of Images in Series",
        "UL",
        "vue-series",
        "SERIES",
        requires=SERIES_CHILD,
    ),
    _vue(
        "TamarKeySeriesIndication",
        "(07a3,10b9)",
        "Tamar Key Series Indication",
        "CS",
        "vue-series",
        "SERIES",
        placeholder="N",
        requires=SERIES_CHILD,
    ),
    _vue(
        "TamarBandwidth",
        "(07a5,1057)",
        "Tamar Bandwidth",
        "IS",
        "vue-series",
        "SERIES",
        requires=SERIES_CHILD,
    ),
    _vue(
        "TamarImageOrientation",
        "(07a1,1047)",
        "Tamar Image Orientation",
        "CS",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarReportPendingFromStatus",
        "(07a1,1065)",
        "Tamar Report Pending From Status",
        "CS",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarReportPendingToStatus",
        "(07a1,1066)",
        "Tamar Report Pending To Status",
        "CS",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarReportToBeSigned",
        "(07a1,106a)",
        "Tamar Report To Be Signed",
        "UI",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarTranslateFlags",
        "(07a1,1085)",
        "Tamar Translate Flags",
        "UL",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarBulkId",
        "(07a1,10d0)",
        "Tamar Bulk Id",
        "LO",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarExeSoftwareVersion",
        "(07a3,1001)",
        "Tamar Exe Software Version",
        "LO",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarHasContrast",
        "(07a3,1065)",
        "Tamar Has Contrast",
        "CS",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarReportPendingSignPeriod",
        "(07a3,108d)",
        "Tamar Report Pending Sign Period",
        "IS",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarStudyReportCreationSystem",
        "(07a3,10f2)",
        "Tamar Study Report Creation System",
        "CS",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarReportFinalSignTimestamp",
        "(07a3,10fb)",
        "Tamar Report Final Sign Timestamp",
        "DT",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarAssignmentRulePersistency",
        "(07a5,1010)",
        "Tamar Assignment Rule Persistency",
        "UL",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarStudyCreationType",
        "(07a5,101c)",
        "Tamar Study Creation Type",
        "LO",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarReportStudyLastComposedBy",
        "(07a5,1040)",
        "Tamar Report Study Last Composed By",
        "LO",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarReportStudyLastComposedByTimestamp",
        "(07a5,1041)",
        "Tamar Report Study Last Composed By Timestamp",
        "DT",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarPerfusionTimestampSource",
        "(07a5,1042)",
        "Tamar Perfusion Timestamp Source",
        "CS",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarReportsUpdateDate",
        "(07a5,1054)",
        "Tamar Reports Update Date",
        "DT",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarImageType",
        "(07a5,1063)",
        "Tamar Image Type",
        "CS",
        "vue-study",
        "STUDY",
    ),
    _vue(
        "TamarSeriesArrivalOrder",
        "(07a5,1059)",
        "Tamar Series Arrival Order",
        "IS",
        "vue-series",
        "SERIES",
        requires=SERIES_CHILD,
    ),
    _vue(
        "TamarOriginalStoringAe",
        "(07a5,1069)",
        "Tamar Original Storing AE",
        "AE",
        "vue-series",
        "SERIES",
        requires=SERIES_CHILD,
    ),
    _gleamer(
        "GleamerGlobalResultCode",
        "(1337,1001)",
        "Gleamer Global Result Code",
        "LO",
        creator=GLEAMER_RESULTS_CREATOR,
        placeholder="FINDINGS",
        hint="Gleamer global result: FINDINGS, DOUBT, NOT APPLICABLE or NO FINDING (private creator AI_RESULTS_02).",
    ),
    _gleamer(
        "GleamerObservations",
        "(1337,1002)",
        "Gleamer Observations",
        "LO",
        creator=GLEAMER_RESULTS_CREATOR,
        hint="The pathologies Gleamer searched for (private creator AI_RESULTS_02). The format of the list is not in the conformance statement.",
    ),
    _gleamer(
        "GleamerProductsDescription",
        "(3679,0020)",
        "Gleamer Products Description",
        "LO",
        hint="Gleamer products description. This is the private creator of the (3679,20xx) block, so its text differs per product.",
    ),
    _gleamer(
        "GleamerProxyVersion",
        "(3679,2011)",
        "Gleamer Proxy Version",
        "LO",
        hint="Software version of the Gleamer proxy.",
    ),
    _gleamer(
        "GleamerStudyResultCode",
        "(3679,2020)",
        "Gleamer Study Result Code",
        "LO",
        placeholder="POSITIVE",
        hint="Gleamer study result: NOT_AVAILABLE, NEGATIVE, DOUBT or POSITIVE.",
    ),
    _gleamer(
        "GleamerStudyConfidence",
        "(3679,2021)",
        "Gleamer Study Confidence",
        "IS",
        placeholder="0 to 100",
        hint="Gleamer study confidence, 0 to 100. The value type is assumed; the conformance statement does not give it.",
    ),
    _gleamer(
        "GleamerAddress",
        "(3679,2030)",
        "Gleamer Address",
        "LO",
        hint="Address of Gleamer's headquarters.",
    ),
    _gleamer(
        "GleamerInstructionsForUse",
        "(3679,2031)",
        "Gleamer Instructions For Use",
        "LO",
        hint="Normally \u201cRefer to instruction for use\u201d.",
    ),
)

_KEYS_BY_KEYWORD = {key.keyword: key for key in KEYS}


def normalize_level(value: str | None) -> str:
    level = (value or "STUDY").strip().upper()
    if level not in LEVELS:
        raise ValueError("Query level must be STUDY, SERIES, or IMAGE.")
    return level


def keys_for_level(level: str) -> list[FindKey]:
    level = normalize_level(level)
    return [key for key in KEYS if level in key.levels]


def key_by_keyword(keyword: str) -> FindKey | None:
    return _KEYS_BY_KEYWORD.get(keyword)


# --- Any DICOM tag, added by the user -------------------------------------
#
# The catalog above is a curated list. On top of it a query can carry "extra"
# tags: any standard attribute from pydicom's data dictionary (keyword such as
# PatientAge) or a private vendor tag typed as ``(gggg,eeee)@CREATOR:VR``.
# They are keyed by that string everywhere a catalog keyword is, so the form,
# saved queries, Router rules, results and exports all treat them alike.

EXTRA_MAX = 100
# Not sensibly queryable as a plain C-FIND key: sequences, binary data, tag
# references. "UN"/"UV"/"SV" are left out for the same reason.
EXTRA_EXCLUDED_VRS = frozenset({"SQ", "OB", "OD", "OF", "OL", "OV", "OW", "UN", "AT", "UV", "SV", "NONE"})
EXTRA_PRIVATE_VRS = (
    "AE", "AS", "CS", "DA", "DS", "DT", "FD", "FL", "IS", "LO", "LT", "PN", "SH", "SL", "SS", "ST", "TM",
    "UC", "UI", "UL", "UR", "US", "UT",
)
_EXCLUDED_KEYWORDS = frozenset({"QueryRetrieveLevel", "SpecificCharacterSet"})
_EXCLUDED_GROUPS = frozenset({0x0000, 0x0002, 0x7FE0, 0xFFFE})
_PRIVATE_KEYWORD = re.compile(r"^\(([0-9A-Fa-f]{4}),([0-9A-Fa-f]{4})\)@(.+):([A-Z]{2})$")
# A tag number: "(0010,1010)", "0010,10" or "00101010". Plain hex-looking words
# such as "bad" or "face" are searched as names, not read as a group.
_TAG_QUERY = re.compile(r"^\(?\s*([0-9A-Fa-f]{4})\s*,\s*([0-9A-Fa-f]{0,4})\s*\)?$|^([0-9A-Fa-f]{4})([0-9A-Fa-f]{4})$")
_VR_PLACEHOLDERS = {
    "DA": "YYYYMMDD or YYYYMMDD-YYYYMMDD",
    "TM": "HHMMSS",
    "DT": "YYYYMMDDHHMMSS",
    "PN": "SMITH*",
    "UI": "1.2.840.…",
    "AS": "030Y",
    "CS": "VALUE",
    "US": "number",
    "UL": "number",
    "SS": "number",
    "SL": "number",
    "IS": "number",
    "DS": "number",
    "FL": "number",
    "FD": "number",
}


@dataclass(frozen=True)
class DictionaryTag:
    keyword: str
    tag: str
    name: str
    vr: str
    vm: str
    retired: bool


def _concrete_vr(vr: str) -> str | None:
    """pydicom lists some tags as "US or SS"; a query needs one VR."""
    if vr in EXTRA_EXCLUDED_VRS:
        return None
    first = vr.split(" or ")[0].strip()
    if first in EXTRA_EXCLUDED_VRS or any(part.strip() in {"OB", "OW"} for part in vr.split(" or ")):
        return None
    return first or None


@lru_cache(maxsize=1)
def _dictionary_tags() -> tuple[DictionaryTag, ...]:
    entries: list[DictionaryTag] = []
    for tag, (vr, vm, name, retired, keyword) in DicomDictionary.items():
        group, element = tag >> 16, tag & 0xFFFF
        if not keyword or keyword in _EXCLUDED_KEYWORDS:
            continue
        if group in _EXCLUDED_GROUPS or element == 0x0000:
            continue
        concrete = _concrete_vr(vr)
        if concrete is None:
            continue
        entries.append(
            DictionaryTag(
                keyword=keyword,
                tag=f"({group:04X},{element:04X})",
                name=name,
                vr=concrete,
                vm=str(vm),
                retired=bool(retired),
            )
        )
    entries.sort(key=lambda item: item.name.casefold())
    return tuple(entries)


@lru_cache(maxsize=1)
def _dictionary_by_keyword() -> dict[str, DictionaryTag]:
    return {item.keyword: item for item in _dictionary_tags()}


def private_keyword(group: str, element: str, creator: str, vr: str) -> str:
    """The key string for a private tag, e.g. ``(07A1,102A)@ELSCINT1:CS``."""
    return f"({group.upper()},{element.upper()})@{creator.strip()}:{vr.upper()}"


@lru_cache(maxsize=4096)
def lookup_key(keyword: str) -> FindKey | None:
    """A catalog key, or one made up for an added tag; None if unknown."""
    key = _KEYS_BY_KEYWORD.get(keyword)
    if key is not None:
        return key
    return _extra_key(keyword)


def _extra_key(keyword: str) -> FindKey | None:
    match = _PRIVATE_KEYWORD.match(keyword)
    if match:
        group, element, creator, vr = match.groups()
        if int(group, 16) % 2 == 0 or vr not in EXTRA_PRIVATE_VRS or not creator.strip():
            return None
        return FindKey(
            keyword=keyword,
            tag=f"({group.upper()},{element.upper()})",
            label=f"({group.upper()},{element.upper()}) {creator}",
            vr=vr,
            group="extra",
            levels=LEVELS,
            placeholder=_VR_PLACEHOLDERS.get(vr, ""),
            hint=f"Private tag, creator {creator}, type {vr}. The PACS may ignore it.",
            default_return=False,
            private_creator=creator,
        )
    entry = _dictionary_by_keyword().get(keyword)
    if entry is None:
        return None
    return FindKey(
        keyword=keyword,
        tag=entry.tag,
        label=entry.name,
        vr=entry.vr,
        group="extra",
        levels=LEVELS,
        placeholder=_VR_PLACEHOLDERS.get(entry.vr, ""),
        hint=f"{entry.name}, type {entry.vr}{', retired' if entry.retired else ''}. The PACS may ignore it.",
        default_return=False,
    )


def is_extra_keyword(keyword: str) -> bool:
    """True for a valid added tag (not one of the curated catalog keys)."""
    return keyword not in _KEYS_BY_KEYWORD and lookup_key(keyword) is not None


def search_dictionary(query: str, limit: int = 50) -> dict[str, Any]:
    """Search the standard data dictionary by name, keyword or tag number.

    Every word must appear in the name or keyword; a tag number such as
    ``0010,1010`` or ``0010`` matches by prefix. Catalog keys are returned too,
    flagged ``in_form``, so the user sees they are already on the form.
    """
    text = (query or "").strip()
    if len(text) < 2:
        return {"results": [], "total": 0}
    tag_match = _TAG_QUERY.match(text)
    words = text.casefold().replace("'", "").split()
    hits: list[tuple[int, DictionaryTag]] = []
    for entry in _dictionary_tags():
        if tag_match:
            group = (tag_match.group(1) or tag_match.group(3)).upper()
            element = (tag_match.group(2) if tag_match.group(1) else tag_match.group(4)).upper()
            if not entry.tag.startswith(f"({group},{element}"):
                continue
            rank = 0
        else:
            name = entry.name.casefold().replace("'", "")
            if not all(word in f"{name} {entry.keyword.casefold()}" for word in words):
                continue
            joined = " ".join(words)
            rank = 0 if joined in {name, entry.keyword.casefold()} else 1 if name.startswith(words[0]) else 2
        hits.append((rank, entry))
    hits.sort(key=lambda pair: (pair[0], pair[1].name.casefold()))
    results = [
        {
            "keyword": entry.keyword,
            "tag": entry.tag,
            "name": entry.name,
            "vr": entry.vr,
            "retired": entry.retired,
            "placeholder": _VR_PLACEHOLDERS.get(entry.vr, ""),
            "in_form": entry.keyword in _KEYS_BY_KEYWORD,
        }
        for _rank, entry in hits[:limit]
    ]
    return {"results": results, "total": len(hits)}


def extra_rows(keywords: Iterable[str], included: Iterable[str], values: Mapping[str, str]) -> list[dict[str, Any]]:
    """Form rows for the added tags of a saved query, in order."""
    included_set = set(included)
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for keyword in keywords:
        if keyword in seen or not is_extra_keyword(keyword):
            continue
        seen.add(keyword)
        key = lookup_key(keyword)
        assert key is not None
        rows.append(
            {
                "keyword": keyword,
                "label": key.label,
                "tag": key.tag,
                "vr": key.vr,
                "creator": key.private_creator,
                "placeholder": key.placeholder,
                "checked": keyword in included_set,
                "value": str(values.get(keyword, "")),
            }
        )
    return rows


def default_return_keys(level: str) -> list[str]:
    return [key.keyword for key in keys_for_level(level) if key.default_return]


def normalize_da(value: str) -> str:
    text = (value or "").strip()
    if not text:
        return ""
    if HTML_DATE.fullmatch(text):
        return text.replace("-", "")
    matched = HTML_DATE_RANGE.fullmatch(text)
    if matched:
        return matched.group(1).replace("-", "") + "-" + matched.group(2).replace("-", "")
    return text


def normalize_tm(value: str) -> str:
    text = (value or "").strip()
    if not text:
        return ""
    matched = HTML_TIME.fullmatch(text)
    if matched:
        seconds = matched.group(3) or "00"
        if "." in seconds:
            whole, frac = seconds.split(".", 1)
            return f"{matched.group(1)}{matched.group(2)}{whole.zfill(2)}.{frac}"
        return f"{matched.group(1)}{matched.group(2)}{seconds.zfill(2)}"
    return text.replace(":", "")


# Text value representations where DICOM wildcard matching (* and ?) applies.
WILDCARD_TEXT_VRS = ("LO", "SH", "PN", "ST", "LT", "UT", "AE", "CS")


def normalize_value(keyword: str, value: str) -> str:
    key = lookup_key(keyword)
    text = (value or "").strip()
    if not key or not text:
        return text
    if key.vr == "DA":
        return normalize_da(text)
    if key.vr == "TM":
        return normalize_tm(text)
    if key.vr in ("CS", "AS"):
        text = text.upper()
    if key.vr in WILDCARD_TEXT_VRS:
        # Vue's own search boxes use % as the wildcard (%123% = contains 123). DICOM uses *, and
        # a % sent as it is would be matched literally, so it is turned into * for the query.
        text = text.replace("%", "*")
    return text


# Extra Study-level filters of Dicom Anonymizer, Dicom Pixel Redact and Dicom Send: form field -> (keyword, label).
# None of them is a column of the result table. The body part, patient class and reason are Vue private tags.
STUDY_FILTERS: dict[str, tuple[str, str]] = {
    "study_description": ("StudyDescription", "Study Description"),
    "referring_physician": ("ReferringPhysicianName", "Referring Physician"),
    "body_part": ("TamarStudyBodyPart", "Study Body Part"),
    "patient_class": ("TamarPatientClass", "Patient Class"),
    "study_reason": ("TamarStudyReason", "Study Reason"),
}
_MAX_MATCH_LENGTH = {"SH": 16, "CS": 16, "LO": 64, "PN": 320, "ST": 1024}


def validate_match_text(keyword: str, value: str) -> str:
    """A text match value as it will be sent, or ValueError saying what is wrong with it.

    The value goes into a C-FIND identifier as a single DICOM value, so a backslash (which splits a value
    into several), a control character, a value longer than the field's VR allows, or a character that
    cannot be written in the Latin-1 character set the query declares would make the query invalid.
    """
    key = lookup_key(keyword)
    label = key.label if key else keyword
    text = normalize_value(keyword, value)
    if not text:
        return ""
    if any(ord(char) < 32 or ord(char) == 127 for char in text):
        raise ValueError(f"{label}: remove the line breaks and other control characters.")
    if "\\" in text:
        raise ValueError(f"{label}: remove the backslash. In DICOM it separates several values.")
    limit = _MAX_MATCH_LENGTH.get(key.vr if key else "", 64)
    if len(text) > limit:
        raise ValueError(f"{label}: at most {limit} characters, this has {len(text)}.")
    try:
        text.encode("latin-1")
    except UnicodeEncodeError:
        raise ValueError(f"{label}: only Latin-1 letters can be searched for (no characters outside Western European text).") from None
    return text


def validate_study_values(values: Mapping[str, str]) -> dict[str, str]:
    """Every match value of a Study-level query, normalised, or ValueError for the first one that is not valid.

    Text values are checked as validate_match_text does; dates, times and numbers are only normalised, as before.
    """
    checked: dict[str, str] = {}
    for keyword, raw in values.items():
        key = lookup_key(keyword)
        if key is not None and key.vr in WILDCARD_TEXT_VRS:
            text = validate_match_text(keyword, str(raw))
        else:
            text = normalize_value(keyword, str(raw))
        if text:
            checked[keyword] = text
    return checked


def study_filter_values(options: Mapping[str, Any]) -> dict[str, str]:
    """The extra Study-level filters in ``options``, as {keyword: validated value}. ValueError if one is invalid."""
    values: dict[str, str] = {}
    for field, (keyword, _label) in STUDY_FILTERS.items():
        text = validate_match_text(keyword, str(options.get(field) or ""))
        if text:
            values[keyword] = text
    return values


def _form_list(form: Mapping[str, Any], name: str) -> list[str]:
    getter = getattr(form, "getlist", None)
    if callable(getter):
        return [str(item) for item in getter(name)]
    raw = form.get(name)
    if raw is None:
        return []
    if isinstance(raw, (list, tuple)):
        return [str(item) for item in raw]
    return [str(raw)]


def _parse_studies(raw: Any) -> list[dict[str, Any]]:
    if raw is None or raw == "":
        return []
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError("Could not read the study / series list.") from exc
    if not isinstance(raw, list):
        raise ValueError("The study / series list must be a JSON array.")
    rows: list[dict[str, Any]] = []
    for item in raw:
        if isinstance(item, Mapping):
            rows.append(dict(item))
    return rows


def options_from_form(form: Mapping[str, Any]) -> dict[str, Any]:
    level = normalize_level(str(form.get("level") or "STUDY"))
    included = {item for item in _form_list(form, "include") if item}
    values: dict[str, str] = {}
    return_keys: list[str] = []
    for key in keys_for_level(level):
        raw = str(form.get(f"key_{key.keyword}") or "").strip()
        if raw:
            values[key.keyword] = raw
        if key.keyword in included or raw:
            return_keys.append(key.keyword)
    submitted = [*included, *(name[len("key_"):] for name in form.keys() if str(name).startswith("key_"))]
    extras = [kw for kw in dict.fromkeys(submitted) if is_extra_keyword(kw)][:EXTRA_MAX]
    for keyword in extras:
        raw = str(form.get(f"key_{keyword}") or "").strip()
        if raw:
            values[keyword] = raw
        if keyword in included or raw:
            return_keys.append(keyword)
    payload: dict[str, Any] = {"level": level, "values": values, "return_keys": return_keys}
    follow = str(form.get("follow") or "").strip()
    if follow:
        payload["follow"] = follow
    # Not one of the catalog's level-gated key_<name> fields — a Series key
    # (like Series Description) is locked out of the main form until a Study
    # Instance UID is on hand, which is exactly what "List series" fills in
    # per study. This field stays enabled regardless of the selected level.
    series_description_filter = str(form.get("series_description_filter") or "").strip()
    if series_description_filter:
        payload["series_description_filter"] = series_description_filter
    payload["combine_series"] = bool(form.get("combine_series"))
    combine_series_description = str(form.get("combine_series_description") or "").strip()
    if combine_series_description:
        payload["combine_series_description"] = combine_series_description
    studies = _parse_studies(form.get("studies_json") or form.get("studies"))
    if studies:
        payload["studies"] = studies
    payload["sr_include_findings"] = bool(form.get("sr_include_findings"))
    payload["sr_include_impression"] = bool(form.get("sr_include_impression"))
    raw_cap = str(form.get("max_records") or "").strip()
    if raw_cap:
        try:
            payload["max_records"] = int(raw_cap)
        except ValueError:
            pass
    return payload


def options_from_payload(options: Mapping[str, Any] | None) -> dict[str, Any]:
    options = dict(options or {})
    level = normalize_level(str(options.get("level") or "STUDY"))
    raw_values = options.get("values")
    values: dict[str, str] = {}
    if isinstance(raw_values, Mapping):
        for keyword, raw in raw_values.items():
            text = str(raw or "").strip()
            if text:
                values[str(keyword)] = text
    else:
        for key in keys_for_level(level):
            text = str(options.get(key.keyword) or options.get(key.keyword.lower()) or "").strip()
            if text:
                values[key.keyword] = text
        for alias, keyword in (
            ("patient_name", "PatientName"),
            ("patient_id", "PatientID"),
            ("accession_number", "AccessionNumber"),
            ("study_date", "StudyDate"),
            ("modality", "ModalitiesInStudy" if level == "STUDY" else "Modality"),
            ("study_instance_uid", "StudyInstanceUID"),
            ("series_instance_uid", "SeriesInstanceUID"),
        ):
            text = str(options.get(alias) or "").strip()
            if text and keyword not in values:
                values[keyword] = text
    requested = options.get("return_keys")
    if isinstance(requested, list) and requested:
        allowed = {key.keyword for key in keys_for_level(level)}
        return_keys = [str(item) for item in requested if str(item) in allowed or is_extra_keyword(str(item))]
    else:
        return_keys = default_return_keys(level)
    for keyword in values:
        if keyword not in return_keys and (
            any(keyword == key.keyword for key in keys_for_level(level)) or is_extra_keyword(keyword)
        ):
            return_keys.append(keyword)
    payload: dict[str, Any] = {"level": level, "values": values, "return_keys": return_keys}
    follow = str(options.get("follow") or "").strip()
    if follow:
        payload["follow"] = follow
    if "studies" in options:
        payload["studies"] = _parse_studies(options.get("studies"))
    elif "records" in options and options.get("follow"):
        payload["studies"] = _parse_studies(options.get("records"))
    payload["sr_include_findings"] = bool(options.get("sr_include_findings", True))
    payload["sr_include_impression"] = bool(options.get("sr_include_impression", True))
    if "max_records" in options:
        payload["max_records"] = options.get("max_records")
    return payload


def missing_parents(level: str, values: Mapping[str, str]) -> list[str]:
    level = normalize_level(level)
    missing: list[str] = []
    for keyword in LEVEL_PARENTS[level]:
        if not str(values.get(keyword) or "").strip():
            missing.append(keyword)
    return missing


def validate_query(level: str, values: Mapping[str, str]) -> str | None:
    missing = missing_parents(level, values)
    if missing:
        labels = ", ".join(_KEYS_BY_KEYWORD[name].label for name in missing)
        if level == "SERIES":
            return (
                f"Series C-FIND needs {labels}. Hierarchical Query/Retrieve does not "
                "search series across the archive without a Study Instance UID."
            )
        return (
            f"Image C-FIND needs {labels}. Hierarchical Query/Retrieve does not "
            "search instances without Study Instance UID and Series Instance UID."
        )
    for key in keys_for_level(level):
        if key.match_required and not str(values.get(key.keyword) or "").strip():
            return f"{key.label} is required."
    return None


def key_unlocked(key: FindKey, values: Mapping[str, str]) -> tuple[bool, str]:
    missing = [name for name in key.requires if not str(values.get(name) or "").strip()]
    if missing:
        labels = ", ".join(_KEYS_BY_KEYWORD[name].label for name in missing)
        return False, f"Enter {labels} first"
    if key.modality_in:
        modality = str(values.get("Modality") or "").strip().upper()
        if modality and modality not in {item.upper() for item in key.modality_in}:
            wanted = ", ".join(key.modality_in)
            return False, f"Available when Modality is {wanted} (or left empty)"
    return True, ""


def selected_keywords(level: str, values: Mapping[str, str], return_keys: Iterable[str]) -> list[str]:
    wanted = list(dict.fromkeys([*LEVEL_PARENTS[normalize_level(level)], *return_keys, *values]))
    allowed = {key.keyword for key in keys_for_level(level)}
    return [keyword for keyword in wanted if keyword in allowed or is_extra_keyword(keyword)]


def _parse_tag(tag: str) -> tuple[int, int]:
    inner = tag.strip().strip("()")
    group_hex, element_hex = inner.split(",", 1)
    return int(group_hex, 16), int(element_hex, 16)


def _coerce_vr(vr: str, text: str) -> Any:
    if text == "":
        return None
    if vr in {"US", "SS", "UL", "SL"}:
        return int(float(text))
    if vr in {"FL", "FD"}:
        return float(text)
    return text


def apply_key(dataset: Dataset, keyword: str, value: str) -> None:
    key = lookup_key(keyword)
    text = normalize_value(keyword, value)
    if key and key.raw_tag:
        group, element = _parse_tag(key.tag)
        dataset.add_new(Tag(group, element), key.vr, _coerce_vr(key.vr, text))
        return
    if key and key.private_creator:
        group, element = _parse_tag(key.tag)
        block = dataset.private_block(group, key.private_creator, create=True)
        block.add_new(element & 0xFF, key.vr, _coerce_vr(key.vr, text))
        return
    if key and keyword not in _KEYS_BY_KEYWORD:
        # An added standard tag: its single concrete VR, not the dictionary's "US or SS".
        group, element = _parse_tag(key.tag)
        try:
            dataset.add_new(Tag(group, element), key.vr, _coerce_vr(key.vr, text))
        except (ValueError, TypeError) as exc:
            raise ValueError(f"{key.label}: {text!r} is not a valid {key.vr} value ({exc})") from exc
        return
    tag = tag_for_keyword(keyword)
    if tag is None:
        raise KeyError(keyword)
    vr = dictionary_VR(tag)
    dataset.add_new(tag, vr, _coerce_vr(vr, text))


def build_identifier(level: str, values: Mapping[str, str], return_keys: Iterable[str]) -> Dataset:
    level = normalize_level(level)
    identifier = Dataset()
    identifier.QueryRetrieveLevel = level
    for keyword in selected_keywords(level, values, return_keys):
        apply_key(identifier, keyword, str(values.get(keyword) or ""))
    if any(not str(value).isascii() for value in values.values()):
        identifier.SpecificCharacterSet = "ISO_IR 100"  # the match values hold characters outside plain ASCII
    return identifier


def _stringify(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, PersonName):
        return str(value).strip()
    if isinstance(value, MultiValue) or isinstance(value, (list, tuple)):
        return "\\".join(part for part in (_stringify(item) for item in value) if part)
    if isinstance(value, bytes):
        return value.decode("ascii", "replace").strip()
    return str(value).strip()


_DT_VALUE = re.compile(r"^(\d{4})(\d{2})?(\d{2})?(\d{2})?(\d{2})?(\d{2})?(?:\.(\d{1,6}))?([+-]\d{4})?$")


def format_dt(value: str) -> str:
    """A DICOM date time (``20260617150738.000000``) as ``2026-06-17 15:07:38``, which Excel reads as a date.

    Only what the value holds is shown (``2026-06``, ``2026-06-17 15``); a fraction is kept only when it is not zero;
    a UTC offset is appended (``+02:00``). Anything that is not a date time is returned as it came."""
    match = _DT_VALUE.match(value.strip())
    if not match:
        return value
    year, month, day, hour, minute, second, fraction, offset = match.groups()
    text = year
    if month:
        text += f"-{month}"
    if day:
        text += f"-{day}"
    if hour:
        text += f" {hour}"
        if minute:
            text += f":{minute}"
            if second:
                text += f":{second}"
                if fraction and fraction.strip("0"):
                    text += "." + fraction.rstrip("0")
    if offset:
        text += f" {offset[:3]}:{offset[3:]}"
    return text


_DA_VALUE = re.compile(r"^(\d{4})(\d{2})(\d{2})$")
_TM_VALUE = re.compile(r"^(\d{2})(\d{2})?(\d{2})?(?:\.(\d{1,6}))?$")


def format_da(value: str) -> str:
    """A DICOM date (``20260617``) as ``2026-06-17``, which Excel reads as a date; anything else as it came."""
    match = _DA_VALUE.match(value.strip())
    return "-".join(match.groups()) if match else value


def format_tm(value: str) -> str:
    """A DICOM time (``081122``) as ``08:11:22``; a fraction is kept only when it is not zero."""
    match = _TM_VALUE.match(value.strip())
    if not match:
        return value
    hour, minute, second, fraction = match.groups()
    text = hour
    if minute:
        text += f":{minute}"
        if second:
            text += f":{second}"
            if fraction and fraction.strip("0"):
                text += "." + fraction.rstrip("0")
    return text


def display_record(record: dict[str, str]) -> dict[str, str]:
    """A result row with its dates and times in a readable form (for the table, Copy and the exports).

    Only for showing: a search value still goes out as YYYYMMDD and HHMMSS."""
    shown = dict(record)
    for keyword, value in record.items():
        key = lookup_key(keyword)
        if key and value:
            if key.vr == "DA":
                shown[keyword] = format_da(value)
            elif key.vr == "TM":
                shown[keyword] = format_tm(value)
    return shown


def _read_key(dataset: Dataset, keyword: str) -> str:
    key = lookup_key(keyword)
    if key and key.raw_tag:
        tag = Tag(*_parse_tag(key.tag))
        return _stringify(dataset[tag].value) if tag in dataset else ""
    if key and key.private_creator:
        group, element = _parse_tag(key.tag)
        try:
            block = dataset.private_block(group, key.private_creator)
            value = _stringify(block[element & 0xFF].value)
        except (KeyError, ValueError, IndexError):
            tag = Tag(group, element)
            value = _stringify(dataset[tag].value) if tag in dataset else ""
        return format_dt(value) if key.vr == "DT" else value
    value = _stringify(getattr(dataset, keyword, None))
    return format_dt(value) if key and key.vr == "DT" else value


def record_from_dataset(dataset: Dataset, columns: list[str]) -> dict[str, str]:
    return {keyword: _read_key(dataset, keyword) for keyword in columns}


def column_labels(columns: Iterable[str]) -> list[str]:
    labels: list[str] = []
    for keyword in columns:
        key = lookup_key(keyword)
        labels.append(key.label if key else keyword)
    return labels


def records_to_csv(records: list[dict[str, str]], columns: list[str]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(column_labels(columns))
    for record in records:
        writer.writerow([record.get(column, "") for column in columns])
    return buffer.getvalue()


def records_to_json(records: list[dict[str, str]], columns: list[str], *, level: str) -> str:
    payload = {
        "level": normalize_level(level),
        "columns": [{"keyword": column, "label": label} for column, label in zip(columns, column_labels(columns))],
        "records": [{column: record.get(column, "") for column in columns} for record in records],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def catalog_payload() -> dict[str, Any]:
    return {
        "levels": [
            {
                "id": level,
                "label": LEVEL_LABELS[level],
                "parents": list(LEVEL_PARENTS[level]),
            }
            for level in LEVELS
        ],
        "groups": list(GROUPS),
        "search_keys": [asdict(key) for key in KEYS],
        "extra_vrs": list(EXTRA_PRIVATE_VRS),
    }
