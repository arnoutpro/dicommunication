"""Retrieve images from a PACS with C-GET or C-MOVE, whichever it supports.

Two ways to ask a PACS for images:

* **C-MOVE** asks the PACS to send the images to *another* DICOM node. Here that node is this
  workstation's own Storage SCP, so the PACS must know this AE Title as a destination (host and
  port) and be able to open a connection back to it.
* **C-GET** asks the PACS to send the images back on the *same* association that carried the
  request. Nothing has to be registered on the PACS and no connection comes back in, so it also
  works through NAT or a firewall. Not every PACS implements it.

Every tool that retrieves goes through :class:`Retriever`. Per remote node the method is *Auto*
(try C-GET, fall back to C-MOVE), *C-GET only* or *C-MOVE only* (``RemoteNode.retrieve_method``).
"""

from __future__ import annotations

import io
import threading
import time
from dataclasses import dataclass, field
from typing import Any

from pydicom import dcmread
from pydicom.dataset import Dataset
from pynetdicom.sop_class import (
    StudyRootQueryRetrieveInformationModelGet,
    StudyRootQueryRetrieveInformationModelMove,
)

from app.applog import log
from app.dicom_client import associate, associate_get, context_rows, reject_reason, rejected_sop_message
from app.dicomweb_client import multipart_parts, node_headers, open_stream
from app.models import LocalAE, RemoteNode
from app.mwl_scp import STORAGE_INBOX

AUTO = "auto"
C_GET = "c-get"
C_MOVE = "c-move"
WADO = "wado-rs"  # DICOMweb, only when the node says so (RemoteNode.retrieve_method); never part of Auto
METHODS = (AUTO, C_GET, C_MOVE, WADO)
METHOD_LABELS = {AUTO: "Auto", C_GET: "C-GET", C_MOVE: "C-MOVE", WADO: "WADO-RS"}

PENDING = {0xFF00, 0xFF01}

STATUS_HINTS = {
    0xA801: "Move Destination unknown: the PACS does not have this AE Title registered as a C-MOVE destination.",
    0xA701: "The PACS is out of resources for this request.",
    0xA702: "The PACS could not send some images (sub-operations failed).",
    0xA900: "The PACS did not accept the identifier for this level.",
    0xB000: "Some images could not be sent (sub-operations completed with failures).",
    0xC000: "The PACS could not process the request.",
    0xC002: "Unable to process the C-MOVE identifier.",
    0xFE00: "The retrieve was cancelled.",
}

# Some PACS (Orthanc among them) answer a C-GET or C-MOVE from an AE Title they do not know by dropping the
# association, which looks the same as a timeout. Say so, because the fix is on the PACS.
AE_NOT_ALLOWED_HINT = (
    "A PACS that does not recognise this workstation's AE Title can also cause this by dropping the connection: "
    "check that the calling AE Title and address are registered on the PACS (Orthanc: DicomModalities)."
)

# What Auto learned about a remote, so a PACS without C-GET is not probed again for every selection.
DETECT_TTL_SECONDS = 600.0
_detected: dict[tuple[str, int, str], tuple[str, float]] = {}
_detected_lock = threading.Lock()


def _key(remote: RemoteNode) -> tuple[str, int, str]:
    return (remote.connect_host, remote.port, remote.ae_title)


def detected_method(remote: RemoteNode) -> str:
    """The method Auto last found working for this remote ("" when unknown or stale)."""
    with _detected_lock:
        found = _detected.get(_key(remote))
        if found and time.monotonic() - found[1] < DETECT_TTL_SECONDS:
            return found[0]
        _detected.pop(_key(remote), None)
    return ""


def _remember(remote: RemoteNode, method: str) -> None:
    with _detected_lock:
        _detected[_key(remote)] = (method, time.monotonic())


def forget_detected(remote: RemoteNode | None = None) -> None:
    """Drop what Auto learned (for one remote, or all), for example after its settings change."""
    with _detected_lock:
        if remote is None:
            _detected.clear()
        else:
            _detected.pop(_key(remote), None)


def remote_method(remote: RemoteNode) -> str:
    value = str(getattr(remote, "retrieve_method", AUTO) or AUTO)
    return value if value in METHODS else AUTO


