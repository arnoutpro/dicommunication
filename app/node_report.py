"""A plain-text report of a node test, to attach to a ticket or send to a vendor.

It holds what the test found and the node's connection settings, nothing else: no patient data, no stored credentials
(the DICOMweb Authorization and the TLS file paths are left out) and no log. Reports are kept in memory for a short
while so the download link serves what the server produced, not text the browser sends back.
"""

from __future__ import annotations

import re
import secrets
import textwrap
import threading
from collections import OrderedDict
from datetime import datetime, timezone

from app import __version__
from app.models import LocalAE, RemoteNode
from app.node_test import NodeTestResult

_LABEL = {"ok": "OK  ", "warn": "WARN", "fail": "FAIL", "info": "INFO"}
KEEP = 20


def _wrap(text: str, indent: str = "      ") -> str:
    return textwrap.fill(" ".join(text.split()), width=96, initial_indent=indent, subsequent_indent=indent)


def build_report(node: RemoteNode, local: LocalAE, outcome: NodeTestResult, when: datetime | None = None) -> str:
    when = when or datetime.now(timezone.utc)
    lines = [
        "Dicommunication node test report",
        "================================",
        f"Created:      {when.strftime('%Y-%m-%d %H:%M:%S')} UTC",
        f"Application:  Dicommunication {__version__}",
        f"Calling AE:   {local.ae_title}",
        "",
        "Node",
        "----",
        f"Name:         {node.name}",
        f"AE Title:     {node.ae_title}",
        f"Address:      {node.endpoint}",
        f"Type:         {node.kind_label}",
        f"DICOM TLS:    " + (
            "on" + ("" if node.tls_verify else ", certificate not verified") + ("" if node.tls_check_hostname else ", host name not checked")
            + (", client certificate" if node.tls_client_cert else "")
            if node.tls else "off"
        ),
    ]
    if node.dicomweb_url:
        lines.append(f"DICOMweb URL: {node.dicomweb_url}")
        lines.append(f"DICOMweb use: query {node.query_method}, retrieve {node.retrieve_method}, store {node.store_method}")
    lines += ["", f"Result: {'REACHABLE' if outcome.ok else 'FAILED'} ({outcome.duration_ms} ms)", ""]
    if outcome.conclusion:
        lines += [_wrap(outcome.conclusion, ""), ""]
    lines += ["Checks", "------"]
    for check in outcome.checks:
        lines.append(f"[{_LABEL.get(check.status, check.status.upper()):4}] {check.name}")
        lines.append(_wrap(check.message))
    lines += [
        "",
        "Nothing was stored or retrieved. The C-MOVE destination check asks for a study that does not exist, so no",
        "patient data is involved.",
        "",
    ]
    return "\n".join(lines)


def report_filename(node: RemoteNode, when: datetime | None = None) -> str:
    when = when or datetime.now(timezone.utc)
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", node.name).strip("-")[:40] or "node"
    return f"node-test-{name}-{when.strftime('%Y%m%d-%H%M')}.txt"


class ReportStore:
    """The last few reports, by a random token."""

    def __init__(self) -> None:
        self._items: OrderedDict[str, tuple[str, str]] = OrderedDict()
        self._lock = threading.Lock()

    def add(self, filename: str, text: str) -> str:
        token = secrets.token_urlsafe(9)
        with self._lock:
            self._items[token] = (filename, text)
            while len(self._items) > KEEP:
                self._items.popitem(last=False)
        return token

    def get(self, token: str) -> tuple[str, str] | None:
        with self._lock:
            return self._items.get(token)
