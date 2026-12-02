"""The quick viewer opened from Dicomtag Analytics (see app/viewer.py).

``POST /tools/c-find-advanced/view`` opens the viewer for a study (or a series)
and shows its series list with the first image series loaded;
``POST .../view/series`` loads another series; ``GET .../view/{token}/{page}.png``
serves one image; ``POST .../view/release`` drops what a closed viewer held.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, Response

from app.routes._shared import _href, templates
from app.routes.cleaner import _preview_options, _resolve_local_remote
from app.tools.cleaner import browse_study_series, retrieve_series, storage_gate_message
from app.tools.dicom_preview import PreviewError
from app.mwl_scp import STORAGE_INBOX
from app.sr import MAX_SR_ITEMS, is_structured_report, parse_sr
from app.viewer import MAX_VIEW_INSTANCES, sort_instances, RETRIEVE_LOCK, VIEWS, first_image_series, retrieve_details

router = APIRouter()

NO_STORE = {"Cache-Control": "no-store"}
MAX_REPORTS = 20


def _ctx(request: Request, **extra: object) -> dict:
    return {"request": request, "href": _href, **extra}


def _series_count(row: dict[str, str]) -> int | None:
    text = str(row.get("NumberOfSeriesRelatedInstances") or "").strip()
    return int(text) if text.isdigit() else None


def _load_stage(
    request: Request, local: Any, remote: Any, study_uid: str, row: dict[str, str], series_contexts: list | None = None
) -> dict[str, Any]:
    """Retrieve one series and describe it for the stage partial. Always returns a context."""
    ctx: dict[str, Any] = {"series": row, "error": ""}
    count = _series_count(row)
    if count is not None and count > MAX_VIEW_INSTANCES:
        ctx["error"] = (
            f"This series has {count} images. The quick viewer loads at most {MAX_VIEW_INSTANCES} "
            "at a time, so it is not opened. Use the retrieve tools for a series this large."
        )
        return ctx
    if not RETRIEVE_LOCK.acquire(blocking=False):
        ctx["error"] = "Another retrieve is still running on this computer. Try again in a moment."
        return ctx
    try:
        dest_ae = str(_preview_options(request).get("_listen_ae") or local.ae_title)
        datasets, error, move_contexts, outcomes = retrieve_series(
            local, remote, study_uid, row.get("SeriesInstanceUID", ""), dest_ae
        )
        incoming = STORAGE_INBOX.associations()
    finally:
        RETRIEVE_LOCK.release()
    ctx["details"] = retrieve_details(
        local=local, remote=remote, dest_ae=dest_ae, series_contexts=series_contexts or [],
        move_contexts=move_contexts, outcomes=outcomes, incoming=incoming, datasets=datasets,
    )
    if not datasets:
        ctx["error"] = error or "The PACS sent no objects for this series."
        return ctx
    first = sort_instances(datasets)[0]
    ctx.update(
        study_date=str(getattr(first, "StudyDate", "") or ""),
        study_description=str(getattr(first, "StudyDescription", "") or ""),
        patient_name=str(getattr(first, "PatientName", "") or ""),
        patient_id=str(getattr(first, "PatientID", "") or ""),
        accession=str(getattr(first, "AccessionNumber", "") or ""),
    )
    reports = [ds for ds in sort_instances(datasets) if is_structured_report(ds)]
    if reports:
        # A report is text, not a picture: show what it says.
        ctx["reports"] = [parse_sr(ds) for ds in reports[:MAX_REPORTS]]
        ctx["reports_cut"] = len(reports) > MAX_REPORTS
        ctx["reports_item_cap"] = MAX_SR_ITEMS
        return ctx
    token, view = VIEWS.put(datasets)
    if not view.pages and view.pdfs():
        ctx.update(token=token, documents=len(view.pdfs()))
        return ctx
    if not view.pages:
        VIEWS.release([token])
        other = view.other_documents()
        modality = row.get("Modality") or "this kind of"
        ctx["error"] = (
            f"This series holds a document of type {', '.join(other)}, which the quick viewer cannot show (it shows PDFs)."
            if other
            else f"This series has nothing to draw ({modality} series: no pixel data, waveform or PDF)."
        )
        return ctx
    ctx.update(token=token, pages=len(view.pages), truncated=view.truncated, waveform=view.is_waveform())
    try:
        view.render(0)
    except PreviewError as exc:
        ctx["render_error"] = str(exc)
    return ctx


async def _series_rows(local: Any, remote: Any, study_uid: str) -> tuple[list[dict[str, str]], str | None, list]:
    rows, error, contexts = await run_in_threadpool(browse_study_series, local, remote, study_uid)
    return rows, error, contexts


def _prepare(request: Request, form: Any) -> tuple[Any, Any, str, str, str, str] | str:
    remote_id = str(form.get("remote_id") or "")
    identity_id = str(form.get("identity_id") or "")
    study_uid = str(form.get("study_uid") or "").strip()
    series_uid = str(form.get("series_uid") or "").strip()
    if not study_uid:
        return "This row has no Study Instance UID."
    resolved = _resolve_local_remote(request, remote_id, identity_id)
    if isinstance(resolved, str):
        return resolved
    local, remote = resolved
    blocked = storage_gate_message(local, _preview_options(request))
    if blocked:
        return blocked
    return local, remote, remote_id, identity_id, study_uid, series_uid


@router.post("/tools/c-find-advanced/view")
async def viewer_open(request: Request) -> HTMLResponse:
    form = await request.form()
    prepared = _prepare(request, form)
    if isinstance(prepared, str):
        return templates.TemplateResponse(request, "partials/viewer_panel.html", _ctx(request, error=prepared))
    local, remote, remote_id, identity_id, study_uid, series_uid = prepared
    rows, error, contexts = await _series_rows(local, remote, study_uid)
    if not rows:
        return templates.TemplateResponse(
            request,
            "partials/viewer_panel.html",
            _ctx(
                request, error=error or "The PACS lists no series for this study.",
                details=retrieve_details(
                    local=local, remote=remote, dest_ae=local.ae_title, series_contexts=contexts,
                    move_contexts=[], outcomes=[], incoming=[], datasets=[],
                ),
            ),
        )
    chosen = next((row for row in rows if row.get("SeriesInstanceUID") == series_uid), None) or first_image_series(rows)
    stage = await run_in_threadpool(_load_stage, request, local, remote, study_uid, chosen, contexts)
    return templates.TemplateResponse(
        request,
        "partials/viewer_panel.html",
        _ctx(
            request, series_list=rows, current_uid=chosen.get("SeriesInstanceUID", ""), stage=stage,
            remote_id=remote_id, identity_id=identity_id, study_uid=study_uid,
        ),
        headers=NO_STORE,
    )


@router.post("/tools/c-find-advanced/view/series")
async def viewer_series(request: Request) -> HTMLResponse:
    form = await request.form()
    VIEWS.release([str(form.get("previous") or "")])
    prepared = _prepare(request, form)
    if isinstance(prepared, str):
        return templates.TemplateResponse(request, "partials/viewer_stage.html", _ctx(request, stage={"error": prepared}))
    local, remote, _remote_id, _identity_id, study_uid, series_uid = prepared
    rows, error, contexts = await _series_rows(local, remote, study_uid)
    row = next((item for item in rows if item.get("SeriesInstanceUID") == series_uid), None)
    if row is None:
        return templates.TemplateResponse(
            request, "partials/viewer_stage.html", _ctx(request, stage={"error": error or "That series is no longer listed."})
        )
    stage = await run_in_threadpool(_load_stage, request, local, remote, study_uid, row, contexts)
    return templates.TemplateResponse(request, "partials/viewer_stage.html", _ctx(request, stage=stage), headers=NO_STORE)


@router.get("/tools/c-find-advanced/view/{token}/{page}.png")
async def viewer_image(token: str, page: int, stretch: int = 0) -> Response:
    view = VIEWS.get(token)
    if view is None:
        return Response("This image is no longer held. Open the viewer again.", status_code=410, media_type="text/plain", headers=NO_STORE)
    try:
        png = await run_in_threadpool(view.render, page, bool(stretch))
    except PreviewError as exc:
        return Response(str(exc), status_code=422, media_type="text/plain", headers=NO_STORE)
    return Response(png, media_type="image/png", headers=NO_STORE)


@router.get("/tools/c-find-advanced/view/{token}/{number}.pdf")
async def viewer_pdf(token: str, number: int) -> Response:
    """One PDF of a viewed series, for the browser's own PDF viewer in a frame on the viewer page."""
    view = VIEWS.get(token)
    if view is None:
        return Response("This document is no longer held. Open the viewer again.", status_code=410, media_type="text/plain", headers=NO_STORE)
    try:
        data = view.pdf_bytes(number)
    except PreviewError as exc:
        return Response(str(exc), status_code=422, media_type="text/plain", headers=NO_STORE)
    headers = {
        **NO_STORE,
        # The page frames this response, so the app's blanket "never framed" headers are relaxed for it alone,
        # to this origin. No script or plugin rules here: the browser's PDF viewer needs to run.
        "X-Frame-Options": "SAMEORIGIN",
        "Content-Security-Policy": "frame-ancestors 'self'",
        "Content-Disposition": 'inline; filename="document.pdf"',
    }
    return Response(data, media_type="application/pdf", headers=headers)


@router.post("/tools/c-find-advanced/view/release")
async def viewer_release(request: Request) -> Response:
    form = await request.form()
    VIEWS.release([str(token) for token in form.getlist("token")])
    return Response(status_code=204)
