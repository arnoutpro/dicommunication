"""Node health: the status page, "check now", and the settings (Configuration > Node health)."""

from __future__ import annotations

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError

from app.health_monitor import HealthSettings, send_webhook
from app.routes._shared import _as_bool, _first_error, page, templates

router = APIRouter()


def _monitor(request: Request):
    return request.app.state.health_monitor


@router.get("/node-health", response_class=HTMLResponse)
def health_page(request: Request, checked: str = ""):
    monitor = _monitor(request)
    settings = monitor.files.load_settings()
    return templates.TemplateResponse(
        request,
        "health.html",
        page(request, nav="health", rows=monitor.snapshot(), settings=settings, running=monitor.running, next_due=monitor.next_due, checked=bool(checked)),
    )


@router.post("/node-health/run")
def health_run(request: Request):
    _monitor(request).check_all()
    return RedirectResponse("/node-health?checked=1", status_code=303)


def _settings_page(request: Request, *, settings: HealthSettings | None = None, flash: str = "", ok: bool = False, status_code: int = 200):
    current = _monitor(request).files.load_settings()
    return templates.TemplateResponse(
        request,
        "config_health.html",
        page(request, nav="config-health", settings=settings or current, has_webhook=bool(current.webhook_url), flash=flash, flash_ok=ok),
        status_code=status_code,
    )


@router.get("/config/node-health", response_class=HTMLResponse)
def health_settings_page(request: Request, saved: str = ""):
    return _settings_page(request, flash="Saved." if saved else "", ok=bool(saved))


@router.post("/config/node-health")
def health_settings_save(
    request: Request,
    enabled: str | None = Form(None),
    interval_minutes: int = Form(5),
    failures_before_alert: int = Form(2),
    notify_recovery: str | None = Form(None),
    webhook_url: str = Form(""),
    clear_webhook_url: str | None = Form(None),
    webhook_verify_tls: str | None = Form(None),
):
    monitor = _monitor(request)
    previous = monitor.files.load_settings()
    kept = "" if clear_webhook_url else previous.webhook_url  # never shown again: an empty field keeps what is stored
    try:
        settings = HealthSettings(
            enabled=_as_bool(enabled),
            interval_minutes=interval_minutes,
            failures_before_alert=failures_before_alert,
            notify_recovery=_as_bool(notify_recovery),
            webhook_url=webhook_url.strip() or kept,
            webhook_verify_tls=_as_bool(webhook_verify_tls),
        )
    except ValidationError as exc:
        return _settings_page(request, settings=previous, flash=_first_error(exc), status_code=400)
    monitor.files.save_settings(settings)
    monitor.reset()
    return RedirectResponse("/config/node-health?saved=1", status_code=303)


@router.post("/config/node-health/test-webhook")
def health_test_webhook(request: Request):
    settings = _monitor(request).files.load_settings()
    error = send_webhook(settings, "Dicommunication: this is a test message from Node health.", state="test")
    if error:
        return _settings_page(request, flash=f"The test message was not delivered: {error}", status_code=502)
    return _settings_page(request, flash="The test message was delivered.", ok=True)
