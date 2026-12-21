"""FastAPI application: config screens, tool runner, and a small JSON API."""

from __future__ import annotations

import os
from collections.abc import Mapping
from contextlib import asynccontextmanager
from time import perf_counter

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles

from app import __version__
from app.applog import configure as configure_logging, log, should_skip_http_log
from app.import_session import ImportSessions
from app.auth import AuthState, UserStore, login_always_required, network_exposed
from app.audit import AuditLog
from app.auth_middleware import AuthMiddleware
from app.mwl_scp import WorklistSCP
from app.retention import RetentionSweeper
from app.security_settings import SecuritySettingsStore
from app.paths import package_dir
from app.health_monitor import HealthMonitor
from app.modality_history import ModalityHistory
from app.update_check import UpdateChecker
from app.node_report import ReportStore
from app.router_scheduler import RouterScheduler
from app.routes import anonymize, api, auth_pages, pixel_redact, image_edit, config, dicom_import, dicom_send, dicomweb, echo_board, health, lite, modality_history as modality_history_routes, logs, misc, route_rules, security_admin, send_image, settings_transfer, testbench, tools, updates, viewer, worklist
from app.security import SecurityMiddleware
from app.store import ConfigStore

BASE_DIR = package_dir()

LOOPBACK_BINDS = {"127.0.0.1", "localhost", "::1", "[::1]"}


def http_publish_note(environ: Mapping[str, str] | None = None) -> str | None:
    """Say which host address the UI was published on, for `docker compose logs`.

    A process inside a container cannot see its own host-side port mapping, so
    if Compose publishes the UI on loopback the app has no way to notice that a
    browser on another machine is being refused. Compose passes the address it
    used in DICOMM_HTTP_BIND purely so this line can be logged. Returns None
    when that is unset, which is every non-Compose run.
    """
    environ = os.environ if environ is None else environ
    bind = (environ.get("DICOMM_HTTP_BIND") or "").strip()
    if not bind:
        return None
    port = (environ.get("PORT") or "8080").strip() or "8080"
    if bind in LOOPBACK_BINDS:
        return (
            f"Web UI published on {bind}:{port} — reachable from the Docker host only. "
            "The UI has no login, so this is the default. To reach it from another "
            "machine, restart with DICOMM_HTTP_BIND=0.0.0.0 and put an authenticating "
            "reverse proxy in front of it."
        )
    return (
        f"Web UI published on {bind}:{port} — reachable from the network. "
        "The UI has no login; serve it through an authenticating reverse proxy."
    )


def create_app(store: ConfigStore | None = None) -> FastAPI:
    store = store or ConfigStore()
    scp = WorklistSCP(store)
    router_scheduler = RouterScheduler(store, scp)
    health_monitor = HealthMonitor(store)
    modality_history = ModalityHistory(store, scp)
    update_checker = UpdateChecker(store.data_dir, __version__)
    security_settings = SecuritySettingsStore(store.data_dir)
    retention = RetentionSweeper(store, security_settings)
    configure_logging(store.data_dir, store.load().logging)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        settings = store.load().logging
        configure_logging(store.data_dir, settings)
        log.info(
            "Dicommunication %s started (data dir %s, log level %s)",
            __version__,
            store.data_dir,
            settings.level,
        )
        publish_note = http_publish_note()
        if publish_note:
            log.info("%s", publish_note)
        scp.start()
        if scp.running:
            log.info("MWL SCP is listening")
        elif scp.last_error:
            log.warning("%s", scp.last_error)
        router_scheduler.start()
        log.info("Dicom Router scheduler started")
        health_monitor.start()
        modality_history.start()
        update_checker.start()
        retention.start()
        yield
        log.info("Dicommunication stopping")
        retention.stop()
        update_checker.stop()
        modality_history.stop()
        health_monitor.stop()
        router_scheduler.stop()
        scp.stop()

    app = FastAPI(
        title="Arnout.pro Dicommunication Tool",
        description="Low-code DICOM communication validator and PACS admin toolkit.",
        version=__version__,
        lifespan=lifespan,
        # No interactive API docs or schema in a shipped build: nothing in the
        # UI uses them, and they map every endpoint for whoever can reach it.
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.store = store
    app.state.mwl_scp = scp
    app.state.router_scheduler = router_scheduler
    app.state.health_monitor = health_monitor
    app.state.modality_history = modality_history
    app.state.update_checker = update_checker
    app.state.node_reports = ReportStore()
    app.state.import_sessions = ImportSessions(workdir=store.data_dir / "import_tmp")
    static_dir = BASE_DIR / "static"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        path = request.url.path
        started = perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            log.exception("%s %s failed", request.method, path)
            raise
        if not should_skip_http_log(path):
            duration_ms = round((perf_counter() - started) * 1000, 1)
            message = "%s %s -> %s (%.1f ms)" % (
                request.method,
                path,
                response.status_code,
                duration_ms,
            )
            if response.status_code >= 500:
                log.error(message)
            elif response.status_code >= 400:
                log.warning(message)
            else:
                log.debug(message)
        return response

    # Added last, so it runs first and also covers /static: refuses foreign
    # Host headers (DNS rebinding) and cross-site form posts (CSRF), and sets
    # the Content-Security-Policy and other headers. See app/security.py.
    auth_state = AuthState(users=UserStore(store.data_dir), exposed=network_exposed(), always=login_always_required())
    audit_log = AuditLog(store.data_dir)
    app.state.auth = auth_state
    app.state.audit = audit_log
    router_scheduler.audit = audit_log
    health_monitor.audit = audit_log
    modality_history.audit = audit_log
    app.state.import_sessions.audit = audit_log
    app.state.security_settings = security_settings
    app.state.retention = retention
    app.add_middleware(AuthMiddleware, state=auth_state, audit=audit_log)
    app.add_middleware(SecurityMiddleware)

    app.include_router(misc.router)
    app.include_router(auth_pages.router)
    app.include_router(logs.router)
    app.include_router(echo_board.router)
    app.include_router(health.router)
    app.include_router(modality_history_routes.router)
    app.include_router(updates.router)
    app.include_router(config.router)
    app.include_router(settings_transfer.router)
    app.include_router(security_admin.router)
    app.include_router(testbench.router)
    app.include_router(worklist.router)
    app.include_router(route_rules.router)
    app.include_router(lite.router)
    # anonymize.router's and pixel_redact.router's specific POST /tools/<id>/run
    # routes must be registered before tools.router's generic
    # POST /tools/{tool_id}/run catch-all, or the catch-all matches first and
    # swallows every request without any of the options these tools need.
    app.include_router(anonymize.router)
    app.include_router(pixel_redact.router)
    app.include_router(image_edit.router)
    app.include_router(viewer.router)
    app.include_router(dicom_send.router)
    app.include_router(send_image.router)
    app.include_router(dicom_import.router)
    app.include_router(dicomweb.router)
    app.include_router(tools.router)
    app.include_router(api.router)

    return app


app = create_app()
