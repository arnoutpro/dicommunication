"""Dicom Image Edit page, run route, series picker and before/after preview.

Reached at ``/tools/dicom-image-edit``. Same shape as Dicom Pixel Redact: "query" runs the Study-level C-FIND and
re-renders the page with a checkable study table; "run" reads the checked studies (or the series ticked under them),
the edits, and the destination, and does retrieve + edit + send back.
"""

from __future__ import annotations

import base64
import copy
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse

from app.fs_dialog import dialogs_available
from app.models import ToolResult
from app.routes._shared import execute_tool, page, study_filter_options, study_query_from_form, templates
from app.routes.pixel_redact import _partial_context, _preview_options, _resolve_local_remote
from app.tools import get_tool
from app.tools.dicom_preview import PreviewError, render_preview_png
from app.tools.find_keys import normalize_da
from app.tools.image_edit import ops_code
from app.tools.image_edit_engine import EditError, apply_ops, available_outputs, parse_ops
from app.tools.pixel_redact import LEVELS, UID_MODES, browse_study_images, browse_study_series, retrieve_preview_instance, storage_gate

router = APIRouter()

TOOL_ID = "dicom-image-edit"
EDIT_FIELDS = (
    "rotate", "invert", "crop_x", "crop_y", "crop_width", "crop_height",
    "window_mode", "window_center", "window_width", "output",
)
EDIT_FLAGS = ("flip_h", "flip_v", "grayscale", "tags_only")


def _edit_options(form) -> dict[str, Any]:
    options: dict[str, Any] = {name: str(form.get(name) or "").strip() for name in EDIT_FIELDS}
    options.update({name: bool(form.get(name)) for name in EDIT_FLAGS})
    return options


def _entities_from_form(form) -> list[dict[str, str]]:
    """The checked studies; a study whose series list was opened is sent as exactly the series ticked under it."""
    opened = {uid for uid in form.getlist("series_opened") if uid}
    ticked: dict[str, list[str]] = {}
    for value in form.getlist("series_sel"):
        study_uid, _sep, series_uid = str(value).partition("|")
        if study_uid and series_uid:
            ticked.setdefault(study_uid, []).append(series_uid)
    entities: list[dict[str, str]] = []
    for uid in form.getlist("study_uid"):
        if not uid:
            continue
        if uid in opened:
            entities.extend({"study_uid": uid, "series_uid": series_uid} for series_uid in ticked.get(uid, []))
        else:
            entities.append({"study_uid": uid})
    return entities


def _image_edit_page(
    request: Request, *, result: ToolResult | None = None, level: str = "STUDY", action: str = "query",
    status_code: int = 200, remote_id: str = "", identity_id: str = "", query: dict[str, Any] | None = None,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request, "image_edit.html",
        page(
            request, nav="tools", tool=get_tool(TOOL_ID), tool_id=TOOL_ID, result=result,
            level=level if level in LEVELS else "STUDY", action=action, remote_id=remote_id,
            identity_id=identity_id, query=query or {}, dialogs_available=dialogs_available(), output_choices=available_outputs(),
        ),
        status_code=status_code,
    )


@router.post("/tools/dicom-image-edit/run")
async def image_edit_run(request: Request) -> HTMLResponse:
    form = await request.form()
    remote_id = str(form.get("remote_id") or "")
    identity_id = str(form.get("identity_id") or "")
    action = str(form.get("action") or "query").strip()
    level = str(form.get("level") or "STUDY").strip().upper()
    if level not in LEVELS:
        level = "STUDY"
    query = study_query_from_form(form)

    options: dict[str, Any] = {"action": action, "level": level}
    if action == "run":
        options["entities"] = _entities_from_form(form)
        options.update(_edit_options(form))
        try:
            options["ops"] = ops_code(parse_ops(options))
        except ValueError:
            pass  # the tool reports it
        uid_mode = str(form.get("uid_mode") or "new").strip()
        options["uid_mode"] = uid_mode if uid_mode in UID_MODES else "new"
        options["new_series_uid"] = bool(form.get("new_series_uid"))
        options["confirm_overwrite"] = bool(form.get("confirm_overwrite"))
        options["edit_record"] = bool(form.get("edit_record"))
        options["destination_remote_id"] = str(form.get("destination_remote_id") or "")
    else:
        options["patient_id"] = query["patient_id"]
        options["accession_number"] = query["accession_number"]
        options["study_date"] = normalize_da(query["study_date"])
        options["modality"] = "\\".join(query["modalities"])
        options.update(study_filter_options(query))

    try:
        result = execute_tool(request, TOOL_ID, remote_id or None, options, identity_id or None)
    except HTTPException as exc:
        failure = ToolResult(tool_id=TOOL_ID, tool_name=get_tool(TOOL_ID).name, ok=False, summary=str(exc.detail))
        return _image_edit_page(
            request, result=failure, level=level, action=action, status_code=exc.status_code,
            remote_id=remote_id, identity_id=identity_id, query=query,
        )
    return _image_edit_page(request, result=result, level=level, action=action, remote_id=remote_id, identity_id=identity_id, query=query)


