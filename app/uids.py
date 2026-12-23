"""UIDs created by Dicommunication.

Every UID this program makes (SOP Instance, Series, Study) starts with its own root, the IANA Private Enterprise
Number 68233 under ``1.3.6.1.4.1`` (``1.3.6.1.4.1.68233``), instead of pydicom's default root. The Implementation
Class UID in the file meta information of files this program writes is ``<root>1``. Existing UIDs are never rewritten.
"""

from __future__ import annotations

from pydicom.uid import UID, generate_uid

UID_ROOT = "1.3.6.1.4.1.68233."
IMPLEMENTATION_CLASS_UID = UID(UID_ROOT + "1")


def new_uid() -> UID:
    """A new random UID (at most 64 characters) under this program's root."""
    return generate_uid(prefix=UID_ROOT)
