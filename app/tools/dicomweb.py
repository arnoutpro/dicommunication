"""DICOMweb checks: is the endpoint up, does it speak QIDO-RS and WADO-RS, and (opt-in) STOW-RS.

Read-only unless "Store a test instance" is ticked. The checks walk down from
the first study the server lists: QIDO-RS studies, series and instances, then
WADO-RS metadata and a retrieve of one instance (only the start of it is read).
STOW-RS stores one throwaway Secondary Capture (patient ARNPRO^TESTBENCH, the
same as the C-STORE test) and looks it up again with QIDO-RS. DICOMweb has no
standard delete, so that instance stays on the server.

Plain urllib, so there is nothing new to install. Redirects are not followed:
the Authorization header must never go to a host the person did not name. The
Authorization value is used for this run only; it is not saved, not put in the
result and not shown. Patient data the server returns is never put in the
result either: only counts and whether the right attributes were there.
"""

from __future__ import annotations

import io
import json
import socket
import ssl
import time
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlsplit

from pydicom import dcmwrite
from pydicom.uid import ExplicitVRLittleEndian

from app.models import LocalAE, RemoteNode, ToolResult, ToolStep
from app.tools.base import BaseTool, elapsed_ms
from app.tools.registry import register
from app.tools.store import build_test_instance

DICOM_JSON = "application/dicom+json"
MAX_BODY = 1024 * 1024  # a response is read up to this much
MAX_INSTANCE_PEEK = 256 * 1024
TAG_STUDY, TAG_SERIES, TAG_SOP_INSTANCE, TAG_SOP_CLASS = "0020000D", "0020000E", "00080018", "00080016"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:  # noqa: D401
        return None


@dataclass
class Reply:
    status: int = 0
    headers: dict[str, str] = field(default_factory=dict)
    body: bytes = b""
    error: str = ""
    ms: float = 0.0
    truncated: bool = False

    @property
    def content_type(self) -> str:
        return self.headers.get("content-type", "").lower()

    def json(self) -> Any:
        return json.loads(self.body.decode("utf-8", "replace"))


def _request(
    url: str, *, method: str = "GET", headers: dict[str, str], timeout: float, verify_tls: bool,
    data: bytes | None = None, cap: int = MAX_BODY,
) -> Reply:
    started = time.perf_counter()
    context = ssl.create_default_context()
    if not verify_tls:
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
    opener = urllib.request.build_opener(_NoRedirect, urllib.request.HTTPSHandler(context=context))
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    reply = Reply()
    try:
        with opener.open(req, timeout=timeout) as response:
            reply.status = response.status
            reply.headers = {k.lower(): v for k, v in response.headers.items()}
            reply.body = response.read(cap + 1)
    except urllib.error.HTTPError as exc:
        reply.status = exc.code
        reply.headers = {k.lower(): v for k, v in exc.headers.items()}
        try:
            reply.body = exc.read(cap + 1)
        except Exception:  # noqa: BLE001
            reply.body = b""
    except urllib.error.URLError as exc:
        reply.error = _why(exc.reason)
    except (OSError, ValueError) as exc:
        reply.error = _why(exc)
    if len(reply.body) > cap:
        reply.body, reply.truncated = reply.body[:cap], True
    reply.ms = elapsed_ms(started)
    return reply


def _why(reason: Any) -> str:
    if isinstance(reason, ssl.SSLCertVerificationError):
        return f"the certificate is not trusted ({reason.verify_message}); untick Verify certificate to test anyway"
    if isinstance(reason, ssl.SSLError):
        return f"TLS error: {reason}"
    if isinstance(reason, socket.timeout) or isinstance(reason, TimeoutError):
        return "timed out"
    return str(reason) or type(reason).__name__


def _first(payload: Any, tag: str) -> str:
    """Value of attribute ``tag`` in the first object of a DICOM JSON list, or ""."""
    try:
        return str(payload[0][tag]["Value"][0])
    except (KeyError, IndexError, TypeError):
        return ""