@router.post("/tools/dicom-image-edit/series")
async def image_edit_series(request: Request) -> HTMLResponse:
    """The series of one study, as ticked rows, for the picker under a study row."""
    form = await request.form()
    study_uid = str(form.get("series_study") or "").strip()

    def reply(**extra: object) -> HTMLResponse:
        return templates.TemplateResponse(request, "partials/image_edit_series.html", {"request": request, "study_uid": study_uid, **extra})

    if not study_uid:
        return reply(error="No study given.")
    resolved = _resolve_local_remote(request, str(form.get("remote_id") or ""), str(form.get("identity_id") or ""))
    if isinstance(resolved, str):
        return reply(error=resolved)
    local, remote = resolved
    rows, error, _contexts = browse_study_series(local, remote, study_uid)
    if not rows:
        return reply(error=error or "No series found for this study.")
    rows = sorted(rows, key=lambda row: (int(row["SeriesNumber"]) if str(row.get("SeriesNumber", "")).isdigit() else 10**9, row.get("SeriesInstanceUID", "")))
    return reply(series=rows)


@router.post("/tools/dicom-image-edit/preview-images")
async def image_edit_preview_images(request: Request) -> HTMLResponse:
    """List the images in the first checked study, for the before/after preview."""
    form = await request.form()
    remote_id, identity_id = str(form.get("remote_id") or ""), str(form.get("identity_id") or "")
    study_uid = next((uid for uid in form.getlist("study_uid") if uid), "")
    template = "partials/image_edit_preview_images.html"
    if not study_uid:
        return templates.TemplateResponse(request, template, _partial_context(request, error="Check a study above first."))
    resolved = _resolve_local_remote(request, remote_id, identity_id)
    if isinstance(resolved, str):
        return templates.TemplateResponse(request, template, _partial_context(request, error=resolved))
    local, remote = resolved
    rows, error, _contexts = browse_study_images(local, remote, study_uid)
    if not rows:
        return templates.TemplateResponse(request, template, _partial_context(request, error=error or "No images found for this study."))
    return templates.TemplateResponse(request, template, _partial_context(request, images=rows, study_uid=study_uid))


@router.post("/tools/dicom-image-edit/preview-image")
async def image_edit_preview_image(request: Request) -> HTMLResponse:
    """Retrieve one instance, apply the chosen edits to a copy in memory and show before and after."""
    form = await request.form()
    template = "partials/image_edit_preview.html"
    study_uid = str(form.get("study_uid") or "")
    series_uid, _sep, sop_uid = str(form.get("image") or "").partition("|")

    def fail(message: str) -> HTMLResponse:
        return templates.TemplateResponse(request, template, {"request": request, "error": message})

    if not (study_uid and series_uid and sop_uid):
        return fail("Pick an image first.")
    try:
        ops = parse_ops(_edit_options(form))
    except ValueError as exc:
        return fail(str(exc))
    resolved = _resolve_local_remote(request, str(form.get("remote_id") or ""), str(form.get("identity_id") or ""))
    if isinstance(resolved, str):
        return fail(resolved)
    local, remote = resolved
    options = _preview_options(request)
    blocked, move_ready = storage_gate(local, options, remote)
    if blocked:
        return fail(blocked)
    ds, error = retrieve_preview_instance(local, remote, study_uid, series_uid, sop_uid, str(options.get("_listen_ae") or local.ae_title), move_ready)
    if ds is None:
        return fail(error or "Could not retrieve that image.")
    try:
        before = render_preview_png(ds)
        after, report = None, None
        if not ops.is_empty():
            edited = copy.deepcopy(ds)
            report = apply_ops(edited, ops)
            after = render_preview_png(edited)
    except (PreviewError, EditError) as exc:
        return fail(str(exc))
    return templates.TemplateResponse(
        request, template,
        {
            "request": request,
            "before": base64.b64encode(before[0]).decode("ascii"),
            "after": base64.b64encode(after[0]).decode("ascii") if after else "",
            "before_rows": before[1], "before_cols": before[2], "before_png_rows": before[3], "before_png_cols": before[4],
            "before_size": f"{before[2]} × {before[1]}", "after_size": f"{after[2]} × {after[1]}" if after else "",
            "warnings": report.warnings if report else [], "description": report.description if report else "",
        },
    )
