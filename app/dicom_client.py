"""Shared pynetdicom Application Entity helpers."""

from __future__ import annotations

import io
import logging
from contextlib import contextmanager
from typing import Any, Iterator

from pydicom.uid import ExplicitVRLittleEndian, HTJ2KLossless, HTJ2KLosslessRPCL, ImplicitVRLittleEndian, UID
from pynetdicom import AE, DEFAULT_TRANSFER_SYNTAXES

from app.models import LocalAE, RemoteNode

PREFERRED_TS = [ImplicitVRLittleEndian, ExplicitVRLittleEndian]

# High-Throughput JPEG 2000, lossless only (the plain and the progressive RPCL variant). HTJ2K (…4.203) is left out
# on purpose: it may be lossy, and these syntaxes are only offered so images keep their full quality.
HTJ2K_LOSSLESS_TS = [HTJ2KLossless, HTJ2KLosslessRPCL]

# DICOM allows 128 presentation contexts in one association.
MAX_CONTEXTS = 128


def storage_transfer_syntaxes(local: LocalAE) -> list[str]:
    """The transfer syntaxes this side takes images in (Storage SCP, C-GET): HTJ2K lossless first when it is on.

    The uncompressed ones stay in the list, so a PACS that cannot send HTJ2K still can send the images.
    """
    plain = [str(ts) for ts in DEFAULT_TRANSFER_SYNTAXES]
    if getattr(local, "htj2k", False):
        return [str(ts) for ts in HTJ2K_LOSSLESS_TS] + plain
    return plain


def _transfer_syntax(ds: Any) -> UID | None:
    meta = getattr(ds, "file_meta", None)
    value = getattr(meta, "TransferSyntaxUID", None) if meta is not None else None
    return UID(str(value)) if value else None


def associate_store(local: LocalAE, remote: RemoteNode, datasets: list[Any]):
    """Open a C-STORE association for these datasets, keeping compressed images (such as HTJ2K) as they are.

    Per SOP Class one context with the uncompressed syntaxes, plus one context per compressed syntax the images are
    in, so the destination can accept each on its own. When that would pass the 128-context limit only the
    uncompressed contexts are offered, and send_fitted() decompresses.
    """
    plain: list[str] = []
    compressed: list[tuple[str, str]] = []
    for ds in datasets:
        sop = str(getattr(ds, "SOPClassUID", "") or "")
        if not sop:
            continue
        if sop not in plain:
            plain.append(sop)
        ts = _transfer_syntax(ds)
        if ts is not None and ts.is_compressed and (sop, str(ts)) not in compressed:
            compressed.append((sop, str(ts)))
    ae = make_ae(local)
    for sop in plain:
        ae.add_requested_context(sop, PREFERRED_TS)
    if len(plain) + len(compressed) <= MAX_CONTEXTS:
        for sop, ts in compressed:
            ae.add_requested_context(sop, [ts])
    return ae, connect(ae, remote)


def send_fitted(assoc: Any, ds: Any):
    """C-STORE one dataset; a compressed one the destination did not accept in its own syntax is decompressed first."""
    ts = _transfer_syntax(ds)
    if ts is not None and ts.is_compressed:
        sop = str(getattr(ds, "SOPClassUID", "") or "")
        accepted = {
            (str(c.abstract_syntax), str(c.transfer_syntax[0]))
            for c in (getattr(assoc, "accepted_contexts", None) or [])
            if getattr(c, "transfer_syntax", None)
        }
        if (sop, str(ts)) not in accepted:
            ds.decompress(generate_instance_uid=False)  # pydicom would otherwise give the image a new SOP Instance UID
    return assoc.send_c_store(ds)


def make_ae(local: LocalAE) -> AE:
    ae = AE(ae_title=local.ae_title)
    ae.maximum_pdu_size = local.max_pdu
    ae.acse_timeout = local.timeout_seconds
    ae.dimse_timeout = local.timeout_seconds
    ae.network_timeout = local.timeout_seconds
    if local.implementation_version:
        ae.implementation_version_name = local.implementation_version
    return ae


def uid_name(value: Any) -> str:
    try:
        return UID(str(value)).name
    except Exception:  # noqa: BLE001
        return str(value)


def context_rows(assoc: Any) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for accepted, contexts in (
        (True, getattr(assoc, "accepted_contexts", None) or []),
        (False, getattr(assoc, "rejected_contexts", None) or []),
    ):
        for context in contexts:
            syntaxes = getattr(context, "transfer_syntax", None) or []
            transfer = str(syntaxes[0]) if syntaxes else ""
            rows.append(
                {
                    "abstract_syntax": str(getattr(context, "abstract_syntax", "")),
                    "name": uid_name(getattr(context, "abstract_syntax", "")),
                    "transfer_syntax": transfer,
                    "transfer_syntax_name": uid_name(transfer) if transfer else "",
                    "accepted": accepted,
                }
            )
    return rows


