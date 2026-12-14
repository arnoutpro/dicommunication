"""Dicom Pixel Redact page and run route.

Reached at ``/tools/dicom-pixel-redact``, same as any other tool page. Same
combined-form shape as Dicom Anonymizer: "query" runs the Study-level
C-FIND and re-renders the page with a checkable study table; "run" reads
the checked studies plus the redact region / UID mode / destination from
the same page and does the retrieve + redact + send-back.
"""

from __future__ import annotations

import base64
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.fs_dialog import dialogs_available
from app.models import LocalAE, RemoteNode, ToolResult
from app.routes._shared import _href, execute_tool, page, study_filter_options, study_query_from_form, templates
from app.tools import get_tool
from app.tools.pixel_redact import (
    LEVELS,
    UID_MODES,
    browse_study_images,
    retrieve_preview_instance,
    storage_gate,
)
from app.tools.dicom_preview import PreviewError, render_preview_png
from app.tools.find_keys import normalize_da

router = APIRouter()


def _partial_context(request: Request, **extra: object) -> dict:
    """The bare minimum `page()` provides that these HTMX-fragment partials
    need — just `href`, since they don't render the sidebar/nav chrome.
    """
    return {"request": request, "href": _href, **extra}


def _resolve_local_remote(request: Request, remote_id: str, identity_id: str) -> tuple[LocalAE, RemoteNode] | str:
    """Same resolution execute_tool does, for the two preview endpoints
    below that don't go through a ToolResult. Returns an error string
    instead of raising, since callers render it straight into a partial.
    """
    config = request.app.state.store.load()
    remote = config.get_remote(remote_id) if remote_id else None
    if remote is None:
        return "Select a remote DICOM node first."
    try:
        local = config.calling_ae(identity_id or None)
    except KeyError:
        return "Present as: the AE Title is not valid, or that virtual AE no longer exists."
    return local, remote


def _preview_options(request: Request) -> dict:
    config = request.app.state.store.load()
    scp = getattr(request.app.state, "mwl_scp", None)
    return {
        "_listen_ae": config.local.ae_title,
        "_storage_enabled": config.local.storage_scp_enabled,
        "_storage_running": bool(scp and scp.running and config.local.storage_scp_enabled),
        "_storage_error": getattr(scp, "last_error", None) if scp else None,
    }


def _pixel_redact_page(
    request: Request,
    *,
    result: ToolResult | None = None,
    level: str = "STUDY",
    action: str = "query",
    nav: str = "tools",
    status_code: int = 200,
    remote_id: str = "",
    identity_id: str = "",
    query: dict[str, Any] | None = None,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "pixel_redact.html",
        page(
            request,
            nav=nav,
            tool=get_tool("dicom-pixel-redact"),
            tool_id="dicom-pixel-redact",
            result=result,
            level=level if level in LEVELS else "STUDY",
            action=action,
            remote_id=remote_id,
            identity_id=identity_id,
            query=query or {},
            dialogs_available=dialogs_available(),
        ),
        status_code=status_code,
    )


@router.api_route("/tools/dicom-cleaner", methods=["GET", "HEAD"])
@router.api_route("/tools/dicom-cleaner/{rest:path}", methods=["GET", "HEAD", "POST"])
async def legacy_pixel_redact_url(request: Request, rest: str = "") -> RedirectResponse:
    """Dicom Pixel Redact used to live at /tools/dicom-cleaner. 308 keeps the
    method (and so a POSTed form) intact for old bookmarks and open pages."""
    target = "/tools/dicom-pixel-redact" + (f"/{rest}" if rest else "")
    if request.url.query:
        target += "?" + request.url.query
    return RedirectResponse(target, status_code=308)