def retrieve_gate(remote: RemoteNode, storage_gate_message: str | None) -> tuple[str | None, bool]:
    """Turn the local Storage SCP check into (blocked message, whether C-MOVE can be used).

    Only C-MOVE needs the local Storage SCP. C-GET only: never blocked. Auto: blocked never, but
    it will not fall back to C-MOVE while the Storage SCP is down. C-MOVE only: blocked with the
    usual explanation.
    """
    move_ready = storage_gate_message is None
    if remote_method(remote) == C_MOVE and not move_ready:
        return storage_gate_message, False
    return None, move_ready


def method_plan(remote: RemoteNode, move_ready: bool = True) -> list[str]:
    """The methods to try, in order, for this remote."""
    chosen = remote_method(remote)
    if chosen == WADO:
        return [WADO]
    if chosen == C_GET:
        return [C_GET]
    if chosen == C_MOVE:
        return [C_MOVE]
    order = [C_GET, C_MOVE]
    if detected_method(remote) == C_MOVE:
        order = [C_MOVE, C_GET]
    return [method for method in order if method == C_GET or move_ready]


def status_message(method: str, code: int) -> str:
    label = METHOD_LABELS.get(method, method)
    hint = STATUS_HINTS.get(code)
    text = f"{label} status 0x{code:04X}"
    return f"{text}. {hint}" if hint else text


def status_summary(status: Any, identifier: Any) -> dict[str, Any]:
    """The numbers a C-GET/C-MOVE response carries: its status and the sub-operation counts."""
    summary: dict[str, Any] = {"status": f"0x{int(status.Status):04X}"}
    for key, keyword in (
        ("completed", "NumberOfCompletedSuboperations"),
        ("failed", "NumberOfFailedSuboperations"),
        ("warning", "NumberOfWarningSuboperations"),
        ("remaining", "NumberOfRemainingSuboperations"),
    ):
        value = getattr(status, keyword, None)
        if value is not None:
            summary[key] = int(value)
    failed = getattr(identifier, "FailedSOPInstanceUIDList", None) if identifier is not None else None
    if failed:
        values = failed.split("\\") if isinstance(failed, str) else [str(uid) for uid in failed]
        summary["failed_uids"] = [value for value in values if value][:20]
    return summary


@dataclass
class Fetch:
    """The outcome of one retrieve request."""

    got: int = 0
    error: str = ""
    method: str = ""  # the method that delivered (or last tried)
    lost: bool = False  # the association went away without an answer
    open_failed: bool = False  # no association could be set up at all
    fatal: bool = False  # retrying other selections is pointless (unknown C-MOVE destination)
    summary: dict[str, Any] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)  # for example "C-GET failed (...), used C-MOVE"


def _on_get_store(event) -> int:
    """Receive one image sent back on the C-GET association."""
    try:
        dataset = event.dataset
        dataset.file_meta = event.file_meta
        STORAGE_INBOX.add(dataset)
        return 0x0000
    except Exception:  # noqa: BLE001
        return 0xC211


def _release(assoc: Any) -> None:
    if assoc is not None and getattr(assoc, "is_established", False):
        try:
            assoc.release()
        except Exception:  # noqa: BLE001
            try:
                assoc.abort()
            except Exception:  # noqa: BLE001
                pass


def _abort(assoc: Any) -> None:
    if assoc is not None and getattr(assoc, "is_established", False):
        try:
            assoc.abort()
        except Exception:  # noqa: BLE001
            pass


