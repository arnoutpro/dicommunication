"""Local AE, remote node, and virtual identity configuration pages."""

from __future__ import annotations

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse
from pydantic import ValidationError

from app.applog import log
from app.models import LocalAE, RemoteNode, VirtualAE
from app.node_report import build_report, report_filename
from app.node_test import test_remote
from app.retrieve import forget_detected
from app.routes._shared import _as_bool, _first_error, _href, page, templates

router = APIRouter()


def config_view(
    request: Request,
    *,
    page_id: str = "overview",
    editing: RemoteNode | None = None,
    editing_identity: VirtualAE | None = None,
    saved: str | None = None,
    error: str | None = None,
    status_code: int = 200,
):
    templates_by_page = {
        "overview": ("config.html", "config"),
        "local": ("config_local.html", "config-local"),
        "identities": ("config_identities.html", "config-identities"),
        "remotes": ("config_remotes.html", "config-remotes"),
    }
    template_name, nav = templates_by_page[page_id]
    return templates.TemplateResponse(
        request,
        template_name,
        page(
            request,
            nav=nav,
            editing=editing,
            editing_identity=editing_identity,
            saved=saved,
            error=error,
        ),
        status_code=status_code,
    )


@router.get("/config", response_class=HTMLResponse)
def config_page(
    request: Request,
    edit: str | None = None,
    identity: str | None = None,
    saved: str | None = None,
):
    if edit:
        return RedirectResponse(f"/config/remotes?edit={edit}", status_code=303)
    if identity:
        return RedirectResponse(f"/config/identities?edit={identity}", status_code=303)
    return config_view(request, page_id="overview", saved=saved)


@router.get("/config/local", response_class=HTMLResponse)
def config_local_page(request: Request, saved: str | None = None) -> HTMLResponse:
    return config_view(request, page_id="local", saved=saved)


@router.get("/config/identities", response_class=HTMLResponse)
def config_identities_page(
    request: Request,
    edit: str | None = None,
    saved: str | None = None,
) -> HTMLResponse:
    config = request.app.state.store.load()
    return config_view(
        request,
        page_id="identities",
        editing_identity=config.get_identity(edit),
        saved=saved,
    )


@router.get("/config/remotes", response_class=HTMLResponse)
def config_remotes_page(
    request: Request,
    edit: str | None = None,
    saved: str | None = None,
) -> HTMLResponse:
    config = request.app.state.store.load()
    return config_view(
        request,
        page_id="remotes",
        editing=config.get_remote(edit) if edit else None,
        saved=saved,
    )


@router.post("/config/local")
def save_local(
    request: Request,
    ae_title: str = Form(...),
    host: str = Form(...),
    hostname: str = Form(""),
    port: int = Form(...),
    timeout_seconds: float = Form(10),
    max_pdu: int = Form(16382),
    implementation_version: str = Form(""),
    station_ae_title: str = Form(""),
    mwl_scp_enabled: str | None = Form(None),
    storage_scp_enabled: str | None = Form(None),
    htj2k: str | None = Form(None),
    tls: str | None = Form(None),
    tls_cert_file: str = Form(""),
    tls_key_file: str = Form(""),
    tls_ca_file: str = Form(""),
    tls_require_client_cert: str | None = Form(None),
):
    try:
        local = LocalAE(
            ae_title=ae_title,
            host=host,
            hostname=hostname,
            port=port,
            timeout_seconds=timeout_seconds,
            max_pdu=max_pdu,
            implementation_version=implementation_version,
            station_ae_title=station_ae_title,
            mwl_scp_enabled=_as_bool(mwl_scp_enabled),
            storage_scp_enabled=_as_bool(storage_scp_enabled),
            htj2k=_as_bool(htj2k),
            tls=_as_bool(tls),
            tls_cert_file=tls_cert_file,
            tls_key_file=tls_key_file,
            tls_ca_file=tls_ca_file,
            tls_require_client_cert=_as_bool(tls_require_client_cert),
            listener_paused=request.app.state.store.load().local.listener_paused,  # not a form field: keep it as it is
        )
    except ValidationError as exc:
        return config_view(request, page_id="local", error=_first_error(exc), status_code=400)
    request.app.state.store.save_local(local)
    log.info(
        "Saved local AE %s on %s:%s (MWL SCP %s, SR C-STORE %s)",
        local.ae_title,
        local.host,
        local.port,
        "on" if local.mwl_scp_enabled else "off",
        "on" if local.storage_scp_enabled else "off",
    )
    request.app.state.mwl_scp.restart()
    return RedirectResponse("/config/local?saved=local", status_code=303)


LISTENER_RETURN_PAGES = {"/", "/config/local", "/config"}


