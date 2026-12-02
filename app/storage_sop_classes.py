"""SOP Classes the local Storage SCP accepts, beyond Structured Reports.

Kept separate from app.sr (which is specifically about identifying and parsing
Structured Reports) so that widening what the listener accepts never changes
what is_structured_report() considers an SR.
"""

from __future__ import annotations

from typing import Any

from pydicom.uid import UID
from pynetdicom.sop_class import (
    ComputedRadiographyImageStorage,
    CTImageStorage,
    DigitalMammographyXRayImageStorageForPresentation,
    DigitalMammographyXRayImageStorageForProcessing,
    DigitalXRayImageStorageForPresentation,
    DigitalXRayImageStorageForProcessing,
    EnhancedCTImageStorage,
    EnhancedMRImageStorage,
    MRImageStorage,
    NuclearMedicineImageStorage,
    PositronEmissionTomographyImageStorage,
    SecondaryCaptureImageStorage,
    UltrasoundImageStorage,
    UltrasoundMultiFrameImageStorage,
    XRayAngiographicImageStorage,
    XRayRadiofluoroscopicImageStorage,
)

from app.sr import SR_STORAGE_SOP_CLASSES

GENERAL_IMAGE_STORAGE_SOP_CLASSES: tuple[Any, ...] = (
    CTImageStorage,
    EnhancedCTImageStorage,
    MRImageStorage,
    EnhancedMRImageStorage,
    DigitalXRayImageStorageForPresentation,
    DigitalXRayImageStorageForProcessing,
    DigitalMammographyXRayImageStorageForPresentation,
    DigitalMammographyXRayImageStorageForProcessing,
    ComputedRadiographyImageStorage,
    UltrasoundImageStorage,
    UltrasoundMultiFrameImageStorage,
    SecondaryCaptureImageStorage,
    NuclearMedicineImageStorage,
    PositronEmissionTomographyImageStorage,
    XRayAngiographicImageStorage,
    XRayRadiofluoroscopicImageStorage,
)

def _every_storage_sop_class() -> tuple[Any, ...]:
    """SR and the general images first, then every other storage class pynetdicom knows
    (waveforms such as ECG, encapsulated PDF, visible light, radiotherapy, ...), then the
    storage classes of the DICOM dictionary pydicom ships that pynetdicom does not list
    (for example the newer Breast Projection X-Ray images). A PACS that cannot store what it
    was asked to move to this computer fails the whole C-MOVE (for example with status
    0xC100), so the listener accepts any object a PACS can hold, not just the ones a tool reads.

    Not included: Storage Commitment (a different service, not a C-STORE) and the Media
    Storage Directory (a file on a medium, never sent over a network).
    """
    from pydicom._uid_dict import UID_dictionary
    from pynetdicom import StoragePresentationContexts

    first = SR_STORAGE_SOP_CLASSES + GENERAL_IMAGE_STORAGE_SOP_CLASSES
    seen = {str(uid) for uid in first}
    rest: list[Any] = []
    for context in StoragePresentationContexts:
        if str(context.abstract_syntax) not in seen:
            seen.add(str(context.abstract_syntax))
            rest.append(context.abstract_syntax)
    for uid, (name, kind, *_unused) in UID_dictionary.items():
        if kind == "SOP Class" and "Storage" in name and uid not in seen and not name.startswith(_NOT_C_STORE):
            seen.add(uid)
            rest.append(UID(uid))
    return first + tuple(rest)


_NOT_C_STORE = ("Storage Commitment", "Media Storage Directory")


# Everything the local Storage SCP negotiates when Accept C-STORE is on.
ALL_STORAGE_SOP_CLASSES: tuple[Any, ...] = _every_storage_sop_class()
