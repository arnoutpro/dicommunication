"""Health check, dashboard, about pages, and the PDF manual (Help)."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse

from app import __version__
from app.dashboard import build_dashboard
from app.echo_board import snapshot as echo_board_snapshot
from app.paths import package_dir
from app.routes._shared import page, templates
from app.update_check import is_newer

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request) -> HTMLResponse:
    echo_board = echo_board_snapshot(request.app.state.store)
    return templates.TemplateResponse(
        request,
        "index.html",
        page(request, nav="home", echo_board=echo_board, dash=build_dashboard(request, echo_board)),
    )


@router.get("/about", response_class=HTMLResponse)
def about_page(request: Request, update: str = "") -> HTMLResponse:
    checker = request.app.state.update_checker
    state = checker.state
    # After a click on "Check for updates" the answer is shown even while the daily check is off.
    result = None
    if update:
        if state.error:
            result = ("fail", state.error)
        elif is_newer(state.latest_version, checker.current_version):
            result = ("ok", f"v{state.latest_version} is available.")
        elif state.latest_version:
            result = ("ok", f"This is the latest release (v{state.latest_version}).")
    return templates.TemplateResponse(
        request,
        "about.html",
        page(
            request, nav="about", data_dir=str(request.app.state.store.data_dir),
            update_state=state, update_result=result, update_newer=is_newer(state.latest_version, checker.current_version),
        ),
    )


MANUAL_FILENAME = "Dicommunication-manual.pdf"
# Used when this build does not carry the PDF itself. The hosted copy can be updated without a release.
MANUAL_ONLINE_URL = "https://pacsadministration.com/downloads/Dicommunication-User-Manual.pdf"


def manual_path():
    """Where the PDF manual ships: app/static/manual/ (carried by the installers and the Docker image)."""
    return package_dir() / "static" / "manual" / MANUAL_FILENAME


@router.get("/help")
def help_page() -> RedirectResponse:
    """Help is the PDF manual. Kept so old bookmarks and links still work."""
    return RedirectResponse("/manual.pdf", status_code=307)


@router.get("/manual.pdf")
def manual_pdf():
    """The PDF manual, shown in the browser's PDF viewer: the copy this build ships, else the hosted one."""
    path = manual_path()
    if not path.is_file():
        return RedirectResponse(MANUAL_ONLINE_URL, status_code=307)
    return FileResponse(path, media_type="application/pdf", filename=MANUAL_FILENAME, content_disposition_type="inline")
