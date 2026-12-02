"""SOP Classes the local Storage SCP accepts, beyond Structured Reports.

Kept separate from app.sr (which is specifically about identifying and parsing
Structured Reports) so that widening what the listener accepts never changes
what is_structured_report() considers an SR.
"""

from __future__ import annotations

from typing import Any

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
    """SR and the general images first, then every other storage class pynetdicom
    knows (waveforms such as ECG, encapsulated PDF, visible light, radiotherapy,
    ...): a PACS that cannot store what it was asked to move to this computer
    fails the whole C-MOVE (for example with status 0xC100), so the listener has
    to accept any object a PACS can hold, not just the ones a tool reads.
    """
    from pynetdicom import StoragePresentationContexts

    first = SR_STORAGE_SOP_CLASSES + GENERAL_IMAGE_STORAGE_SOP_CLASSES
    seen = {str(uid) for uid in first}
    rest = tuple(
        context.abstract_syntax for context in StoragePresentationContexts if str(context.abstract_syntax) not in seen
    )
    return first + rest


# Everything the local Storage SCP negotiates when Accept C-STORE is on.
ALL_STORAGE_SOP_CLASSES: tuple[Any, ...] = _every_storage_sop_class()
