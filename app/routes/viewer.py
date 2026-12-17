"""The quick viewer opened from Dicomtag Analytics (see app/viewer.py).

``POST /tools/c-find-advanced/view`` opens the viewer for a study (or a series)
and shows its series list with the first image series loaded;
``POST .../view/series`` loads another series; ``GET .../view/{token}/{page}.png``
serves one image; ``POST .../view/release`` drops what a closed viewer held.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Form, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.models import ViewerSettings
from app.tools.find_keys import EXTRA_MAX, is_extra_keyword, lookup_key
from app.routes._shared import _href, page, templates
from app.routes.pixel_redact import _preview_options, _resolve_local_remote
from app.tools.pixel_redact import browse_study_series, retrieve_series, storage_gate
from app.tools.dicom_preview import PreviewError
from app.mwl_scp import STORAGE_INBOX
from app.sr import MAX_SR_ITEMS, is_structured_report, parse_sr
from app.raw_inspect import inventory, payload_bytes, payload_text, payloads
from app import tag_dump
from app.viewer import MAX_VIEW_INSTANCES, _uid_name, sort_instances, RETRIEVE_LOCK, VIEWS, first_image_series, retrieve_details

router = APIRouter()

NO_STORE = {"Cache-Control": "no-store"}
# The page frames a PDF response, so the app's blanket "never framed" headers are relaxed for it alone, to this
# origin. No script or plugin rules here: the browser's PDF viewer needs to run.
PDF_FRAME_HEADERS = {
    "X-Frame-Options": "SAMEORIGIN",
    "Content-Security-Policy": "frame-ancestors 'self'",
    "Content-Disposition": 'inline; filename="document.pdf"',
}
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
        options = _preview_options(request)
        dest_ae = str(options.get("_listen_ae") or local.ae_title)
        _blocked, move_ready = storage_gate(local, options, remote)
        datasets, error, move_contexts, outcomes = retrieve_series(
            local, remote, study_uid, row.get("SeriesInstanceUID", ""), dest_ae, move_ready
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
    token, view = VIEWS.put(datasets)  # held for the pictures, and for the All tags panel of every kind of series
    reports = [ds for ds in sort_instances(datasets) if is_structured_report(ds)]
    if reports:
        # A report is text, not a picture: show what it says.
        ctx["token"] = token
        ctx["reports"] = [parse_sr(ds) for ds in reports[:MAX_REPORTS]]
        ctx["reports_cut"] = len(reports) > MAX_REPORTS
        ctx["reports_item_cap"] = MAX_SR_ITEMS
        return ctx
    if not view.pages and view.pdfs():
        ctx.update(token=token, documents=len(view.pdfs()))
        return ctx
    if not view.pages:
        # Nothing the viewer draws: say what the object is and what it holds instead of giving up.
        first = view.first_dataset()
        rows, cut = inventory(first)
        blobs = payloads(first)
        for blob in blobs:
            if blob["kind"] in ("xml", "text"):
                blob["text"], blob["text_cut"] = payload_text(payload_bytes(first, blob["number"]) or b"")
        ctx.update(
            token=token,
            raw={
                "sop_class": _uid_name(str(getattr(first, "SOPClassUID", ""))),
                "objects": len(view.datasets),
                "payloads": blobs,
                "elements": rows,
                "elements_cut": cut,
            },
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
    blocked, _move_ready = storage_gate(local, _preview_options(request), remote)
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
    return Response(data, media_type="application/pdf", headers={**NO_STORE, **PDF_FRAME_HEADERS})


@router.get("/tools/c-find-advanced/view/{token}/blob/{number}")
async def viewer_blob(token: str, number: int) -> Response:
    """A PDF, PNG or JPEG found inside an object (Raw Data and the like), for the page to show."""
    view = VIEWS.get(token)
    if view is None:
        return Response("This is no longer held. Open the viewer again.", status_code=410, media_type="text/plain", headers=NO_STORE)
    try:
        data, mime = view.raw_payload(number)
    except PreviewError as exc:
        return Response(str(exc), status_code=422, media_type="text/plain", headers=NO_STORE)
    headers = dict(NO_STORE) if mime != "application/pdf" else dict(NO_STORE, **PDF_FRAME_HEADERS)
    return Response(data, media_type=mime, headers=headers)


@router.post("/tools/c-find-advanced/view/release")
async def viewer_release(request: Request) -> Response:
    form = await request.form()
    VIEWS.release([str(token) for token in form.getlist("token")])
    return Response(status_code=204)


@router.get("/tools/c-find-advanced/view/{token}/tags")
async def viewer_tags(request: Request, token: str, instance: int = 0, mask: int = 1) -> HTMLResponse:
    """Every tag of the series held under ``token``: the union over all its instances, and a dump of one."""
    view = VIEWS.get(token)
    if view is None or not view.datasets:
        return templates.TemplateResponse(
            request, "partials/viewer_tags.html", _ctx(request, gone=True), status_code=410, headers=NO_STORE
        )
    index = instance if 0 <= instance < len(view.datasets) else 0
    masked = bool(mask)
    report = await run_in_threadpool(tag_dump.collect, view.datasets)
    saved_tags = set(request.app.state.store.load().analytics_tags)
    text = await run_in_threadpool(tag_dump.dump, view.datasets[index], mask=masked)
    return templates.TemplateResponse(
        request,
        "partials/viewer_tags.html",
        _ctx(
            request, token=token, report=report, dump=text, masked=masked, current=index,
            labels=[tag_dump.instance_label(i, ds) for i, ds in enumerate(view.datasets)],
            truncated=view.truncated, mask_text=tag_dump.MASK, preset_state=_preset_state, saved_tags=saved_tags,
        ),
        headers=NO_STORE,
    )


def _preset_state(keyword: str, saved: set[str]) -> str:
    """"saved", "builtin" (already a field of Analytics), "available" or "" (cannot be a preset)."""
    if not keyword:
        return ""
    if keyword in saved:
        return "saved"
    if is_extra_keyword(keyword):
        return "available"
    return "builtin" if lookup_key(keyword) is not None else ""


@router.post("/tools/c-find-advanced/presets", response_class=HTMLResponse)
async def analytics_preset(request: Request, keyword: str = Form(""), action: str = Form("add")) -> HTMLResponse:
    """Add a tag to (or remove it from) the tags Dicomtag Analytics asks for by default; answers the table cell."""
    store = request.app.state.store
    tags = list(store.load().analytics_tags)
    if not is_extra_keyword(keyword) and keyword not in tags:
        return HTMLResponse("This tag cannot be added as a preset.", status_code=400)
    if action == "remove":
        tags = [tag for tag in tags if tag != keyword]
    elif keyword not in tags:
        if len(tags) >= EXTRA_MAX:
            return HTMLResponse(f"At most {EXTRA_MAX} preset tags can be saved.", status_code=400)
        tags.append(keyword)
    store.save_analytics_tags(tags)
    saved = set(tags)
    return templates.TemplateResponse(
        request, "partials/viewer_preset_cell.html",
        _ctx(request, keyword=keyword, state=_preset_state(keyword, saved)), headers=NO_STORE,
    )


@router.get("/tools/c-find-advanced/view/page", response_class=HTMLResponse)
async def viewer_page(
    request: Request, remote_id: str = "", identity_id: str = "", study_uid: str = "", series_uid: str = ""
) -> HTMLResponse:
    """The quick viewer as a page of its own (a new tab or window). The page asks for the viewer body on load."""
    return templates.TemplateResponse(
        request,
        "viewer_page.html",
        page(
            request, nav="analytics", remote_id=remote_id, identity_id=identity_id,
            study_uid=study_uid, series_uid=series_uid,
        ),
        headers=NO_STORE,
    )


def _settings_page(request: Request, *, saved: bool = False, error: str = "", status_code: int = 200) -> HTMLResponse:
    return templates.TemplateResponse(
        request, "config_viewer.html", page(request, nav="config-viewer", saved=saved, error=error), status_code=status_code
    )


@router.get("/config/viewer", response_class=HTMLResponse)
def viewer_settings_page(request: Request, saved: str = "") -> HTMLResponse:
    return _settings_page(request, saved=bool(saved))


@router.post("/config/viewer/tags/remove")
def analytics_tag_remove(request: Request, keyword: str = Form("")):
    store = request.app.state.store
    store.save_analytics_tags([tag for tag in store.load().analytics_tags if tag != keyword])
    return RedirectResponse("/config/viewer?saved=1", status_code=303)


@router.post("/config/viewer")
def viewer_settings_save(request: Request, open_mode: str = Form("dialog")):
    try:
        settings = ViewerSettings(open_mode=open_mode)  # type: ignore[arg-type]
    except ValueError:
        return _settings_page(request, error="Choose one of the three ways to open the quick view.", status_code=400)
    request.app.state.store.save_viewer(settings)
    return RedirectResponse("/config/viewer?saved=1", status_code=303)
