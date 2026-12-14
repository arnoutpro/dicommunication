"""Radiology exams per day: the settings page (Configuration > Exams per day) and "look now"."""

from __future__ import annotations

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError

from app.modality_history import ModalityHistorySettings
from app.routes._shared import _as_bool, _first_error, page, templates

router = APIRouter()


def _history(request: Request):
    return request.app.state.modality_history


def _settings_page(request: Request, *, settings: ModalityHistorySettings | None = None, flash: str = "", ok: bool = False, status_code: int = 200):
    history = _history(request)
    current = history.files.load_settings()
    state = history.files.load_state()
    queries = [query for query in request.app.state.store.list_saved_queries() if query.level == "STUDY"]
    return templates.TemplateResponse(
        request,
        "config_modality_history.html",
        page(
            request, nav="config-modality-history", settings=settings or current, state=state, queries=queries,
            running=history.running, next_due=history.next_due, flash=flash, flash_ok=ok,
        ),
        status_code=status_code,
    )


@router.get("/config/modality-history", response_class=HTMLResponse)
def settings_page(request: Request, saved: str = "", ran: str = ""):
    flash = "Saved." if saved else ("Done. See the last pass below." if ran else "")
    return _settings_page(request, flash=flash, ok=bool(flash))


@router.post("/config/modality-history")
def settings_save(
    request: Request,
    enabled: str | None = Form(None),
    query_id: str = Form(""),
    practice_code: str = Form("24_01"),
    interval_minutes: int = Form(60),
    max_per_run: int = Form(200),
    ignore_modalities: str = Form("SR, PR, KO"),
    days_shown: int = Form(30),
):
    history = _history(request)
    previous = history.files.load_settings()
    try:
        settings = ModalityHistorySettings(
            enabled=_as_bool(enabled), query_id=query_id.strip(), practice_code=practice_code,
            interval_minutes=interval_minutes, max_per_run=max_per_run, ignore_modalities=ignore_modalities,
            days_shown=days_shown, pause_ms=previous.pause_ms,
        )
    except ValidationError as exc:
        return _settings_page(request, settings=previous, flash=_first_error(exc), status_code=400)
    if settings.enabled and not settings.query_id:
        return _settings_page(request, settings=settings, flash="Pick a saved query first.", status_code=400)
    history.files.save_settings(settings)
    history.reset()
    return RedirectResponse("/config/modality-history?saved=1", status_code=303)


@router.post("/config/modality-history/run")
def look_now(request: Request):
    _history(request).run()
    return RedirectResponse("/config/modality-history?ran=1", status_code=303)