def rejected_sop_message(
    contexts: list[dict[str, Any]],
    requested: str,
    extra: str = "",
) -> str | None:
    if not contexts or any(row.get("accepted") for row in contexts):
        return None
    names = ", ".join(
        str(row.get("name") or row.get("abstract_syntax") or "SOP Class") for row in contexts
    )
    message = f"The peer did not accept {requested} ({names})."
    if extra:
        return f"{message} {extra}"
    return message


def connect(ae: AE, remote: RemoteNode, **kwargs: Any):
    """``ae.associate`` to the node, over TLS when the node is set up for it. When a TLS association cannot be made,
    the reason (certificate, protocol, client certificate) is kept on the association for ``reject_reason``."""
    from app import dicom_tls

    tls = dicom_tls.tls_args(remote)
    if tls is not None:
        kwargs["tls_args"] = tls
    assoc = ae.associate(remote.connect_host, remote.port, ae_title=remote.ae_title, **kwargs)
    if tls is not None and not getattr(assoc, "is_established", False):
        assoc.tls_error = dicom_tls.probe(remote, float(ae.acse_timeout or 5))  # type: ignore[attr-defined]
    return assoc


def associate(
    local: LocalAE,
    remote: RemoteNode,
    abstract_syntaxes: list[Any],
    transfer_syntaxes: list[Any] | None = None,
):
    ae = make_ae(local)
    syntaxes = list(transfer_syntaxes) if transfer_syntaxes else PREFERRED_TS
    for syntax in abstract_syntaxes:
        ae.add_requested_context(syntax, syntaxes)
    return ae, connect(ae, remote)


# A C-GET association carries the images itself, so it must offer the storage SOP Classes it is willing
# to receive. DICOM allows 128 presentation contexts in one association; one is the C-GET itself.
MAX_GET_STORAGE_CONTEXTS = 127


def associate_get(local: LocalAE, remote: RemoteNode, on_store: Any):
    """Open an association for C-GET: Study Root GET plus the storage classes this side can receive.

    The remote sends each image back as a C-STORE sub-operation on this same association (this side
    plays the Storage SCP role for it), so no listener and no destination registration is needed.
    ``on_store`` is the C-STORE handler that receives each image.
    """
    from pynetdicom import evt
    from pynetdicom.presentation import build_role
    from pynetdicom.sop_class import StudyRootQueryRetrieveInformationModelGet

    from app.storage_sop_classes import ALL_STORAGE_SOP_CLASSES

    ae = make_ae(local)
    ae.add_requested_context(StudyRootQueryRetrieveInformationModelGet, PREFERRED_TS)
    roles = []
    syntaxes = storage_transfer_syntaxes(local)
    for sop in ALL_STORAGE_SOP_CLASSES[:MAX_GET_STORAGE_CONTEXTS]:
        ae.add_requested_context(sop, syntaxes)
        roles.append(build_role(sop, scp_role=True))
    assoc = connect(ae, remote, ext_neg=roles, evt_handlers=[(evt.EVT_C_STORE, on_store)])
    return ae, assoc


@contextmanager
def capture_pynetdicom_log() -> Iterator[io.StringIO]:
    log_stream = io.StringIO()
    handler = logging.StreamHandler(log_stream)
    handler.setLevel(logging.INFO)
    logger = logging.getLogger("pynetdicom")
    previous = logger.level
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    try:
        yield log_stream
    finally:
        logger.removeHandler(handler)
        logger.setLevel(previous)


def reject_reason(assoc: Any) -> str:
    tls_error = getattr(assoc, "tls_error", None)
    if tls_error:
        return tls_error
    try:
        if getattr(assoc, "is_rejected", False):
            primitive = getattr(getattr(assoc, "acceptor", None), "primitive", None)
            if primitive is not None:
                result = getattr(primitive, "result_str", None) or getattr(
                    primitive, "result", "rejected"
                )
                diagnostic = getattr(primitive, "diagnostic_str", None) or getattr(
                    primitive, "diagnostic", ""
                )
                return f"Association rejected: {result} {diagnostic}".strip()
            return "Association rejected by the remote AE."
        if getattr(assoc, "is_aborted", False):
            return "Association aborted before it was established."
    except Exception:  # noqa: BLE001
        pass
    return "Association rejected, aborted, or the host did not accept a DICOM connection."
