"""Test a remote DICOM node: what it answers and how images can be retrieved from it.

Used by the Test button on Configuration, Remote DICOM nodes, before or after saving a node. Only
negotiates and asks; nothing is stored or retrieved, and no patient data is read.

* C-ECHO, and which of Study Root FIND / MOVE the node accepts, on one association.
* C-GET on an association built exactly as a real retrieve builds it (Study Root GET plus the storage
  classes this side can receive), so a node that refuses that many contexts shows up here too.
* For C-MOVE, a request for a study that does not exist, to see whether the node knows this
  workstation's AE Title as a destination (status 0xA801 when it does not).
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from pydicom.dataset import Dataset
from pydicom.uid import generate_uid
from pynetdicom.sop_class import (
    StudyRootQueryRetrieveInformationModelFind,
    StudyRootQueryRetrieveInformationModelGet,
    StudyRootQueryRetrieveInformationModelMove,
    Verification,
)

from app.dicom_client import associate, associate_get, reject_reason
from app.models import LocalAE, RemoteNode
from app.retrieve import AE_NOT_ALLOWED_HINT, C_GET, C_MOVE, METHOD_LABELS, WADO, remote_method

OK, WARN, FAIL, INFO = "ok", "warn", "fail", "info"
TEST_TIMEOUT_SECONDS = 6.0


@dataclass
class NodeCheck:
    name: str
    status: str  # ok | warn | fail | info
    message: str


@dataclass
class NodeTestResult:
    checks: list[NodeCheck] = field(default_factory=list)
    conclusion: str = ""
    duration_ms: int = 0

    @property
    def ok(self) -> bool:
        return bool(self.checks) and not any(check.status == FAIL for check in self.checks)

    def add(self, name: str, status: str, message: str) -> None:
        self.checks.append(NodeCheck(name, status, message))


def _accepted(assoc, abstract_syntax) -> bool:
    wanted = str(abstract_syntax)
    return any(str(getattr(c, "abstract_syntax", "")) == wanted for c in (assoc.accepted_contexts or []))


def _release(assoc) -> None:
    if assoc is not None and getattr(assoc, "is_established", False):
        try:
            assoc.release()
        except Exception:  # noqa: BLE001
            try:
                assoc.abort()
            except Exception:  # noqa: BLE001
                pass


def _probe_identifier() -> Dataset:
    """A Study level identifier for a study that cannot exist (a fresh UID)."""
    ds = Dataset()
    ds.QueryRetrieveLevel = "STUDY"
    ds.StudyInstanceUID = generate_uid()
    return ds


def _check_move_destination(assoc, dest_ae: str) -> NodeCheck:
    name = "C-MOVE destination"
    try:
        for status, _identifier in assoc.send_c_move(
            _probe_identifier(), dest_ae, StudyRootQueryRetrieveInformationModelMove
        ):
            if not status:
                return NodeCheck(name, WARN, f"The node gave no answer to a C-MOVE request (timeout or abort). {AE_NOT_ALLOWED_HINT}")
            code = int(status.Status)
            if code in (0xFF00, 0xFF01):
                continue
            if code == 0xA801:
                return NodeCheck(
                    name,
                    WARN,
                    f"The node does not know {dest_ae} as a move destination (status 0xA801). For C-MOVE, register "
                    f"{dest_ae} on the node with this workstation's address and listen port. C-GET does not need this.",
                )
            if code == 0x0000:
                return NodeCheck(
                    name,
                    OK,
                    f"The node accepted a C-MOVE request to {dest_ae} and raised no destination error. It cannot "
                    "be proven until a real study is moved, because this test asked for a study that does not exist.",
                )
            return NodeCheck(
                name, INFO,
                f"The node answered 0x{code:04X} to a C-MOVE request to {dest_ae}; whether it knows that destination "
                "could not be told from this.",
            )
    except Exception as exc:  # noqa: BLE001
        return NodeCheck(name, WARN, f"The C-MOVE request failed: {type(exc).__name__}: {exc}")
    return NodeCheck(name, WARN, f"The node gave no answer to a C-MOVE request. {AE_NOT_ALLOWED_HINT}")


def test_remote(
    local: LocalAE,
    remote: RemoteNode,
    *,
    dest_ae: str,
    storage_ready: bool,
) -> NodeTestResult:
    """Run every check. ``dest_ae`` is this workstation's listen AE Title, ``storage_ready`` whether its
    Storage SCP is on and listening (what C-MOVE needs)."""
    started = time.perf_counter()
    result = NodeTestResult()
    probe = local.model_copy(update={"timeout_seconds": min(float(local.timeout_seconds), TEST_TIMEOUT_SECONDS)})

    # 1. Association, C-ECHO, FIND/MOVE acceptance, C-MOVE destination.
    assoc = None
    find_ok = move_ok = False
    try:
        _ae, assoc = associate(
            probe,
            remote,
            [Verification, StudyRootQueryRetrieveInformationModelFind, StudyRootQueryRetrieveInformationModelMove],
        )
        if not getattr(assoc, "is_established", False):
            result.add(
                "Association",
                FAIL,
                f"{reject_reason(assoc)} Check the AE Title ({remote.ae_title}), the address and port "
                f"({remote.endpoint}), that the node allows {probe.ae_title} to connect, and any firewall.",
            )
        else:
            result.add("Association", OK, f"Associated as {probe.ae_title} with {remote.ae_title} at {remote.endpoint}.")
            if _accepted(assoc, Verification):
                status = assoc.send_c_echo()
                code = int(status.Status) if status else None
                result.add(
                    "C-ECHO",
                    OK if code == 0 else FAIL,
                    "The node answers Verification." if code == 0 else
                    f"The node accepted Verification but answered {'nothing' if code is None else f'0x{code:04X}'}.",
                )
            else:
                result.add("C-ECHO", WARN, "The node does not accept Verification (C-ECHO). That is unusual but not fatal.")
            find_ok = _accepted(assoc, StudyRootQueryRetrieveInformationModelFind)
            move_ok = _accepted(assoc, StudyRootQueryRetrieveInformationModelMove)
            result.add(
                "C-FIND",
                OK if find_ok else WARN,
                "Study Root Query (C-FIND) is accepted." if find_ok else
                "Study Root Query (C-FIND) is not accepted: the Analytics, Anonymizer, Pixel Redact and Send tools cannot list studies here.",
            )
            if move_ok:
                result.checks.append(_check_move_destination(assoc, dest_ae))
    except Exception as exc:  # noqa: BLE001
        result.add("Association", FAIL, f"{type(exc).__name__}: {exc}")
    finally:
        _release(assoc)

    web_used = _dicomweb_checks(result, probe, remote)
    if not result.ok:
        result.conclusion = (
            "The DICOM side could not be reached, so nothing else was tested." if not web_used
            else "The DICOM side could not be reached, so C-GET and C-MOVE were not tested. The DICOMweb checks above ran."
        )
        result.duration_ms = int((time.perf_counter() - started) * 1000)
        return result

    # 2. C-GET, negotiated the way a real retrieve does it.
    get_ok = False
    get_assoc = None
    try:
        _ae, get_assoc = associate_get(probe, remote, lambda event: 0x0000)
        if getattr(get_assoc, "is_established", False) and _accepted(get_assoc, StudyRootQueryRetrieveInformationModelGet):
            storage = [
                c for c in (get_assoc.accepted_contexts or [])
                if str(getattr(c, "abstract_syntax", "")) != str(StudyRootQueryRetrieveInformationModelGet)
            ]
            get_ok = bool(storage)
            if get_ok:
                result.add(
                    "C-GET",
                    OK,
                    f"The node accepts Study Root C-GET and {len(storage)} storage SOP Classes to send back on the same connection.",
                )
            else:
                result.add(
                    "C-GET", WARN,
                    "The node accepts Study Root C-GET but none of the storage SOP Classes offered, so it could send no images back.",
                )
        else:
            result.add("C-GET", WARN, "The node does not accept Study Root C-GET (many PACS only offer C-MOVE).")
    except Exception as exc:  # noqa: BLE001
        result.add("C-GET", WARN, f"The C-GET association failed: {type(exc).__name__}: {exc}")
    finally:
        _release(get_assoc)

    # 3. This workstation, for C-MOVE.
    result.add(
        "This workstation (C-MOVE)",
        OK if storage_ready else INFO,
        f"Accept C-STORE is on and {dest_ae} is listening, so the node can send images here." if storage_ready else
        "Accept C-STORE is off or the Storage SCP is not listening, so C-MOVE cannot deliver images here. "
        "C-GET does not need it.",
    )

    result.conclusion = _conclusion(remote, get_ok, move_ok, storage_ready)
    if remote.dicomweb_url:
        result.conclusion += _web_conclusion(remote)
    result.duration_ms = int((time.perf_counter() - started) * 1000)
    return result


def _dicomweb_checks(result: NodeTestResult, local: LocalAE, remote: RemoteNode) -> bool:
    """The read-only DICOMweb checks, when the node has a DICOMweb URL. A failure is only a failure of the node
    when a tool is set to use DICOMweb for it; otherwise it is a warning."""
    if not remote.dicomweb_url:
        return False
    from app.tools.dicomweb import DicomWebTool

    needed = "qido-rs" in (remote.query_method,) or remote.retrieve_method == "wado-rs"
    outcome = DicomWebTool().run(local, None, {
        "base_url": remote.dicomweb_url, "authorization": remote.dicomweb_authorization,
        "verify_tls": remote.dicomweb_verify_tls,
    })
    for step in outcome.steps:
        if step.message.startswith("Skipped"):
            continue
        bad = FAIL if needed and step.name != "Certificate" else WARN
        result.add(f"DICOMweb: {step.name}", OK if step.ok else bad, step.message)
    if not outcome.steps:
        result.add("DICOMweb", FAIL if needed else WARN, outcome.summary)
    return True


def _web_conclusion(remote: RemoteNode) -> str:
    chosen = [label for label, on in (
        ("QIDO-RS for queries", remote.query_method == "qido-rs"),
        ("WADO-RS for retrieves", remote.retrieve_method == "wado-rs"),
        ("STOW-RS for stores", remote.store_method == "stow-rs"),
    ) if on]
    return f" Tools will use {' and '.join(chosen)} on this node (see the DICOMweb lines above)." if chosen else (
        " DICOMweb is set up for this node but no tool is set to use it: choose QIDO-RS, WADO-RS or STOW-RS in the form."
    )


def _conclusion(remote: RemoteNode, get_ok: bool, move_ok: bool, storage_ready: bool) -> str:
    chosen = remote_method(remote)
    if chosen == WADO:
        return "Set to WADO-RS only: retrieves use DICOMweb (see the DICOMweb lines), not C-GET or C-MOVE."
    if chosen == C_GET:
        if get_ok:
            return "Set to C-GET only, and the node supports it. Retrieves will use C-GET."
        return "Set to C-GET only, but the node does not support C-GET. Retrieves will fail; choose Auto or C-MOVE only."
    if chosen == C_MOVE:
        if not move_ok:
            return "Set to C-MOVE only, but the node does not accept C-MOVE. Retrieves will fail; choose Auto or C-GET only."
        if not storage_ready:
            return "Set to C-MOVE only, but Accept C-STORE is off or not listening here, so retrieves will fail until it is on."
        return "Set to C-MOVE only, and the node accepts it. Retrieves will use C-MOVE (check the destination line above)."
    # Auto
    if get_ok:
        return "Auto will use C-GET: nothing needs registering on the node."
    if move_ok and storage_ready:
        return (
            "Auto will fall back to C-MOVE, because the node does not support C-GET. "
            f"Setting this node to {METHOD_LABELS[C_MOVE]} only skips the failed C-GET attempt each time."
        )
    if move_ok:
        return (
            "The node only supports C-MOVE, but Accept C-STORE is off or not listening here, so retrieves will fail "
            "until it is switched on under Local DICOM AE."
        )
    return "The node supports neither C-GET nor C-MOVE: it can answer queries, but images cannot be retrieved from it."