@router.post("/tools/dicom-pixel-redact/run")
async def pixel_redact_run(request: Request) -> HTMLResponse:
    form = await request.form()
    remote_id = str(form.get("remote_id") or "")
    identity_id = str(form.get("identity_id") or "")
    action = str(form.get("action") or "query").strip()
    level = str(form.get("level") or "STUDY").strip().upper()
    if level not in LEVELS:
        level = "STUDY"
    # The query fields sit in the same form as the run options, so they are
    # posted with either action and can be put back into the page afterwards.
    query = study_query_from_form(form)

    options: dict = {"action": action, "level": level}
    if action == "run":
        options["study_uids"] = [uid for uid in form.getlist("study_uid") if uid]
        options["region_x"] = str(form.get("region_x") or "0")
        options["region_y"] = str(form.get("region_y") or "0")
        options["region_width"] = str(form.get("region_width") or "0")
        options["region_height"] = str(form.get("region_height") or "100")
        options["region_label"] = str(form.get("region_label") or "").strip()
        uid_mode = str(form.get("uid_mode") or "new").strip()
        options["uid_mode"] = uid_mode if uid_mode in UID_MODES else "new"
        options["new_series_uid"] = bool(form.get("new_series_uid"))
        options["destination_remote_id"] = str(form.get("destination_remote_id") or "")
    else:
        options["patient_id"] = query["patient_id"]
        options["accession_number"] = query["accession_number"]
        options["study_date"] = normalize_da(query["study_date"])
        options["modality"] = "\\".join(query["modalities"])
        options.update(study_filter_options(query))

    try:
        result = execute_tool(request, "dicom-pixel-redact", remote_id or None, options, identity_id or None)
    except HTTPException as exc:
        failure = ToolResult(
            tool_id="dicom-pixel-redact", tool_name=get_tool("dicom-pixel-redact").name, ok=False, summary=str(exc.detail),
        )
        return _pixel_redact_page(
            request, result=failure, level=level, action=action, status_code=exc.status_code,
            remote_id=remote_id, identity_id=identity_id, query=query,
        )
    return _pixel_redact_page(
        request, result=result, level=level, action=action,
        remote_id=remote_id, identity_id=identity_id, query=query,
    )


@router.post("/tools/dicom-pixel-redact/preview-images")
async def pixel_redact_preview_images(request: Request) -> HTMLResponse:
    """List the images in the first checked study, for the region picker."""
    form = await request.form()
    remote_id = str(form.get("remote_id") or "")
    identity_id = str(form.get("identity_id") or "")
    study_uid = next((uid for uid in form.getlist("study_uid") if uid), "")

    if not study_uid:
        return templates.TemplateResponse(
            request, "partials/pixel_redact_preview_images.html", _partial_context(request, error="Check a study above first.")
        )

    resolved = _resolve_local_remote(request, remote_id, identity_id)
    if isinstance(resolved, str):
        return templates.TemplateResponse(
            request, "partials/pixel_redact_preview_images.html", _partial_context(request, error=resolved)
        )
    local, remote = resolved

    rows, error, _contexts = browse_study_images(local, remote, study_uid)
    if not rows:
        return templates.TemplateResponse(
            request,
            "partials/pixel_redact_preview_images.html",
            _partial_context(request, error=error or "No images found for this study."),
        )
    return templates.TemplateResponse(
        request,
        "partials/pixel_redact_preview_images.html",
        _partial_context(
            request,
            images=rows,
            study_uid=study_uid,
            remote_id=remote_id,
            identity_id=identity_id,
        ),
    )


@router.post("/tools/dicom-pixel-redact/preview-image")
async def pixel_redact_preview_image(request: Request) -> HTMLResponse:
    """Retrieve one instance and render it as a PNG for the region picker."""
    form = await request.form()
    remote_id = str(form.get("remote_id") or "")
    identity_id = str(form.get("identity_id") or "")
    study_uid = str(form.get("study_uid") or "")
    series_uid, _sep, sop_uid = str(form.get("image") or "").partition("|")

    if not (study_uid and series_uid and sop_uid):
        return templates.TemplateResponse(
            request, "partials/pixel_redact_preview_canvas.html", _partial_context(request, error="Pick an image first.")
        )

    resolved = _resolve_local_remote(request, remote_id, identity_id)
    if isinstance(resolved, str):
        return templates.TemplateResponse(
            request, "partials/pixel_redact_preview_canvas.html", _partial_context(request, error=resolved)
        )
    local, remote = resolved

    options = _preview_options(request)
    blocked, move_ready = storage_gate(local, options, remote)
    if blocked:
        return templates.TemplateResponse(
            request, "partials/pixel_redact_preview_canvas.html", {"request": request, "error": blocked}
        )

    dest_ae = str(options.get("_listen_ae") or local.ae_title)
    ds, error = retrieve_preview_instance(local, remote, study_uid, series_uid, sop_uid, dest_ae, move_ready)
    if ds is None:
        return templates.TemplateResponse(
            request,
            "partials/pixel_redact_preview_canvas.html",
            {"request": request, "error": error or "Could not retrieve that image."},
        )

    try:
        png_bytes, orig_rows, orig_cols, png_rows, png_cols = render_preview_png(ds)
    except PreviewError as exc:
        return templates.TemplateResponse(
            request, "partials/pixel_redact_preview_canvas.html", {"request": request, "error": str(exc)}
        )

    return templates.TemplateResponse(
        request,
        "partials/pixel_redact_preview_canvas.html",
        {
            "request": request,
            "png_b64": base64.b64encode(png_bytes).decode("ascii"),
            "orig_rows": orig_rows,
            "orig_cols": orig_cols,
            "png_rows": png_rows,
            "png_cols": png_cols,
        },
    )