class Retriever:
    """Retrieves selections from one remote into ``STORAGE_INBOX`` and reuses its association.

    The caller brackets a run with ``STORAGE_INBOX.begin()`` / ``finish()`` as before. ``fetch``
    sends one identifier (a Study, Series or Image level C-GET/C-MOVE) and reports how many
    objects arrived. In Auto mode a method that delivers nothing is replaced by the other one, and
    the choice is kept for the following selections.
    """

    def __init__(
        self,
        local: LocalAE,
        remote: RemoteNode,
        dest_ae: str,
        *,
        move_ready: bool = True,
        reuse_association: bool = True,
    ) -> None:
        self.reuse_association = reuse_association  # False: one request per association (Vue allows one move)
        self.local = local
        self.remote = remote
        self.dest_ae = dest_ae
        self.move_ready = move_ready
        self.contexts: list[dict[str, Any]] = []
        self._assoc: Any = None
        self._assoc_method = ""
        self._plan = method_plan(remote, move_ready)
        self.used: list[str] = []
        self._announced = False

    @property
    def plan(self) -> list[str]:
        return list(self._plan)

    # -- association handling -------------------------------------------------------------

    def _open(self, method: str) -> tuple[Any, str | None]:
        if method == C_GET:
            _ae, assoc = associate_get(self.local, self.remote, _on_get_store)
            syntax, extra = "Study Root Query/Retrieve GET", "The remote must support C-GET."
            wanted = str(StudyRootQueryRetrieveInformationModelGet)
        else:
            _ae, assoc = associate(self.local, self.remote, [StudyRootQueryRetrieveInformationModelMove])
            syntax = "Study Root Query/Retrieve MOVE"
            extra = "The remote must accept C-MOVE and know this AE as a destination."
            wanted = ""
        rows = context_rows(assoc)
        if not self.contexts:
            self.contexts = rows
        rejected = rejected_sop_message(rows, syntax, extra)
        if not getattr(assoc, "is_established", False):
            return None, rejected or reject_reason(assoc)
        accepted = [str(getattr(c, "abstract_syntax", "")) for c in (assoc.accepted_contexts or [])]
        if not accepted or (wanted and wanted not in accepted):
            _release(assoc)
            return None, f"The peer did not accept {syntax}."
        return assoc, None

    def _ensure(self, method: str) -> tuple[Any, str | None]:
        if self._assoc is not None and self._assoc_method == method and getattr(self._assoc, "is_established", False):
            return self._assoc, None
        self.close()
        assoc, error = self._open(method)
        if assoc is not None:
            self._assoc, self._assoc_method = assoc, method
        return assoc, error

    def _drop(self, *, abort: bool) -> None:
        if abort:
            _abort(self._assoc)
        self._assoc, self._assoc_method = None, ""

    def close(self) -> None:
        _release(self._assoc)
        self._assoc, self._assoc_method = None, ""

    def abort(self) -> None:
        _abort(self._assoc)
        self._assoc, self._assoc_method = None, ""

    # -- one request ----------------------------------------------------------------------

    def _send(self, method: str, identifier: Dataset) -> Fetch:
        assoc = self._assoc
        before = STORAGE_INBOX.count()
        result = Fetch(method=method)
        try:
            if method == C_GET:
                responses = assoc.send_c_get(identifier, StudyRootQueryRetrieveInformationModelGet)
            else:
                responses = assoc.send_c_move(identifier, self.dest_ae, StudyRootQueryRetrieveInformationModelMove)
            label = METHOD_LABELS[method]
            for status, response_identifier in responses:
                if not status:
                    result.error = f"No {label} response (timeout, abort, or invalid PDU). {AE_NOT_ALLOWED_HINT}"
                    result.lost = True
                    break
                code = int(status.Status)
                result.summary = status_summary(status, response_identifier)
                if code in PENDING:
                    continue
                if code != 0x0000:
                    result.error = status_message(method, code)
                    if code == 0xA801:
                        result.error += (
                            f" Destination AE Title is {self.dest_ae}: register it on the PACS with this "
                            "workstation's host and listen port, or switch this remote to C-GET."
                        )
                        result.fatal = True
                break
        except Exception as exc:  # noqa: BLE001 — a dropped association must not crash the request
            result.error = f"{type(exc).__name__}: {exc}"
            result.lost = True
        # Let the last C-STORE land in the inbox before counting.
        if method == C_MOVE:
            time.sleep(0.02)
        result.got = STORAGE_INBOX.count() - before
        return result

    def _wado(self, identifier: Dataset) -> Fetch:
        """WADO-RS: the instances of the identifier's study, series or instance, read as they stream in."""
        result = Fetch(method=WADO)
        remote = self.remote
        path = f"/studies/{identifier.StudyInstanceUID}" if "StudyInstanceUID" in identifier else ""
        if not path:
            result.error = "No Study Instance UID to retrieve."
            return result
        if "SeriesInstanceUID" in identifier and str(identifier.SeriesInstanceUID):
            path += f"/series/{identifier.SeriesInstanceUID}"
            if "SOPInstanceUID" in identifier and str(identifier.SOPInstanceUID):
                path += f"/instances/{identifier.SOPInstanceUID}"
        timeout = float(self.local.timeout_seconds or 30)
        # Uncompressed first, which every tool here can read; a server that cannot transcode gets "as stored".
        # With HTJ2K on, HTJ2K lossless is asked for before that (smaller, same quality); a 406 moves to the next.
        syntaxes: tuple[str, ...] = ("1.2.840.10008.1.2.1", "*")
        if getattr(self.local, "htj2k", False):
            syntaxes = ("1.2.840.10008.1.2.4.201", "1.2.840.10008.1.2.4.202") + syntaxes
        for syntax in syntaxes:
            accept = f'multipart/related; type="application/dicom"; transfer-syntax={syntax}'
            response, reply = open_stream(
                remote.dicomweb_url + path, headers={**node_headers(remote), "Accept": accept}, timeout=timeout,
                verify_tls=remote.dicomweb_verify_tls,
            )
            if response is None and reply.status == 406 and syntax != "*":
                continue
            break
        if response is None:
            if reply.error:
                result.error, result.open_failed = reply.error, True
            elif reply.status in (401, 403):
                result.error = f"HTTP {reply.status}: the DICOMweb server wants authentication (set the Authorization on the node) or refuses it"
                result.fatal = True
            elif reply.status in (204, 404):
                result.error = f"HTTP {reply.status}: the DICOMweb server has nothing for that selection"
            else:
                result.error = f"WADO-RS status HTTP {reply.status}"
            return result
        try:
            for headers, body in multipart_parts(response, reply.headers.get("content-type", "")):
                if not body:
                    continue
                try:
                    dataset = dcmread(io.BytesIO(body), force=True)
                except Exception:  # noqa: BLE001
                    result.error = "A part of the answer was not a DICOM file."
                    continue
                if "SOPInstanceUID" not in dataset:
                    result.error = "A part of the answer was not a DICOM file."
                    continue
                STORAGE_INBOX.add(dataset)
                result.got += 1
        except Exception as exc:  # noqa: BLE001 — a dropped connection must not crash the request
            result.error = f"{type(exc).__name__}: {exc}"
            result.lost = True
        finally:
            try:
                response.close()
            except Exception:  # noqa: BLE001
                pass
        if not result.got and not result.error:
            result.error = "The DICOMweb server answered but sent no instances."
        return result

    def _run(self, method: str, identifier: Dataset) -> Fetch:
        if method == WADO:
            return self._wado(identifier)
        result = Fetch(method=method)
        for attempt in (1, 2):
            assoc, open_error = self._ensure(method)
            if assoc is None:
                return Fetch(method=method, error=open_error or "Could not connect to the PACS.", open_failed=True)
            result = self._send(method, identifier)
            dropped = result.lost or not getattr(assoc, "is_established", False)
            if dropped:
                self._drop(abort=result.lost)
            if result.got == 0 and dropped and attempt == 1:
                continue  # the PACS closed the association: once more on a new one
            break
        return result

    def fetch(self, identifier: Dataset) -> Fetch:
        """Retrieve one selection with the first method of the plan that delivers."""
        notes: list[str] = []
        result = Fetch()
        name = f"{self.remote.name} ({self.remote.ae_title} {self.remote.endpoint})"
        if not self._announced:
            self._announced = True
            order = " then ".join(METHOD_LABELS[m] for m in self._plan)
            log.info(
                "Retrieve from %s: setting %s, will try %s%s",
                name, METHOD_LABELS[remote_method(self.remote)], order,
                "" if self.move_ready or remote_method(self.remote) != AUTO else " (C-MOVE not available: Accept C-STORE is off or the Storage SCP is not listening)",
            )
        for position, method in enumerate(self._plan):
            result = self._run(method, identifier)
            failed = result.got == 0 and (result.error or result.open_failed)
            if not failed:
                if result.got > 0:
                    log.info("Retrieve from %s: %d object(s) received with %s", name, result.got, METHOD_LABELS[method])
                    self.used.append(method)
                    if remote_method(self.remote) == AUTO:
                        _remember(self.remote, method)
                    # Keep using what worked for the following selections.
                    self._plan = [method] + [m for m in self._plan if m != method]
                break
            if position + 1 < len(self._plan):
                following = METHOD_LABELS[self._plan[position + 1]]
                notes.append(f"{METHOD_LABELS[method]} did not work ({_short(result.error)}); fell back to {following}")
                log.warning(
                    "Retrieve from %s: %s did not work (%s); falling back to %s",
                    name, METHOD_LABELS[method], _short(result.error, 300), following,
                )
                self.close()
            else:
                log.warning("Retrieve from %s: %s failed (%s)", name, METHOD_LABELS[method], _short(result.error, 300))
        result.notes = notes
        if not self.reuse_association:
            self.close()
        return result


def _short(text: str, limit: int = 140) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def method_note(retriever: Retriever) -> str:
    """One line for a result: which method delivered ("Retrieved with C-GET")."""
    used = sorted(set(retriever.used), key=lambda m: retriever.used.index(m))
    if not used:
        return ""
    return "Retrieved with " + " and ".join(METHOD_LABELS[m] for m in used)
