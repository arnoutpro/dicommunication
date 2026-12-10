"""Health check, dashboard, about, and help pages."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse

from app import __version__
from app.echo_board import snapshot as echo_board_snapshot
from app.paths import package_dir
from app.routes._shared import page, templates

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "index.html",
        page(request, nav="home", echo_board=echo_board_snapshot(request.app.state.store)),
    )


@router.get("/about", response_class=HTMLResponse)
def about_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "about.html",
        page(request, nav="about", data_dir=str(request.app.state.store.data_dir)),
    )


MANUAL_FILENAME = "Dicommunication-manual.pdf"
# Used when this build does not carry the PDF itself. The hosted copy can be updated without a release.
MANUAL_ONLINE_URL = "https://pacsadministration.com/downloads/Dicommunication-User-Manual.pdf"


def manual_path():
    """Where the PDF manual ships: app/static/manual/ (carried by the installers and the Docker image)."""
    return package_dir() / "static" / "manual" / MANUAL_FILENAME


@router.get("/help", response_class=HTMLResponse)
def help_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "help.html",
        page(
            request,
            nav="help",
            data_dir=str(request.app.state.store.data_dir),
            manual_url=("/manual.pdf" if manual_path().is_file() else MANUAL_ONLINE_URL),
            manual_is_local=manual_path().is_file(),
        ),
    )


@router.get("/manual.pdf")
def manual_pdf():
    """The PDF manual, shown in the browser's PDF viewer. 404 when this build does not include it."""
    path = manual_path()
    if not path.is_file():
        return PlainTextResponse("This installation does not include the PDF manual.", status_code=404)
    return FileResponse(path, media_type="application/pdf", filename=MANUAL_FILENAME, content_disposition_type="inline")
