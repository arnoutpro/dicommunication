"""Shared helpers used by more than one router module.

Route handlers no longer close over `app`, `store`, or `templates` from
`create_app`; instead they take `request: Request` and reach the app state
through `request.app.state`.
"""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, Request
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from app import __version__
from app.applog import configure as configure_logging, log
from app.models import LoggingSettings, RemoteNode, ToolResult
from app.paths import package_dir
from app.run_audit import audit_run
from app.shell import (
    PROMOTED_TAB_TOOL_IDS,
    PRODUCT_DICOMM,
    TAB_HREFS,
    TAB_LABELS,
    TAB_ORDER,
    active_tab,
    display_tool_name,
    sidebar_sections,
)
from app.tools import category_label, get_tool, list_tools, list_tools_by_category
from app.tools.find_keys import STUDY_FILTERS

BASE_DIR = package_dir()

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def static_url(path: str) -> str:
    """A /static URL that changes whenever the file does.

    StaticFiles sends no Cache-Control, so a browser may keep reusing an old
    app.js or app.css after an edit or an upgrade, and a page then runs
    against script it doesn't match. The file's modification time in the
    query string gives each version its own URL.
    """
    try:
        stamp = int((BASE_DIR / "static" / path).stat().st_mtime)
    except OSError:
        return f"/static/{path}"
    return f"/static/{path}?v={stamp}"


templates.env.globals["static_url"] = static_url


def _first_error(exc: ValidationError) -> str:
    error = exc.errors()[0]
    loc = error.get("loc") or ("config",)
    return f"{loc[-1]}: {error.get('msg', 'invalid value')}"


def _hx(request: Request) -> bool:
    return request.headers.get("HX-Request") == "true"


def _as_bool(value: str | None) -> bool:
    return (value or "").lower() in {"on", "true", "1", "yes"}


def _href(path: str) -> str:
    return path if path.startswith("/") else "/" + path


def page(request: Request, **extra: object) -> dict:
    app = request.app
    config = app.state.store.load()
    scp = getattr(app.state, "mwl_scp", None)
    router_scheduler = getattr(app.state, "router_scheduler", None)
    # Loaded on every page (not just /router) so the sidebar can list route
    # rules with a live status dot, same as config.remotes already is.
    route_rules = app.state.store.list_route_rules()
    tool_id = extra.get("tool_id")
    tab = active_tab(str(extra.get("nav") or ""), tool_id if isinstance(tool_id, str) else None)
    return {
        "request": request,
        "config": config,
        "product_name": PRODUCT_DICOMM,
        "href": _href,
        "display_tool_name": display_tool_name,
        "category_label": category_label,
        "tab": tab,
        "tabs": TAB_ORDER,
        "tab_labels": TAB_LABELS,
        "tab_hrefs": TAB_HREFS,
        "tools": list_tools(exclude=PROMOTED_TAB_TOOL_IDS),
        "tool_groups": list_tools_by_category(exclude=PROMOTED_TAB_TOOL_IDS),
        "sidebar_sections": sidebar_sections(list_tools(exclude=PROMOTED_TAB_TOOL_IDS), tab),
        "results": app.state.store.list_results(10),
        "mwl_scp_running": bool(scp and scp.running and config.local.mwl_scp_enabled),
        "mwl_scp_error": getattr(scp, "last_error", None) if scp else None,
        "storage_scp_running": bool(scp and scp.running and config.local.storage_scp_enabled),
        "route_rules": route_rules,
        # The Dicomtag Analytics sidebar lists them; Dicom Router's rule form
        # can load one's filters into a new scheduled rule.
        "saved_queries": app.state.store.list_saved_queries() if tab in ("analytics", "router") else [],
        "running_route_rule_ids": {
            rule.id for rule in route_rules if router_scheduler and router_scheduler.is_running(rule.id)
        },
        "app_version": __version__,
        "update_available": app.state.update_checker.available() if hasattr(app.state, "update_checker") else None,
        **extra,
    }


