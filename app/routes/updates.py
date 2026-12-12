"""Update check: the settings page (Configuration > Updates) and "Check now". It only tells; nothing is downloaded."""

from __future__ import annotations

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.routes._shared import _as_bool, page, templates
from app.update_check import UpdateSettings

router = APIRouter()


def _page(request: Request, *, flash: str = "", ok: bool = False, status_code: int = 200):
    checker = request.app.state.update_checker
    return templates.TemplateResponse(
        request,
        "config_updates.html",
        page(
            request, nav="config-updates", settings=checker.files.load_settings(), state=checker.state,
            newer=checker.available(), flash=flash, flash_ok=ok,
        ),
        status_code=status_code,
    )


@router.get("/config/updates", response_class=HTMLResponse)
def updates_page(request: Request, saved: str = "", checked: str = ""):
    if checked:
        state = request.app.state.update_checker.state
        return _page(request, flash=state.error or "Checked.", ok=not state.error)
    return _page(request, flash="Saved." if saved else "", ok=bool(saved))


@router.post("/config/updates")
def updates_save(request: Request, enabled: str | None = Form(None)):
    checker = request.app.state.update_checker
    turned_on = _as_bool(enabled) and not checker.files.load_settings().enabled
    checker.files.save_settings(UpdateSettings(enabled=_as_bool(enabled)))
    if turned_on:
        checker.check_now()  # so the page answers at once instead of after the first tick
    return RedirectResponse("/config/updates?saved=1", status_code=303)


@router.post("/about/check-updates")
def about_check_updates(request: Request):
    """The button on the About page: asks once, even while the daily check is off, and comes back to About."""
    request.app.state.update_checker.check_now()
    return RedirectResponse("/about?update=checked", status_code=303)


@router.post("/config/updates/check")
def updates_check(request: Request):
    """An explicit click: checks once even while the daily check is off."""
    request.app.state.update_checker.check_now()
    return RedirectResponse("/config/updates?checked=1", status_code=303)
