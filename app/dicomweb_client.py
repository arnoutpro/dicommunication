"""A small DICOMweb HTTP client shared by the DICOMweb checks and the per-node QIDO-RS / WADO-RS / STOW-RS methods.

Plain urllib, so there is nothing to install. Redirects are not followed: the Authorization header must
never go to a host the person did not name. A node's Authorization value is only ever sent to that node's URL.
"""

from __future__ import annotations

import io
import json
import re
import socket
import ssl
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Iterator

from app.ca_roots import web_context
from app.models import RemoteNode

DICOM_JSON = "application/dicom+json"
MAX_BODY = 1024 * 1024  # a response is read up to this much unless the caller says otherwise


def elapsed_ms(started: float) -> float:
    return round((time.perf_counter() - started) * 1000, 1)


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


def request(
    url: str, *, method: str = "GET", headers: dict[str, str], timeout: float, verify_tls: bool,
    data: bytes | None = None, cap: int = MAX_BODY,
) -> Reply:
    started = time.perf_counter()
    context = web_context()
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
        reply.error = why(exc.reason)
    except (OSError, ValueError) as exc:
        reply.error = why(exc)
    if len(reply.body) > cap:
        reply.body, reply.truncated = reply.body[:cap], True
    reply.ms = elapsed_ms(started)
    return reply


def why(reason: Any) -> str:
    if isinstance(reason, ssl.SSLCertVerificationError):
        return f"the certificate is not trusted ({reason.verify_message}); untick Verify certificate to test anyway"
    if isinstance(reason, ssl.SSLError):
        return f"TLS error: {reason}"
    if isinstance(reason, socket.timeout) or isinstance(reason, TimeoutError):
        return "timed out"
    return str(reason) or type(reason).__name__


def first(payload: Any, tag: str) -> str:
    """Value of attribute ``tag`` in the first object of a DICOM JSON list, or ""."""
    try:
        return str(payload[0][tag]["Value"][0])
    except (KeyError, IndexError, TypeError):
        return ""




def node_headers(remote: RemoteNode) -> dict[str, str]:
    headers = {"User-Agent": "Dicommunication"}
    if remote.dicomweb_authorization:
        headers["Authorization"] = remote.dicomweb_authorization
    return headers


def _opener(verify_tls: bool):
    context = web_context()
    if not verify_tls:
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
    return urllib.request.build_opener(_NoRedirect, urllib.request.HTTPSHandler(context=context))


def open_stream(url: str, *, headers: dict[str, str], timeout: float, verify_tls: bool) -> tuple[Any, Reply]:
    """Open a GET and leave the body unread. Returns (response, reply); response is None when there is no
    usable answer, and ``reply`` then holds the status, headers (and the start of the body) or the error."""
    started = time.perf_counter()
    reply = Reply()
    try:
        response = _opener(verify_tls).open(urllib.request.Request(url, headers=headers, method="GET"), timeout=timeout)
        reply.status = response.status
        reply.headers = {k.lower(): v for k, v in response.headers.items()}
        reply.ms = elapsed_ms(started)
        return response, reply
    except urllib.error.HTTPError as exc:
        reply.status = exc.code
        reply.headers = {k.lower(): v for k, v in exc.headers.items()}
        try:
            reply.body = exc.read(4096)
        except Exception:  # noqa: BLE001
            reply.body = b""
    except urllib.error.URLError as exc:
        reply.error = why(exc.reason)
    except (OSError, ValueError) as exc:
        reply.error = why(exc)
    reply.ms = elapsed_ms(started)
    return None, reply


def multipart_parts(response: Any, content_type: str, chunk: int = 1024 * 1024) -> Iterator[tuple[dict[str, str], bytes]]:
    """The parts of a multipart/related response as (headers, body), read as they arrive.

    A server may also answer with the object itself (``application/dicom``, no multipart): that is one part."""
    found = re.search(r'boundary="?([^";]+)"?', content_type, re.I)
    if not found:
        yield {"content-type": content_type.split(";")[0].strip()}, response.read()
        return
    delimiter = b"\r\n--" + found.group(1).encode()
    buffer = bytearray(b"\r\n")  # the first boundary has no CRLF before it
    scanned = 0
    first_delimiter = True
    done = False
    while not done:
        more = response.read(chunk)
        if more:
            buffer += more
        at = buffer.find(delimiter, scanned)
        while at != -1:
            segment = bytes(buffer[:at])
            del buffer[: at + len(delimiter)]
            scanned = 0
            if not first_delimiter:
                head, _sep, body = segment.partition(b"\r\n\r\n")
                headers = {}
                for line in head.split(b"\r\n"):
                    name, _colon, value = line.partition(b":")
                    if value:
                        headers[name.decode("latin-1").strip().lower()] = value.decode("latin-1").strip()
                yield headers, body
            first_delimiter = False
            if buffer[:2] == b"--":
                return
            at = buffer.find(delimiter, scanned)
        scanned = max(0, len(buffer) - len(delimiter))
        if not more:
            done = True