@router.post("/config/local/listener")
def set_local_listener(request: Request, action: str = Form(...), next: str = Form("/config/local")):
    """Stop or start the local DICOM listener (MWL SCP / C-STORE) right now, so its port can be used by another program.

    The settings stay as they are: Stop only pauses the listener, Start brings it back.
    """
    if action not in {"pause", "resume"}:
        raise HTTPException(status_code=400, detail="action must be pause or resume")
    store = request.app.state.store
    local = store.load().local.model_copy(update={"listener_paused": action == "pause"})
    store.save_local(local)
    request.app.state.mwl_scp.restart()
    log.info("Local DICOM listener %s on %s:%s", "paused" if local.listener_paused else "resumed", local.host, local.port)
    return RedirectResponse(next if next in LISTENER_RETURN_PAGES else "/config/local", status_code=303)


@router.post("/config/remotes")
def add_or_update_remote(
    request: Request,
    name: str = Form(...),
    ae_title: str = Form(""),
    host: str = Form(""),
    hostname: str = Form(""),
    port: int = Form(...),
    notes: str = Form(""),
    remote_id: str = Form(""),
    kind: str = Form("other"),
    provides_mwl: str | None = Form(None),
    skip_health_check: str | None = Form(None),
    retrieve_method: str = Form("auto"),
    dicomweb_url: str = Form(""),
    dicomweb_authorization: str = Form(""),
    clear_dicomweb_authorization: str | None = Form(None),
    dicomweb_verify_tls: str | None = Form(None),
    query_method: str = Form("c-find"),
    store_method: str = Form("c-store"),
    tls: str | None = Form(None),
    tls_verify: str | None = Form(None),
    tls_check_hostname: str | None = Form(None),
    tls_ca_file: str = Form(""),
    tls_client_cert: str = Form(""),
    tls_client_key: str = Form(""),
):
    stored_authorization = ""
    if remote_id and not clear_dicomweb_authorization:
        previous = request.app.state.store.load().get_remote(remote_id)
        stored_authorization = previous.dicomweb_authorization if previous else ""
    try:
        remote = RemoteNode(
            name=name,
            ae_title=ae_title,
            host=host,
            hostname=hostname,
            port=port,
            notes=notes,
            kind=kind,  # type: ignore[arg-type]
            provides_mwl=_as_bool(provides_mwl),
            health_check=not _as_bool(skip_health_check),
            retrieve_method=retrieve_method,  # type: ignore[arg-type]
            dicomweb_url=dicomweb_url,
            # Never shown again, so an empty field keeps what is stored.
            dicomweb_authorization=dicomweb_authorization.strip() or stored_authorization,
            dicomweb_verify_tls=_as_bool(dicomweb_verify_tls),
            query_method=query_method,  # type: ignore[arg-type]
            store_method=store_method,  # type: ignore[arg-type]
            tls=_as_bool(tls),
            tls_verify=_as_bool(tls_verify) if tls else True,
            tls_check_hostname=_as_bool(tls_check_hostname) if tls else True,
            tls_ca_file=tls_ca_file,
            tls_client_cert=tls_client_cert,
            tls_client_key=tls_client_key,
        )
    except ValidationError as exc:
        config = request.app.state.store.load()
        editing = config.get_remote(remote_id) if remote_id else None
        return config_view(
            request,
            page_id="remotes",
            editing=editing,
            error=_first_error(exc),
            status_code=400,
        )
    if remote_id:
        try:
            request.app.state.store.update_remote(remote_id, remote)
        except KeyError:
            raise HTTPException(status_code=404, detail="Remote node not found") from None
        forget_detected()
        log.info("Updated remote %s (%s %s)", remote.name, remote.ae_title, remote.endpoint)
        return RedirectResponse("/config/remotes?saved=remote", status_code=303)
    request.app.state.store.add_remote(remote)
    log.info("Added remote %s (%s %s)", remote.name, remote.ae_title, remote.endpoint)
    return RedirectResponse("/config/remotes?saved=remote", status_code=303)