def _certificate_step(host: str, port: int, timeout: float, verify_tls: bool) -> ToolStep:
    started = time.perf_counter()
    try:
        from cryptography import x509

        context = ssl.create_default_context()
        if not verify_tls:
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
        with socket.create_connection((host, port), timeout=timeout) as raw:
            with context.wrap_socket(raw, server_hostname=host) as tls:
                der = tls.getpeercert(binary_form=True)
        cert = x509.load_der_x509_certificate(der)
        expires = cert.not_valid_after_utc if hasattr(cert, "not_valid_after_utc") else cert.not_valid_after.replace(tzinfo=timezone.utc)
        days = (expires - datetime.now(timezone.utc)).days
        if days < 0:
            return ToolStep(name="Certificate", ok=False, message=f"The certificate expired {-days} day(s) ago ({expires.date()}).", duration_ms=elapsed_ms(started))
        note = " Renew it soon." if days < 14 else ""
        return ToolStep(name="Certificate", ok=True, message=f"Valid until {expires.date()} ({days} day(s) left).{note}", duration_ms=elapsed_ms(started))
    except ssl.SSLCertVerificationError as exc:
        return ToolStep(name="Certificate", ok=False, message=_why(exc), duration_ms=elapsed_ms(started))
    except Exception as exc:  # noqa: BLE001
        return ToolStep(name="Certificate", ok=False, message=f"Could not read the certificate: {_why(exc)}", duration_ms=elapsed_ms(started))


def _stow_body(payload: bytes, boundary: str) -> bytes:
    return (
        f"--{boundary}\r\nContent-Type: application/dicom\r\n\r\n".encode() + payload + f"\r\n--{boundary}--\r\n".encode()
    )


def _test_instance_bytes() -> tuple[bytes, str, str]:
    ds = build_test_instance()
    ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    buffer = io.BytesIO()
    dcmwrite(buffer, ds, enforce_file_format=True)
    return buffer.getvalue(), str(ds.StudyInstanceUID), str(ds.SOPInstanceUID)


