"""Store to a node over STOW-RS instead of C-STORE.

For a node whose ``store_method`` is ``stow-rs`` (Configuration, Remote nodes). Instances go to ``{url}/studies`` as
multipart/related, in batches. The server answers per instance (FailedSOPSequence), so a batch can partly succeed.
Nothing here puts patient data in an error message: only counts, status codes and the server's failure reason.
"""

from __future__ import annotations

import io
import uuid
from typing import Iterable

from pydicom import dcmwrite
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, ImplicitVRLittleEndian

from app.dicomweb_client import DICOM_JSON, node_headers, request
from app.models import LocalAE, RemoteNode
from app.uids import IMPLEMENTATION_CLASS_UID

STOW = "stow-rs"
BATCH_INSTANCES = 50
BATCH_BYTES = 32 * 1024 * 1024
TAG_FAILED, TAG_REFERENCED_SOP, TAG_REASON = "00081198", "00081155", "00081197"

# What the server may answer for one instance (DICOM PS3.18 table 10.5.3-1), in words.
FAILURE_REASONS = {
    "0110": "processing failure",
    "0122": "the SOP Class is not supported",
    "A700": "out of resources",
    "A900": "the data does not match the SOP Class",
    "C000": "cannot understand the data",
    "C122": "the Transfer Syntax is not supported",
    "0111": "duplicate SOP Instance",
    "0213": "resource limitation",
}


def use_stow(remote: RemoteNode) -> bool:
    return remote.store_method == STOW and bool(remote.dicomweb_url)


def instance_bytes(ds: Dataset) -> bytes:
    """The instance as a DICOM file. A dataset that arrived over C-STORE has no file meta: it is built from the dataset."""
    meta = getattr(ds, "file_meta", None)
    if meta is None or "TransferSyntaxUID" not in meta:
        meta = FileMetaDataset()
        meta.TransferSyntaxUID = ImplicitVRLittleEndian if getattr(ds, "is_implicit_VR", False) else ExplicitVRLittleEndian
        ds.file_meta = meta
    meta.MediaStorageSOPClassUID = ds.SOPClassUID
    meta.MediaStorageSOPInstanceUID = ds.SOPInstanceUID
    if "ImplementationClassUID" not in meta:
        meta.ImplementationClassUID = IMPLEMENTATION_CLASS_UID
    buffer = io.BytesIO()
    dcmwrite(buffer, ds, enforce_file_format=True)
    return buffer.getvalue()


def _body(parts: list[bytes], boundary: str) -> bytes:
    out = bytearray()
    for part in parts:
        out += f"--{boundary}\r\nContent-Type: application/dicom\r\n\r\n".encode() + part + b"\r\n"
    out += f"--{boundary}--\r\n".encode()
    return bytes(out)


def _failures(reply) -> tuple[int, str]:
    """(how many instances the server reported as failed, the first reason in words)."""
    try:
        payload = reply.json()
    except Exception:  # noqa: BLE001
        return 0, ""
    items = ((payload.get(TAG_FAILED) or {}).get("Value") or []) if isinstance(payload, dict) else []
    reason = ""
    if items and isinstance(items[0], dict):
        code = str(((items[0].get(TAG_REASON) or {}).get("Value") or [""])[0])
        reason = FAILURE_REASONS.get(f"{int(code):04X}", f"reason {code}") if code.isdigit() else ""
    return len(items), reason


def stow_batch(local: LocalAE, remote: RemoteNode, parts: list[bytes]) -> tuple[int, str]:
    """POST one batch. Returns (instances stored, error). A partial answer gives both."""
    boundary = uuid.uuid4().hex
    reply = request(
        remote.dicomweb_url + "/studies", method="POST", data=_body(parts, boundary),
        headers={**node_headers(remote), "Accept": DICOM_JSON, "Content-Type": f'multipart/related; type="application/dicom"; boundary={boundary}'},
        timeout=max(float(local.timeout_seconds or 30), 60.0), verify_tls=remote.dicomweb_verify_tls,
    )
    if reply.error:
        return 0, f"STOW-RS: {reply.error}"
    if reply.status in (401, 403):
        return 0, f"STOW-RS: HTTP {reply.status}, the DICOMweb server wants authentication (set the Authorization on the node) or refuses it."
    if reply.status in (200, 202, 409):
        failed, reason = _failures(reply)
        stored = 0 if reply.status == 409 and not failed else max(len(parts) - failed, 0)
        if failed or reply.status == 409:
            count = failed or len(parts)
            return stored, f"STOW-RS: the server refused {count} of {len(parts)} instance(s) (HTTP {reply.status}{', ' + reason if reason else ''})."
        return stored, ""
    return 0, f"STOW-RS: HTTP {reply.status}"


def stow_datasets(local: LocalAE, remote: RemoteNode, datasets: Iterable[Dataset]) -> tuple[int, str]:
    """Store every dataset. Returns (stored, error) like the C-STORE senders do; stops at the first batch that fails."""
    stored = 0
    batch: list[bytes] = []
    size = 0

    def flush() -> str:
        nonlocal stored, batch, size
        if not batch:
            return ""
        count, error = stow_batch(local, remote, batch)
        stored += count
        batch, size = [], 0
        return error

    for ds in datasets:
        try:
            data = instance_bytes(ds)
        except Exception as exc:  # noqa: BLE001
            return stored, f"Could not prepare an instance for STOW-RS: {type(exc).__name__}: {exc}"
        if batch and (len(batch) >= BATCH_INSTANCES or size + len(data) > BATCH_BYTES):
            error = flush()
            if error:
                return stored, error
        batch.append(data)
        size += len(data)
    error = flush()  # before reading `stored`: the tuple would evaluate it first
    return stored, error