def study_query_from_form(form: Any) -> dict[str, Any]:
    """The Study-level query fields shared by Dicom Anonymizer and Dicom Pixel Redact.

    Returned as the user typed them, so the page can put them back into the
    form after a query or a run instead of clearing them.
    """
    return {
        "patient_id": str(form.get("patient_id") or "").strip(),
        "accession_number": str(form.get("accession_number") or "").strip(),
        "study_date": str(form.get("study_date") or "").strip(),
        "modalities": [v for v in form.getlist("modality") if v],
        **{field: str(form.get(field) or "").strip() for field in STUDY_FILTERS},
    }


def study_filter_options(query: dict[str, Any]) -> dict[str, str]:
    """The extra Study-level filters of a query, for a tool's options."""
    return {field: str(query.get(field) or "") for field in STUDY_FILTERS}


def _check_operator_limits(request: Request, tool_id: str, options: dict[str, Any] | None, manual_remote: RemoteNode | None) -> None:
    """An operator may not aim a tool at an address or folder an administrator has not approved."""
    from app.access import ADHOC_DENIED, FOLDER_DENIED, folder_allowed, is_admin, node_known

    if is_admin(request):
        return
    opts = options or {}
    if manual_remote is not None:
        raise HTTPException(status_code=403, detail=ADHOC_DENIED)
    folder = str(opts.get("directory") or "") if tool_id == "pdf-store" else str(opts.get("output_dir") or "") if tool_id == "anonymize" else ""
    if folder.strip() and not folder_allowed(request, folder):
        raise HTTPException(status_code=403, detail=FOLDER_DENIED)
    if tool_id == "hl7-send" and not node_known(request, str(opts.get("host") or ""), opts.get("port")):
        raise HTTPException(status_code=403, detail=ADHOC_DENIED)


def execute_tool(
    request: Request,
    tool_id: str,
    remote_id: str | None = None,
    options: dict[str, Any] | None = None,
    identity_id: str | None = None,
    manual_remote: RemoteNode | None = None,
) -> ToolResult:
    app = request.app
    config = app.state.store.load()
    try:
        tool = get_tool(tool_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    _check_operator_limits(request, tool_id, options, manual_remote)
    # A manually-entered node (currently C-ECHO only) is ephemeral: it is
    # used for this one run and never saved to config.remotes.
    remote = manual_remote or (config.get_remote(remote_id) if remote_id else None)
    if tool.requires_remote and remote is None:
        raise HTTPException(status_code=400, detail="A remote DICOM node is required")
    try:
        local = config.calling_ae(identity_id or None)
    except KeyError as exc:
        raise HTTPException(status_code=400, detail="Present as: the AE Title is not valid, or that virtual AE no longer exists") from exc
    if tool_id in ("c-find-advanced", "tag-editor", "anonymize", "dicom-pixel-redact", "dicom-image-edit", "dicom-send"):
        options = dict(options or {})
        scp = getattr(app.state, "mwl_scp", None)
        options.setdefault("_listen_ae", config.local.ae_title)
        options.setdefault("_storage_enabled", config.local.storage_scp_enabled)
        options.setdefault(
            "_storage_running",
            bool(scp and scp.running and config.local.storage_scp_enabled),
        )
        options.setdefault("_storage_error", getattr(scp, "last_error", None) if scp else None)
    if tool_id in ("dicom-pixel-redact", "dicom-image-edit", "dicom-send", "send-image"):
        options = dict(options or {})
        options.setdefault("_remotes", {node.id: node for node in config.remotes})
    result = tool.run(local, remote, options)
    if tool.id != "hl7-send":
        result.calling_ae = local.ae_title
    app.state.store.add_result(result)
    audit_run(request, tool_id, options, result, remote)
    target = remote.name if remote else (result.remote_name or "local")
    message = "Run %s as %s → %s: %s" % (tool_id, local.ae_title, target, result.summary)
    if result.ok:
        log.info(message)
    else:
        log.warning(message)
    return result


def apply_logging(request: Request, settings: LoggingSettings) -> LoggingSettings:
    app = request.app
    app.state.store.save_logging(settings)
    configure_logging(app.state.store.data_dir, settings)
    log.info(
        "Logging set to %s, rotate at %s MB, keep %s files",
        settings.level,
        settings.max_megabytes,
        settings.backup_count,
    )
    return settings