class DicomWebTool(BaseTool):
    id = "dicomweb"
    name = "DICOMweb checks"
    description = (
        "Check a DICOMweb endpoint: reachability and certificate, QIDO-RS (studies, series, instances), "
        "WADO-RS (metadata and one instance) and, only if you tick it, STOW-RS with a test instance. "
        "Nothing the server returns about a patient is shown or kept."
    )
    category = "dicomweb"
    requires_remote = False
    template = "dicomweb.html"

    def run(self, local: LocalAE, remote: RemoteNode | None, options: dict[str, Any] | None = None) -> ToolResult:
        options = options or {}
        started = time.perf_counter()

        def fail(message: str) -> ToolResult:
            return ToolResult(tool_id=self.id, tool_name=self.name, ok=False, summary=message)

        raw = str(options.get("base_url") or "").strip()
        parts = urlsplit(raw)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            return fail("Enter the DICOMweb base URL, starting with http:// or https://.")
        if parts.username or parts.password:
            return fail("Do not put a user name or password in the URL; use the Authorization field.")
        if parts.query or parts.fragment:
            return fail("The base URL has no query string (for example https://pacs.example.org/dicom-web).")
        base = raw.rstrip("/")
        port = parts.port or (443 if parts.scheme == "https" else 80)
        shown = f"{parts.hostname}:{port}{parts.path.rstrip('/')}"
        verify_tls = bool(options.get("verify_tls", True))
        timeout = float(local.timeout_seconds or 30)
        headers = {"User-Agent": "Dicommunication"}
        auth = str(options.get("authorization") or "").strip()
        if auth:
            if "\n" in auth or "\r" in auth:
                return fail("The Authorization value must be one line.")
            headers["Authorization"] = auth

        def get(path: str, accept: str, cap: int = MAX_BODY) -> Reply:
            return _request(base + path, headers={**headers, "Accept": accept}, timeout=timeout, verify_tls=verify_tls, cap=cap)

        steps: list[ToolStep] = []

        def add(name: str, ok: bool, message: str, reply: Reply | None = None) -> bool:
            steps.append(ToolStep(name=name, ok=ok, message=message, duration_ms=reply.ms if reply else None))
            return ok

        def skipped(name: str, why: str) -> None:
            steps.append(ToolStep(name=name, ok=True, message=f"Skipped: {why}."))

        def problem(reply: Reply, expected: str) -> str:
            if reply.error:
                return reply.error
            if reply.status in (401, 403):
                return f"HTTP {reply.status}: the server wants authentication (fill in Authorization) or refuses this account"
            if 300 <= reply.status < 400:
                where = reply.headers.get("location", "")
                return f"HTTP {reply.status}: redirected{' to ' + urlsplit(where).netloc if where else ''}; use the final URL as the base URL"
            return f"HTTP {reply.status}, expected {expected}"

        # 1. The server answers at all (any HTTP answer counts), and the certificate.
        root = get("", "*/*", cap=4096)
        if not add("Connect", bool(root.status), (
            f"{shown} answered HTTP {root.status}" + (f" ({root.headers['server']})" if root.headers.get("server") else "")
            if root.status else f"No answer from {shown}: {root.error}"
        ), root):
            return self._done(steps, shown, started, remote_name=parts.hostname)
        if parts.scheme == "https":
            steps.append(_certificate_step(parts.hostname, port, timeout, verify_tls))

        # 2. QIDO-RS, down from the first study.
        studies = get("/studies?limit=1", DICOM_JSON)
        study = series = instance = ""
        if studies.status == 204 or (studies.status == 200 and studies.body.strip() in (b"", b"[]")):
            add("QIDO-RS studies", True, "The server answers and has no studies to look at.", studies)
        elif studies.status == 200:
            try:
                payload = studies.json()
                study = _first(payload, TAG_STUDY)
                note = "" if DICOM_JSON in studies.content_type else f" It answered {studies.content_type or 'without a content type'} instead of {DICOM_JSON}."
                add("QIDO-RS studies", bool(study),
                    ("Lists studies, with Study Instance UID." + note) if study else "The answer has no Study Instance UID (0020,000D).", studies)
            except ValueError:
                add("QIDO-RS studies", False, "HTTP 200, but the answer is not JSON.", studies)
        else:
            add("QIDO-RS studies", False, problem(studies, "200 or 204"), studies)
        if not study:
            for name in ("QIDO-RS series", "QIDO-RS instances", "WADO-RS metadata", "WADO-RS instance"):
                skipped(name, "no study to look at")
        else:
            reply = get(f"/studies/{study}/series?limit=1", DICOM_JSON)
            if reply.status == 200:
                try:
                    series = _first(reply.json(), TAG_SERIES)
                except ValueError:
                    series = ""
            add("QIDO-RS series", bool(series), "Lists the series of a study." if series else problem(reply, "200 with a Series Instance UID"), reply)
            if series:
                reply = get(f"/studies/{study}/series/{series}/instances?limit=1", DICOM_JSON)
                sop_class = ""
                if reply.status == 200:
                    try:
                        payload = reply.json()
                        instance, sop_class = _first(payload, TAG_SOP_INSTANCE), _first(payload, TAG_SOP_CLASS)
                    except ValueError:
                        instance = ""
                add("QIDO-RS instances", bool(instance),
                    "Lists the instances of a series." if instance else problem(reply, "200 with a SOP Instance UID"), reply)
            else:
                skipped("QIDO-RS instances", "no series to look at")
            if instance:
                path = f"/studies/{study}/series/{series}/instances/{instance}"
                reply = get(path + "/metadata", DICOM_JSON)
                ok = False
                if reply.status == 200 and not reply.truncated:
                    try:
                        ok = _first(reply.json(), TAG_SOP_INSTANCE) == instance
                    except ValueError:
                        ok = False
                add("WADO-RS metadata", ok,
                    "Returns the metadata of an instance as DICOM JSON." if ok
                    else (problem(reply, "200") if reply.status != 200 or reply.error else "The metadata is not DICOM JSON for that instance (or is over 1 MB)."), reply)
                reply = get(path, 'multipart/related; type="application/dicom"; transfer-syntax=*', cap=MAX_INSTANCE_PEEK)
                body_start = reply.body.find(b"\r\n\r\n")
                is_dicom = reply.status == 200 and "multipart/related" in reply.content_type and body_start >= 0 and reply.body[body_start + 4 + 128: body_start + 4 + 132] == b"DICM"
                add("WADO-RS instance", is_dicom,
                    "Returns an instance as multipart/related DICOM (only its start was read)." if is_dicom
                    else (problem(reply, "200 multipart/related") if reply.status != 200 or reply.error else f"HTTP 200 ({reply.content_type or 'no content type'}) but not a DICOM file in multipart/related."), reply)
            else:
                skipped("WADO-RS metadata", "no instance to look at")
                skipped("WADO-RS instance", "no instance to look at")

        # 3. STOW-RS, only when asked: it writes to the server.
        if options.get("store_test"):
            payload, test_study, test_sop = _test_instance_bytes()
            boundary = uuid.uuid4().hex
            reply = _request(
                base + "/studies", method="POST", data=_stow_body(payload, boundary), timeout=timeout, verify_tls=verify_tls,
                headers={**headers, "Accept": DICOM_JSON, "Content-Type": f'multipart/related; type="application/dicom"; boundary={boundary}'},
            )
            stored = reply.status in (200, 202)
            if stored:
                try:
                    failed = (reply.json().get("00081198") or {}).get("Value") or []
                    if failed:
                        stored = False
                except (ValueError, AttributeError):
                    pass
            message = (
                ("Stored a test instance (patient ARNPRO^TESTBENCH)." + (" The server accepted it with warnings (HTTP 202)." if reply.status == 202 else "")
                 + " DICOMweb has no standard delete: it stays on the server.")
                if stored else (
                    "The server reported the test instance as failed (FailedSOPSequence)." if reply.status in (200, 202, 409)
                    else problem(reply, "200 or 202"))
            )
            add("STOW-RS", stored, message, reply)
            if stored:
                again = get(f"/studies?StudyInstanceUID={test_study}", DICOM_JSON)
                found = False
                if again.status == 200:
                    try:
                        found = _first(again.json(), TAG_STUDY) == test_study
                    except ValueError:
                        found = False
                add("STOW-RS read-back", found,
                    "QIDO-RS finds the test study just stored." if found else "The test study was accepted but QIDO-RS does not list it (it may still be queued).", again)
            else:
                skipped("STOW-RS read-back", "nothing was stored")
        else:
            skipped("STOW-RS", "not requested (it writes a test instance to the server)")

        return self._done(steps, shown, started, remote_name=parts.hostname)

    def _done(self, steps: list[ToolStep], shown: str, started: float, remote_name: str) -> ToolResult:
        failed = [step.name for step in steps if not step.ok]
        ran = [step for step in steps if not step.message.startswith("Skipped")]
        ok = not failed
        summary = (
            f"DICOMweb at {shown}: all {len(ran)} check(s) passed."
            if ok else f"DICOMweb at {shown}: {len(failed)} of {len(ran)} check(s) failed ({', '.join(failed)})."
        )
        return ToolResult(
            tool_id=self.id, tool_name=self.name, ok=ok, summary=summary, remote_name=remote_name,
            duration_ms=elapsed_ms(started), steps=steps,
        )


register(DicomWebTool())