@router.post("/config/remotes/test", response_class=HTMLResponse)
def test_remote_node(
    request: Request,
    remote_id: str = Form(""),
    name: str = Form(""),
    ae_title: str = Form(""),
    host: str = Form(""),
    hostname: str = Form(""),
    port: str = Form(""),
    retrieve_method: str = Form("auto"),
    dicomweb_url: str = Form(""),
    dicomweb_authorization: str = Form(""),
    dicomweb_verify_tls: str | None = Form(None),
    tls: str | None = Form(None),
    tls_verify: str | None = Form(None),
    tls_check_hostname: str | None = Form(None),
    tls_ca_file: str = Form(""),
    tls_client_cert: str = Form(""),
    tls_client_key: str = Form(""),
):
    """Test a node from the form (before saving) or a saved node (its id only). Nothing is stored."""
    config = request.app.state.store.load()
    node = None
    problem = ""
    if ae_title.strip() or host.strip() or hostname.strip():
        try:
            node = RemoteNode(
                name=name.strip() or "Test node",
                ae_title=ae_title,
                host=host,
                hostname=hostname,
                port=int(port) if port.strip().isdigit() else 0,
                retrieve_method=retrieve_method,  # type: ignore[arg-type]
                dicomweb_url=dicomweb_url,
                # The form never has the stored value: a saved node being edited is tested with it.
                dicomweb_authorization=dicomweb_authorization.strip() or (
                    (config.get_remote(remote_id).dicomweb_authorization if remote_id and config.get_remote(remote_id) else "")
                ),
                dicomweb_verify_tls=_as_bool(dicomweb_verify_tls) if dicomweb_url.strip() else True,
                tls=_as_bool(tls),
                tls_verify=_as_bool(tls_verify) if tls else True,
                tls_check_hostname=_as_bool(tls_check_hostname) if tls else True,
                tls_ca_file=tls_ca_file,
                tls_client_cert=tls_client_cert,
                tls_client_key=tls_client_key,
            )
        except (ValidationError, ValueError) as exc:
            problem = _first_error(exc) if isinstance(exc, ValidationError) else str(exc)
    elif remote_id:
        node = config.get_remote(remote_id)
        problem = "" if node else "That remote node no longer exists."
    else:
        problem = "Fill in at least the AE Title, the address and the port first."
    if node is None:
        return templates.TemplateResponse(
            request, "partials/node_test.html", {"request": request, "problem": problem or "Nothing to test."}
        )
    scp = getattr(request.app.state, "mwl_scp", None)
    storage_ready = bool(scp and scp.running and config.local.storage_scp_enabled)
    outcome = test_remote(config.local, node, dest_ae=config.local.ae_title, storage_ready=storage_ready)
    log.info(
        "Tested remote %s (%s %s): %s",
        node.name, node.ae_title, node.endpoint,
        "; ".join(f"{check.name} {check.status}" for check in outcome.checks),
    )
    report_id = request.app.state.node_reports.add(report_filename(node), build_report(node, config.local, outcome))
    return templates.TemplateResponse(
        request, "partials/node_test.html", {"request": request, "node": node, "outcome": outcome, "report_id": report_id, "href": _href}
    )


@router.get("/config/remotes/test/report/{report_id}")
def node_test_report(request: Request, report_id: str):
    """The text report of a node test that was just run (kept in memory for a short while)."""
    found = request.app.state.node_reports.get(report_id)
    if found is None:
        return PlainTextResponse("That report is no longer available. Run the test again.", status_code=404)
    filename, text = found
    return PlainTextResponse(
        text,
        headers={"Content-Disposition": f'attachment; filename="{filename}"', "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"},
    )


@router.post("/config/remotes/{remote_id}/delete")
def delete_remote(request: Request, remote_id: str):
    request.app.state.store.delete_remote(remote_id)
    log.info("Deleted remote %s", remote_id)
    return RedirectResponse("/config/remotes?saved=deleted", status_code=303)


@router.post("/config/identities")
def add_or_update_identity(
    request: Request,
    name: str = Form(...),
    ae_title: str = Form(...),
    station_ae_title: str = Form(""),
    modality: str = Form(""),
    notes: str = Form(""),
    identity_id: str = Form(""),
):
    try:
        identity = VirtualAE(
            name=name,
            ae_title=ae_title,
            station_ae_title=station_ae_title,
            modality=modality,
            notes=notes,
        )
    except ValidationError as exc:
        config = request.app.state.store.load()
        editing_identity = config.get_identity(identity_id) if identity_id else None
        return config_view(
            request,
            page_id="identities",
            editing_identity=editing_identity,
            error=_first_error(exc),
            status_code=400,
        )
    if identity_id:
        try:
            request.app.state.store.update_identity(identity_id, identity)
        except KeyError:
            raise HTTPException(status_code=404, detail="Virtual local AE not found") from None
        log.info("Updated virtual AE %s (%s)", identity.name, identity.ae_title)
        return RedirectResponse("/config/identities?saved=identity", status_code=303)
    request.app.state.store.add_identity(identity)
    log.info("Added virtual AE %s (%s)", identity.name, identity.ae_title)
    return RedirectResponse("/config/identities?saved=identity", status_code=303)


@router.post("/config/identities/{identity_id}/delete")
def delete_identity(request: Request, identity_id: str):
    request.app.state.store.delete_identity(identity_id)
    log.info("Deleted virtual AE %s", identity_id)
    return RedirectResponse("/config/identities?saved=deleted", status_code=303)
