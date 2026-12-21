"""One audit entry for each run that moves, changes or exports patient data.

The request-level entry (``POST /tools/anonymize/run``) says that someone pressed
the button. This one says what the run was: which tool, against which node,
in which mode, how many items, whether it passed, and a short fingerprint of
the studies so two entries about the same studies can be matched. It never
holds a patient name, ID, accession number, study UID, series description or
the tool's summary text: only configured names, counts and a hash.
"""

from __future__ import annotations

import hashlib
from typing import Any

from fastapi import Request

from app.applog import log
from app.models import RemoteNode, ToolResult

# tool id -> the actions that count as a run (None: every call does).
RUN_ACTIONS: dict[str, set[str] | None] = {
    "anonymize": {"run"},
    "dicom-pixel-redact": {"run"},
    "dicom-image-edit": {"run"},
    "tag-editor": {"push", "seed_test"},
    "dicom-send": None,
    "send-image": None,
    "pdf-store": None,
    "dicomweb": {"store"},  # only the STOW-RS test instance writes; the read-only checks are not runs
}
_LABELS = {
    "anonymize": "Dicom Anonymizer",
    "dicom-pixel-redact": "Dicom Pixel Redact",
    "dicom-image-edit": "Dicom Image Edit",
    "tag-editor": "Tag Editor",
    "dicom-send": "Send DICOM",
    "send-image": "Send Image to PACS",
    "pdf-store": "PDF to DICOM",
    "dicomweb": "DICOMweb checks",
}


def is_run(tool_id: str, options: dict[str, Any] | None) -> bool:
    if tool_id not in RUN_ACTIONS:
        return False
    actions = RUN_ACTIONS[tool_id]
    return actions is None or str((options or {}).get("action") or "").strip() in actions


def _study_uids(options: dict[str, Any]) -> list[str]:
    uids = [str(uid) for uid in options.get("study_uids") or [] if uid]
    entities = options.get("entities_json") or options.get("entities") or []
    if isinstance(entities, list):
        uids += [str(item.get("study_uid")) for item in entities if isinstance(item, dict) and item.get("study_uid")]
    if options.get("study_uid"):
        uids.append(str(options["study_uid"]))
    return sorted(set(uids))


def studies_fingerprint(uids: list[str] | set[str]) -> str:
    """A short hash of a set of study UIDs, the same whatever the order, so entries about the same studies can be matched."""
    return hashlib.sha256("\n".join(sorted(set(uids))).encode()).hexdigest()[:12]


def actor_from_request(request: Request, trigger: str = "manual") -> dict[str, str]:
    """Who pressed the button, for the audit entry of a run that finishes after the request has."""
    user = getattr(request.state, "user", None)
    return {
        "user": user.username if user else "(no login)",
        "role": user.role if user else "",
        "ip": request.client.host if request.client else "",
        "method": request.method,
        "path": request.url.path,
        "trigger": trigger,
    }


# tool id -> the DICOMweb methods that tool can use ("query" QIDO-RS, "retrieve" WADO-RS, "store" STOW-RS). A tool
# not listed here (PDF to DICOM) is DIMSE only.
_WEB_STEPS: dict[str, tuple[str, ...]] = {
    "anonymize": ("query", "retrieve"),
    "dicom-pixel-redact": ("query", "retrieve", "store"),
    "dicom-image-edit": ("query", "retrieve", "store"),
    "tag-editor": ("query", "retrieve", "store"),
    "dicom-send": ("store",),
    "send-image": ("store",),
    "dicomweb": ("store",),
}


def transport(tool_id: str, remote: RemoteNode | None, destination: RemoteNode | None) -> str:
    """``dimse`` or the DICOMweb methods (``qido-rs,wado-rs,stow-rs``) this run used, from how the nodes are set up.
    Empty for a tool that only speaks DIMSE. Only the method names are recorded, never a URL or the Authorization."""
    steps = _WEB_STEPS.get(tool_id)
    if steps is None:
        return ""
    used: list[str] = []
    if remote is not None and remote.dicomweb_url:
        if "query" in steps and remote.query_method == "qido-rs":
            used.append("qido-rs")
        if "retrieve" in steps and remote.retrieve_method == "wado-rs":
            used.append("wado-rs")
    target = destination if destination is not None else remote
    if "store" in steps and target is not None and target.dicomweb_url and target.store_method == "stow-rs":
        used.append("stow-rs")
    return ",".join(used) or "dimse"


def describe_run(tool_id: str, options: dict[str, Any] | None, result: ToolResult, remote: RemoteNode | None) -> tuple[str, str]:
    """(action, detail) for the audit entry. Detail is limited to what the module docstring allows."""
    options = options or {}
    parts = [f"node={remote.name if remote else (result.remote_name or 'local')}"]
    for key in ("mode", "level", "uid_mode", "archive", "layout", "ops"):
        value = str(options.get(key) or "").strip()
        if value:
            parts.append(f"{key}={value[:20]}")
    destination = None
    if options.get("destination_remote_id") and options.get("_remotes"):
        destination = options["_remotes"].get(str(options["destination_remote_id"]))
        if destination is not None and (remote is None or destination.id != remote.id):
            parts.append(f"to={destination.name}")
        else:
            destination = None
    via = transport(tool_id, remote, destination)
    if via:
        parts.append(f"via={via}")
    if options.get("output_dir"):
        parts.append(f"folder={str(options['output_dir']).strip()[:80]}")
    uids = _study_uids(options)
    if uids:
        parts.append(f"studies={len(uids)} id={studies_fingerprint(uids)}")
    records = result.records or []
    if records:
        items = sum(int(record.get("instances", 1) or 1) for record in records)
        failed = sum(1 for record in records if str(record.get("status", "")).lower() == "failed")
        parts.append(f"items={items} failed={failed}")
    failing = [step.name for step in result.steps if not step.ok]
    parts.append("result=pass" if result.ok else "result=fail" + (f" ({','.join(failing)[:60]})" if failing else ""))
    return f"Run {_LABELS.get(tool_id, tool_id)}", " · ".join(parts)


def audit_run(request: Request, tool_id: str, options: dict[str, Any] | None, result: ToolResult, remote: RemoteNode | None) -> None:
    """Record the run. A failure to write the log is logged, not raised: the run already happened."""
    if not is_run(tool_id, options):
        return
    audit = getattr(request.app.state, "audit", None)
    if audit is None:
        return
    try:
        user = getattr(request.state, "user", None)
        action, detail = describe_run(tool_id, options, result, remote)
        audit.record(
            user=user.username if user else "(no login)",
            role=user.role if user else "",
            ip=request.client.host if request.client else "",
            action=action,
            method=request.method,
            path=request.url.path,
            status="ok" if result.ok else "failed",
            detail=detail,
        )
    except Exception:  # noqa: BLE001
        log.exception("Could not write the audit entry for the %s run", tool_id)
