"""HL7 send, PDF-to-DICOM, advanced C-FIND, and the generic tool routes."""

from __future__ import annotations

import json
from typing import Any
from urllib.parse import urlencode

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from pydantic import ValidationError

from app.applog import log
from app.fs_dialog import dialogs_available, pick_directory, pick_zip_file
from app.hl7 import DEFAULT_PORT, display_hl7, sample_adt_a01, sample_orm_o01, sample_oru_r01
from app.models import Hl7Destination, Hl7Message, RemoteNode, SavedQuery, ToolResult
from app.pdf_dicom import (
    CollectError,
    DEFAULT_MODALITY,
    MAX_FILES,
    MAX_PDF_BYTES,
    MAX_ZIP_BYTES,
    MODALITY_SUGGESTIONS,
    is_pdf_filename,
    list_directory_pdfs,
)
from app.routes._shared import _as_bool, _first_error, _href, _hx, execute_tool, page, templates
from app.routes.anonymize import _anonymize_page
from app.routes.pixel_redact import _pixel_redact_page
from app.routes.dicom_send import dicom_send_page
from app.routes.send_image import _send_image_page
from app.shell import display_tool_name
from app.tools import get_tool
from app.tools.find_advanced import COUNT_MAX_RECORDS
from app.tools.find_keys import (
    catalog_payload,
    column_labels,
    extra_rows,
    is_extra_keyword,
    options_from_form,
    search_dictionary,
    tag_catalog,
)

router = APIRouter()


def _upload_filename(upload: UploadFile | None) -> str:
    raw = (getattr(upload, "filename", None) or "").replace("\\", "/").strip()
    return raw.rsplit("/", 1)[-1] if raw else ""


def _read_upload(upload: UploadFile | None, limit: int) -> bytes | None:
    if upload is None or not _upload_filename(upload):
        return None
    return upload.file.read(limit + 1)


def _pdf_store_options(
    *,
    patient_name: str,
    patient_id: str,
    accession_number: str,
    study_description: str,
    document_title: str,
    directory: str,
    same_study: bool,
    send: bool,
    pdfs: list[UploadFile] | None,
    zip_file: UploadFile | None,
    folder: list[UploadFile] | None,
    generate_name: bool = False,
    generate_id: bool = False,
    unique_patient: bool = False,
    generate_accession: bool = False,
    generate_study_description: bool = False,
    generate_document_title: bool = False,
    modality: str = DEFAULT_MODALITY,
) -> dict[str, Any]:
    items: list[dict[str, Any]] = []
    accepted = 0
    for upload in list(pdfs or []) + list(folder or []):
        name = _upload_filename(upload) or "document.pdf"
        if not is_pdf_filename(name):
            items.append({"filename": name, "skip": "not-pdf", "origin": "upload"})
            continue
        if accepted >= MAX_FILES:
            # collect_pdfs enforces the same cap, but only after every upload has
            # been read. Stop pulling bytes here so a request with hundreds of
            # large PDFs cannot pin MAX_PDF_BYTES x N in memory before it fails.
            items.append({"filename": name, "skip": "too-many", "origin": "upload"})
            continue
        data = _read_upload(upload, MAX_PDF_BYTES)
        if data is None:
            continue
        accepted += 1
        items.append(
            {
                "filename": name,
                "content": data,
                "origin": "upload",
            }
        )
    options: dict[str, Any] = {
        "patient_name": patient_name,
        "patient_id": patient_id,
        "accession_number": accession_number,
        "study_description": study_description,
        "document_title": document_title,
        "modality": modality,
        "directory": directory,
        "same_study": same_study,
        "send": send,
        "generate_name": generate_name,
        "generate_id": generate_id,
        "unique_patient": unique_patient,
        "generate_accession": generate_accession,
        "generate_study_description": generate_study_description,
        "generate_document_title": generate_document_title,
        "pdfs": items,
    }
    zip_bytes = _read_upload(zip_file, MAX_ZIP_BYTES)
    if zip_bytes is not None:
        options["zip_bytes"] = zip_bytes
    return options


HL7_SAMPLES = {"adt": sample_adt_a01, "orm": sample_orm_o01, "oru": sample_oru_r01}


def _hl7_page(
    request: Request,
    *,
    result: ToolResult | None = None,
    error: str | None = None,
    saved: str | None = None,
    host: str = "",
    port: str = "",
    message: str = "",
    mllp: bool = True,
    save_name: str = "",
    remote_id: str = "",
    # Off by default: each one rewrites the message, so it's a deliberate choice.
    new_control_id: bool = False,
    change_order: bool = False,
    obr_reason_ce: bool = False,
    obr_in_progress: bool = False,
    orc_control: str = "SC",
    obr_status: str = "SC",
    orc_status: str = "",
    obr_reason_code: str = "",
    obr_reason_text: str = "",
    msh_names: bool = False,
    msh_sending_app: str = "",
    msh_sending_facility: str = "",
    msh_receiving_app: str = "",
    msh_receiving_facility: str = "",
    accession: str = "",
    patient_id: str = "",
    destination_id: str = "",
    status_code: int = 200,
):
    tool = get_tool("hl7-send")
    if not message:
        message = display_hl7(
            sample_adt_a01(sending_app=request.app.state.store.load().local.ae_title)
        )
    return templates.TemplateResponse(
        request,
        tool.template,
        page(
            request,
            nav="tools",
            tool=tool,
            tool_id=tool.id,
            result=result,
            error=error,
            saved=saved,
            messages=request.app.state.store.list_hl7_messages(),
            hl7_host=host,
            hl7_port=str(port or DEFAULT_PORT),
            hl7_message=message,
            hl7_mllp=mllp,
            hl7_save_name=save_name,
            hl7_new_control_id=new_control_id,
            hl7_change_order=change_order,
            hl7_obr_reason_ce=obr_reason_ce,
            hl7_obr_in_progress=obr_in_progress,
            hl7_orc_control=orc_control,
            hl7_obr_status=obr_status,
            hl7_orc_status=orc_status,
            hl7_obr_reason_code=obr_reason_code,
            hl7_obr_reason_text=obr_reason_text,
            hl7_msh_names=msh_names,
            hl7_msh_sending_app=msh_sending_app,
            hl7_msh_sending_facility=msh_sending_facility,
            hl7_msh_receiving_app=msh_receiving_app,
            hl7_msh_receiving_facility=msh_receiving_facility,
            hl7_accession=accession,
            hl7_patient_id=patient_id,
            hl7_destinations=request.app.state.store.list_hl7_destinations(),
            hl7_destination_id=destination_id,
            remote_id=remote_id,
        ),
        status_code=status_code,
    )


@router.post("/tools/hl7-send/run")
def hl7_send_run(
    request: Request,
    host: str = Form(""),
    port: str = Form(str(DEFAULT_PORT)),
    message: str = Form(""),
    mllp: str = Form("mllp"),
    remote_id: str = Form(""),
    name: str = Form(""),
    new_control_id: str | None = Form(None),
    change_order: str | None = Form(None),
    obr_reason_ce: str | None = Form(None),
    obr_in_progress: str | None = Form(None),
    orc_control: str = Form("SC"),
    obr_status: str = Form("SC"),
    orc_status: str = Form(""),
    obr_reason_code: str = Form(""),
    obr_reason_text: str = Form(""),
    msh_names: str | None = Form(None),
    msh_sending_app: str = Form(""),
    msh_sending_facility: str = Form(""),
    msh_receiving_app: str = Form(""),
    msh_receiving_facility: str = Form(""),
    accession: str = Form(""),
    patient_id: str = Form(""),
):
    options = {
        "host": host,
        "port": port,
        "message": message,
        "mllp": mllp,
        "new_control_id": _as_bool(new_control_id),
        "change_order": _as_bool(change_order),
        "obr_reason_ce": _as_bool(obr_reason_ce),
        "obr_in_progress": _as_bool(obr_in_progress),
        "orc_control": orc_control,
        "obr_status": obr_status,
        "orc_status": orc_status,
        "obr_reason_code": obr_reason_code,
        "obr_reason_text": obr_reason_text,
        "msh_names": _as_bool(msh_names),
        "msh_sending_app": msh_sending_app,
        "msh_sending_facility": msh_sending_facility,
        "msh_receiving_app": msh_receiving_app,
        "msh_receiving_facility": msh_receiving_facility,
        "accession": accession,
        "patient_id": patient_id,
    }
    try:
        result = execute_tool(request, "hl7-send", remote_id or None, options)
    except HTTPException as exc:
        failure = ToolResult(
            tool_id="hl7-send",
            tool_name="HL7 send",
            ok=False,
            summary=str(exc.detail),
        )
        if _hx(request):
            return templates.TemplateResponse(
                request,
                "partials/result.html",
                {"request": request, "result": failure, "display_tool_name": display_tool_name},
                status_code=exc.status_code,
            )
        return _hl7_page(
            request,
            result=failure,
            host=host,
            port=port,
            message=display_hl7(message),
            mllp=mllp != "raw",
            save_name=name,
            remote_id=remote_id,
            new_control_id=_as_bool(new_control_id),
            change_order=_as_bool(change_order),
            obr_reason_ce=_as_bool(obr_reason_ce),
            obr_in_progress=_as_bool(obr_in_progress),
            orc_control=orc_control,
            obr_status=obr_status,
            orc_status=orc_status,
            obr_reason_code=obr_reason_code,
            obr_reason_text=obr_reason_text,
            msh_names=_as_bool(msh_names),
            msh_sending_app=msh_sending_app,
            msh_sending_facility=msh_sending_facility,
            msh_receiving_app=msh_receiving_app,
            msh_receiving_facility=msh_receiving_facility,
            accession=accession,
            patient_id=patient_id,
            status_code=exc.status_code,
        )
    if _hx(request):
        return templates.TemplateResponse(
            request,
            "partials/result.html",
            {"request": request, "result": result, "display_tool_name": display_tool_name},
        )
    return _hl7_page(
        request,
        result=result,
        host=host,
        port=port,
        message=display_hl7(message),
        mllp=mllp != "raw",
        save_name=name,
        remote_id=remote_id,
        new_control_id=_as_bool(new_control_id),
        change_order=_as_bool(change_order),
        obr_reason_ce=_as_bool(obr_reason_ce),
        obr_in_progress=_as_bool(obr_in_progress),
        orc_control=orc_control,
        obr_status=obr_status,
        orc_status=orc_status,
        obr_reason_code=obr_reason_code,
        obr_reason_text=obr_reason_text,
        msh_names=_as_bool(msh_names),
        msh_sending_app=msh_sending_app,
        msh_sending_facility=msh_sending_facility,
        msh_receiving_app=msh_receiving_app,
        msh_receiving_facility=msh_receiving_facility,
        accession=accession,
        patient_id=patient_id,
    )


@router.post("/tools/hl7-send/messages")
def save_hl7_message(
    request: Request,
    name: str = Form(""),
    message: str = Form(""),
    host: str = Form(""),
    port: str = Form(""),
    mllp: str = Form("mllp"),
    remote_id: str = Form(""),
):
    try:
        entry = Hl7Message(name=name, body=message)
    except ValidationError as exc:
        return _hl7_page(
            request,
            error=_first_error(exc),
            host=host,
            port=port,
            message=display_hl7(message) if message.strip() else "",
            mllp=mllp != "raw",
            save_name=name,
            remote_id=remote_id,
            status_code=400,
        )
    saved = request.app.state.store.add_hl7_message(entry)
    log.info("Saved HL7 draft %s", saved.name)
    # Keep the destination too, not just the message.
    query = urlencode(
        {"load": saved.id, "saved": 1, "host": host, "port": port, "mllp": mllp, "remote_id": remote_id}
    )
    return RedirectResponse(f"/tools/hl7-send?{query}", status_code=303)


@router.post("/tools/hl7-send/destinations")
def save_hl7_destination(
    request: Request,
    destination_name: str = Form(""),
    host: str = Form(""),
    port: str = Form(str(DEFAULT_PORT)),
    mllp: str = Form("mllp"),
    remote_id: str = Form(""),
    message: str = Form(""),
    name: str = Form(""),
    msh_sending_app: str = Form(""),
    msh_sending_facility: str = Form(""),
    msh_receiving_app: str = Form(""),
    msh_receiving_facility: str = Form(""),
    accession: str = Form(""),
    patient_id: str = Form(""),
):
    host = host.strip()
    if not host and remote_id:
        node = next((item for item in request.app.state.store.load().remotes if item.id == remote_id), None)
        host = node.connect_host if node else ""
    page = dict(
        host=host,
        port=port,
        message=display_hl7(message) if message.strip() else "",
        mllp=mllp != "raw",
        save_name=name,
        remote_id=remote_id,
        msh_names=any(
            v.strip() for v in (msh_sending_app, msh_sending_facility, msh_receiving_app, msh_receiving_facility)
        ),
        msh_sending_app=msh_sending_app,
        msh_sending_facility=msh_sending_facility,
        msh_receiving_app=msh_receiving_app,
        msh_receiving_facility=msh_receiving_facility,
        accession=accession,
        patient_id=patient_id,
    )
    try:
        entry = Hl7Destination(
            name=destination_name,
            host=host,
            port=int(port),
            mllp=mllp != "raw",
            sending_app=msh_sending_app,
            sending_facility=msh_sending_facility,
            receiving_app=msh_receiving_app,
            receiving_facility=msh_receiving_facility,
        )
    except (ValidationError, ValueError) as exc:
        text = _first_error(exc) if isinstance(exc, ValidationError) else "Port must be a number between 1 and 65535."
        return _hl7_page(
            request,
            error=f"Destination not saved: {text}. Give it a name and a host.",
            status_code=400,
            **page,
        )
    stored = request.app.state.store.save_hl7_destination(entry)
    log.info("Saved HL7 destination %s", stored.name)
    return _hl7_page(request, saved="destination", destination_id=stored.id, **page)


@router.post("/tools/hl7-send/destinations/delete")
def delete_hl7_destination(request: Request, destination_id: str = Form("")):
    request.app.state.store.delete_hl7_destination(destination_id)
    log.info("Deleted HL7 destination %s", destination_id)
    return RedirectResponse("/tools/hl7-send?saved=destination-deleted", status_code=303)


@router.post("/tools/hl7-send/messages/{message_id}/delete")
def delete_hl7_message(request: Request, message_id: str):
    request.app.state.store.delete_hl7_message(message_id)
    log.info("Deleted HL7 draft %s", message_id)
    return RedirectResponse("/tools/hl7-send?saved=deleted", status_code=303)


def _find_advanced_extras(
    request: Request, result: ToolResult | None, level: str = "STUDY"
) -> dict[str, Any]:
    records = result.records if result else []
    columns = [key for key in (list(records[0].keys()) if records else []) if key != "sr_items"]
    resolved = level
    kind = "table"
    truncated = False
    record_count = len(records)
    if result:
        for step in result.steps:
            step_level = step.details.get("level")
            if step_level:
                resolved = str(step_level)
            step_kind = step.details.get("kind")
            if step_kind:
                kind = str(step_kind)
            if step.details.get("truncated"):
                truncated = True
                count = step.details.get("count")
                if isinstance(count, int):
                    record_count = count
    labels = dict(zip(columns, column_labels(columns)))
    labels.update(
        {
            "DocumentTitle": "Document Title",
            "Findings": "Findings",
            "Impression": "Impression",
            "CompletionFlag": "Completion Flag",
            "VerificationFlag": "Verification Flag",
            "SOPClass": "SOP Class",
            "sr_text": "Report text",
        }
    )
    config = request.app.state.store.load()
    scp = getattr(request.app.state, "mwl_scp", None)
    return {
        "find_catalog": catalog_payload(),
        "find_level": resolved,
        "find_kind": kind,
        "find_truncated": truncated,
        "find_record_count": record_count,
        "find_cap_ceiling": COUNT_MAX_RECORDS,
        "find_labels": labels,
        "find_columns": columns,
        "storage_scp_enabled": config.local.storage_scp_enabled,
        "storage_scp_running": bool(scp and scp.running and config.local.storage_scp_enabled),
        "listen_ae": config.local.ae_title,
        "listen_port": config.local.port,
    }


def _query_snapshot(form: Any) -> dict[str, Any] | None:
    """The submitted Analytics form, as a saved query would keep it.

    None for follow-up runs (SR series, report text): those continue from a
    result, and the query worth saving is the one that produced it.
    """
    if str(form.get("follow") or "").strip():
        return None
    values = {
        key[len("key_"):]: str(value).strip()
        for key, value in form.multi_items()
        if key.startswith("key_") and str(value).strip()
    }
    preset = str(form.get("date_preset") or "")
    return {
        "remote_id": str(form.get("remote_id") or ""),
        "identity_id": str(form.get("identity_id") or ""),
        "level": options_from_form(form)["level"],
        "include": [str(item) for item in form.getlist("include") if item],
        "values": values,
        # A preset only counts if the date is still the one it produced.
        "date_preset": preset if values.get("StudyDate") else "",
        "sr_include_findings": bool(form.get("sr_include_findings")),
        "sr_include_impression": bool(form.get("sr_include_impression")),
        "saved_name": str(form.get("saved_query_name") or ""),
    }


def _save_query_extras(result: ToolResult | None, snapshot: dict[str, Any] | None) -> dict[str, Any]:
    """What the result's "Save this query" form needs: only after a query that worked."""
    if not (result and result.ok and snapshot):
        return {}
    fields = {key: value for key, value in snapshot.items() if key != "saved_name"}
    return {"find_query_json": json.dumps(fields), "find_saved_name": snapshot.get("saved_name", "")}


def _c_find_advanced_page(
    request: Request,
    *,
    result: ToolResult | None = None,
    remote_id: str = "",
    identity_id: str = "",
    level: str = "STUDY",
    status_code: int = 200,
    nav: str = "tools",
    saved_query: SavedQuery | None = None,
    query_snapshot: dict[str, Any] | None = None,
):
    tool = get_tool("c-find-advanced")
    # Tags a saved query added beyond the form's own list: shown as rows to edit.
    extra_keywords = (
        [kw for kw in [*saved_query.include, *saved_query.values] if is_extra_keyword(kw)] if saved_query else []
    )
    find_extra_rows = (
        extra_rows(extra_keywords, saved_query.include, saved_query.values) if saved_query else []
    )
    if not saved_query:
        # A blank form starts with the tags saved as presets, ticked to be returned.
        preset_tags = request.app.state.store.load().analytics_tags
        find_extra_rows = extra_rows(preset_tags, preset_tags, {})
    return templates.TemplateResponse(
        request,
        tool.template,
        page(
            request,
            nav=nav,
            tool=tool,
            tool_id=tool.id,
            result=result,
            remote_id=remote_id,
            identity_id=identity_id,
            saved_query=saved_query,
            find_extra_rows=find_extra_rows,
            find_extra_keywords=[row["keyword"] for row in find_extra_rows],
            **_find_advanced_extras(request, result, level),
            **_save_query_extras(result, query_snapshot),
        ),
        status_code=status_code,
    )


def _pdf_store_page(
    request: Request,
    *,
    result: ToolResult | None = None,
    remote_id: str = "",
    identity_id: str = "",
    patient_name: str = "",
    patient_id: str = "",
    accession_number: str = "",
    study_description: str = "",
    document_title: str = "",
    directory: str = "",
    same_study: bool = True,
    send: bool | None = None,
    generate_name: bool = False,
    generate_id: bool = False,
    unique_patient: bool = False,
    generate_accession: bool = False,
    generate_study_description: bool = False,
    generate_document_title: bool = True,
    modality: str = DEFAULT_MODALITY,
    scan: dict | None = None,
    status_code: int = 200,
):
    tool = get_tool("pdf-store")
    config = request.app.state.store.load()
    if send is None:
        send = bool(config.dicom_remotes)
    return templates.TemplateResponse(
        request,
        tool.template,
        page(
            request,
            nav="tools",
            tool=tool,
            tool_id=tool.id,
            result=result,
            remote_id=remote_id,
            identity_id=identity_id,
            patient_name=patient_name,
            patient_id=patient_id,
            accession_number=accession_number,
            study_description=study_description,
            document_title=document_title,
            directory=directory,
            same_study=same_study,
            send=send,
            generate_name=generate_name,
            generate_id=generate_id,
            unique_patient=unique_patient,
            generate_accession=generate_accession,
            generate_study_description=generate_study_description,
            generate_document_title=generate_document_title,
            modality=modality,
            modality_suggestions=MODALITY_SUGGESTIONS,
            scan=scan,
            dialogs_available=dialogs_available(),
        ),
        status_code=status_code,
    )


@router.post("/tools/pdf-store/run")
def pdf_store_run(
    request: Request,
    remote_id: str = Form(""),
    identity_id: str = Form(""),
    patient_name: str = Form(""),
    patient_id: str = Form(""),
    accession_number: str = Form(""),
    study_description: str = Form(""),
    document_title: str = Form(""),
    directory: str = Form(""),
    same_study: str | None = Form(None),
    send: str | None = Form(None),
    generate_name: str | None = Form(None),
    generate_id: str | None = Form(None),
    unique_patient: str | None = Form(None),
    generate_accession: str | None = Form(None),
    generate_study_description: str | None = Form(None),
    generate_document_title: str | None = Form(None),
    modality: str = Form(DEFAULT_MODALITY),
    pdfs: list[UploadFile] = File(default=[]),
    zip_file: UploadFile | None = File(default=None),
    folder: list[UploadFile] = File(default=[]),
):
    options = _pdf_store_options(
        patient_name=patient_name,
        patient_id=patient_id,
        accession_number=accession_number,
        study_description=study_description,
        document_title=document_title,
        directory=directory,
        same_study=_as_bool(same_study),
        send=_as_bool(send),
        generate_name=_as_bool(generate_name),
        generate_id=_as_bool(generate_id),
        unique_patient=_as_bool(unique_patient),
        generate_accession=_as_bool(generate_accession),
        generate_study_description=_as_bool(generate_study_description),
        generate_document_title=_as_bool(generate_document_title),
        modality=modality,
        pdfs=pdfs,
        zip_file=zip_file,
        folder=folder,
    )
    try:
        result = execute_tool(request, "pdf-store", remote_id or None, options, identity_id or None)
    except HTTPException as exc:
        failure = ToolResult(
            tool_id="pdf-store",
            tool_name="PDF to DICOM",
            ok=False,
            summary=str(exc.detail),
        )
        if _hx(request):
            return templates.TemplateResponse(
                request,
                "partials/result.html",
                {"request": request, "result": failure, "display_tool_name": display_tool_name},
                status_code=exc.status_code,
            )
        return _pdf_store_page(
            request,
            result=failure,
            remote_id=remote_id,
            identity_id=identity_id,
            patient_name=patient_name,
            patient_id=patient_id,
            accession_number=accession_number,
            study_description=study_description,
            document_title=document_title,
            directory=directory,
            same_study=_as_bool(same_study),
            send=_as_bool(send),
            generate_name=_as_bool(generate_name),
            generate_id=_as_bool(generate_id),
            unique_patient=_as_bool(unique_patient),
            generate_accession=_as_bool(generate_accession),
            generate_study_description=_as_bool(generate_study_description),
            generate_document_title=_as_bool(generate_document_title),
            modality=modality,
            status_code=exc.status_code,
        )
    if _hx(request):
        return templates.TemplateResponse(
            request,
            "partials/result.html",
            {"request": request, "result": result, "display_tool_name": display_tool_name},
        )
    return _pdf_store_page(
        request,
        result=result,
        remote_id=remote_id,
        identity_id=identity_id,
        patient_name=patient_name,
        patient_id=patient_id,
        accession_number=accession_number,
        study_description=study_description,
        document_title=document_title,
        directory=directory,
        same_study=_as_bool(same_study),
        send=_as_bool(send),
        generate_name=_as_bool(generate_name),
        generate_id=_as_bool(generate_id),
        unique_patient=_as_bool(unique_patient),
        generate_accession=_as_bool(generate_accession),
        generate_study_description=_as_bool(generate_study_description),
        generate_document_title=_as_bool(generate_document_title),
        modality=modality,
    )


@router.post("/tools/pdf-store/scan")
def pdf_store_scan(request: Request, directory: str = Form("")):
    from app.access import FOLDER_DENIED, folder_allowed

    try:
        if not folder_allowed(request, directory):
            raise CollectError(FOLDER_DENIED)
        scan = list_directory_pdfs(directory)
    except CollectError as exc:
        scan = {"ok": False, "error": str(exc), "files": [], "pdf_count": 0}
    if _hx(request) or request.headers.get("HX-Request") == "true":
        return templates.TemplateResponse(
            request,
            "partials/pdf_scan.html",
            {"request": request, "scan": scan},
        )
    return scan


@router.get("/api/tools/pdf-store/scan")
def api_pdf_store_scan(request: Request, directory: str = ""):
    from app.access import FOLDER_DENIED, folder_allowed

    if not folder_allowed(request, directory):
        raise HTTPException(status_code=403, detail=FOLDER_DENIED)
    try:
        return list_directory_pdfs(directory)
    except CollectError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/api/fs/pick-directory")
def api_pick_directory(purpose: str = "pdf"):
    if not dialogs_available():
        raise HTTPException(
            status_code=503,
            detail="No desktop folder dialog in this session. Type the path instead.",
        )
    path = pick_directory(purpose)
    if not path:
        raise HTTPException(status_code=400, detail="No folder selected.")
    return {"path": path}


@router.post("/api/fs/pick-zip")
def api_pick_zip():
    if not dialogs_available():
        raise HTTPException(
            status_code=503,
            detail="No desktop file dialog in this session. Type the path instead.",
        )
    path = pick_zip_file()
    if not path:
        raise HTTPException(status_code=400, detail="No file selected.")
    return {"path": path}


@router.get("/tools/{tool_id}", response_class=HTMLResponse)
def tool_page(
    request: Request,
    tool_id: str,
    load: str | None = None,
    saved: str | None = None,
) -> HTMLResponse:
    try:
        tool = get_tool(tool_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if tool_id == "hl7-send":
        host = request.query_params.get("host", "")
        port = request.query_params.get("port", str(DEFAULT_PORT))
        message = ""
        save_name = ""
        extra: dict[str, Any] = {}
        picked = request.query_params.get("destination", "")
        dest = request.app.state.store.get_hl7_destination(picked) if picked else None
        if dest:
            host, port = dest.host, str(dest.port)
            extra = dict(
                destination_id=dest.id,
                msh_names=dest.has_names,
                msh_sending_app=dest.sending_app,
                msh_sending_facility=dest.sending_facility,
                msh_receiving_app=dest.receiving_app,
                msh_receiving_facility=dest.receiving_facility,
            )
        if load:
            stored = request.app.state.store.get_hl7_message(load)
            if stored:
                message = display_hl7(stored.body)
                save_name = stored.name
        sample = request.query_params.get("sample", "")
        if sample in HL7_SAMPLES and not message:
            message = display_hl7(
                HL7_SAMPLES[sample](sending_app=request.app.state.store.load().local.ae_title)
            )
        return _hl7_page(
            request,
            saved=saved,
            host=host,
            port=port,
            message=message,
            mllp=(dest.mllp if dest else request.query_params.get("mllp", "mllp") != "raw"),
            save_name=save_name,
            remote_id=request.query_params.get("remote_id", ""),
            **extra,
        )
    if tool_id == "pdf-store":
        return _pdf_store_page(request)
    if tool_id == "c-find-advanced":
        saved_id = request.query_params.get("saved", "")
        saved_query = request.app.state.store.get_saved_query(saved_id) if saved_id else None
        if saved_query is None:
            return _c_find_advanced_page(request)
        return _c_find_advanced_page(
            request,
            remote_id=saved_query.remote_id,
            identity_id=saved_query.identity_id,
            level=saved_query.level,
            saved_query=saved_query,
        )
    if tool_id == "anonymize":
        return _anonymize_page(request)
    if tool_id == "dicom-pixel-redact":
        return _pixel_redact_page(request)
    if tool_id == "dicom-send":
        return dicom_send_page(request)
    if tool_id == "send-image":
        return _send_image_page(request)
    return templates.TemplateResponse(
        request,
        tool.template,
        page(
            request, nav="tools", tool=tool, tool_id=tool.id, result=None,
            # Links such as the dashboard's per-node PING / C-ECHO open the tool
            # with that node already selected.
            remote_id=request.query_params.get("remote_id", ""),
        ),
    )


@router.post("/tools/c-find-advanced/run")
async def c_find_advanced_run(request: Request):
    form = await request.form()
    remote_id = str(form.get("remote_id") or "")
    identity_id = str(form.get("identity_id") or "")
    try:
        options = options_from_form(form)
        level = str(options.get("level") or "STUDY")
    except ValueError as exc:
        failure = ToolResult(
            tool_id="c-find-advanced",
            tool_name=get_tool("c-find-advanced").name,
            ok=False,
            summary=str(exc),
        )
        extras = _find_advanced_extras(request, failure, "STUDY")
        if _hx(request):
            return templates.TemplateResponse(
                request,
                "partials/find_advanced_result.html",
                page(request, result=failure, **extras),
                status_code=400,
            )
        return _c_find_advanced_page(
            request,
            result=failure,
            remote_id=remote_id,
            identity_id=identity_id,
            status_code=400,
        )
    try:
        result = execute_tool(
            request,
            "c-find-advanced",
            remote_id or None,
            options,
            identity_id or None,
        )
    except HTTPException as exc:
        failure = ToolResult(
            tool_id="c-find-advanced",
            tool_name=get_tool("c-find-advanced").name,
            ok=False,
            summary=str(exc.detail),
        )
        extras = _find_advanced_extras(request, failure, level)
        if _hx(request):
            return templates.TemplateResponse(
                request,
                "partials/find_advanced_result.html",
                page(request, result=failure, **extras),
                status_code=exc.status_code,
            )
        return _c_find_advanced_page(
            request,
            result=failure,
            remote_id=remote_id,
            identity_id=identity_id,
            level=level,
            status_code=exc.status_code,
        )
    extras = _find_advanced_extras(request, result, level)
    snapshot = _query_snapshot(form)
    if _hx(request):
        return templates.TemplateResponse(
            request,
            "partials/find_advanced_result.html",
            page(request, result=result, **extras, **_save_query_extras(result, snapshot)),
        )
    return _c_find_advanced_page(
        request,
        result=result,
        remote_id=remote_id,
        identity_id=identity_id,
        level=level,
        query_snapshot=snapshot,
    )


@router.get("/tools/c-find-advanced/tag-search")
def find_tag_search(q: str = ""):
    """Search the standard DICOM data dictionary for tags to add to a query."""
    return JSONResponse(search_dictionary(q))


@router.get("/tools/c-find-advanced/tag-catalog")
def find_tag_catalog():
    """Every tag that can be added to a query, so the page can list them all and filter in the browser."""
    return JSONResponse(tag_catalog(), headers={"Cache-Control": "private, max-age=3600"})


@router.post("/tools/c-find-advanced/saved")
async def save_find_query(request: Request):
    form = await request.form()
    raw = str(form.get("query_json") or "")
    name = str(form.get("name") or "")
    try:
        fields = json.loads(raw) if raw else {}
        if not isinstance(fields, dict):
            raise ValueError("query_json must be an object")
        query = SavedQuery(**{**fields, "name": name})
    except ValidationError as exc:
        error = exc.errors()[0]
        message = str(error.get("msg") or "Invalid query").removeprefix("Value error, ")
        return templates.TemplateResponse(
            request,
            "partials/find_save_query.html",
            {"href": _href, "find_query_json": raw, "find_saved_name": name, "save_error": message},
            status_code=400,
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Run the query again, then save it") from None
    saved = request.app.state.store.save_query(query)
    log.info("Saved Analytics query %s", saved.name)
    if not _hx(request):
        return RedirectResponse(f"/tools/c-find-advanced?saved={saved.id}", status_code=303)
    return templates.TemplateResponse(
        request,
        "partials/find_save_query.html",
        {
            "href": _href,
            "saved_query_done": saved,
            "saved_queries": request.app.state.store.list_saved_queries(),
            "saved_query": saved,
        },
    )


@router.post("/tools/c-find-advanced/saved/{query_id}/delete")
def delete_find_query(request: Request, query_id: str):
    request.app.state.store.delete_saved_query(query_id)
    log.info("Deleted Analytics query %s", query_id)
    return RedirectResponse("/tools/c-find-advanced?deleted=1", status_code=303)


def _tag_editor_page(
    request: Request,
    *,
    result: ToolResult | None = None,
    remote_id: str = "",
    identity_id: str = "",
    study_uid: str = "",
    series_uid: str = "",
    accession_number: str = "",
    study_date: str = "",
    final_sign_timestamp: str = "",
    last_composed_by: str = "",
    status_code: int = 200,
):
    tool = get_tool("tag-editor")
    return templates.TemplateResponse(
        request,
        tool.template,
        page(
            request,
            nav="tools",
            tool=tool,
            tool_id=tool.id,
            result=result,
            remote_id=remote_id,
            identity_id=identity_id,
            study_uid=study_uid,
            series_uid=series_uid,
            accession_number=accession_number,
            study_date=study_date,
            final_sign_timestamp=final_sign_timestamp,
            last_composed_by=last_composed_by,
        ),
        status_code=status_code,
    )


@router.post("/tools/tag-editor/run")
async def tag_editor_run(request: Request):
    form = await request.form()
    remote_id = str(form.get("remote_id") or "")
    identity_id = str(form.get("identity_id") or "")
    study_uid = str(form.get("study_uid") or "").strip()
    series_uid = str(form.get("series_uid") or "").strip()
    accession_number = str(form.get("accession_number") or "").strip()
    study_date = str(form.get("study_date") or "").strip()
    final_sign_timestamp = str(form.get("final_sign_timestamp") or "").strip()
    last_composed_by = str(form.get("last_composed_by") or "").strip()
    action = str(form.get("action") or "fetch").strip()
    echo = {
        "remote_id": remote_id,
        "identity_id": identity_id,
        "study_uid": study_uid,
        "series_uid": series_uid,
        "accession_number": accession_number,
        "study_date": study_date,
        "final_sign_timestamp": final_sign_timestamp,
        "last_composed_by": last_composed_by,
    }
    try:
        result = execute_tool(
            request,
            "tag-editor",
            remote_id or None,
            {
                "action": action,
                "study_uid": study_uid,
                "series_uid": series_uid,
                "accession_number": accession_number,
                "study_date": study_date,
                "final_sign_timestamp": final_sign_timestamp,
                "last_composed_by": last_composed_by,
            },
            identity_id or None,
        )
    except HTTPException as exc:
        failure = ToolResult(
            tool_id="tag-editor",
            tool_name=get_tool("tag-editor").name,
            ok=False,
            summary=str(exc.detail),
        )
        if _hx(request):
            return templates.TemplateResponse(
                request,
                "partials/result.html",
                {"request": request, "result": failure, "display_tool_name": display_tool_name},
                status_code=exc.status_code,
            )
        return _tag_editor_page(request, result=failure, status_code=exc.status_code, **echo)
    if action == "lookup" and result.ok and len(result.records) == 1:
        echo["study_uid"] = str(result.records[0].get("StudyInstanceUID") or "")
    if _hx(request):
        return templates.TemplateResponse(
            request,
            "partials/result.html",
            {"request": request, "result": result, "display_tool_name": display_tool_name},
        )
    return _tag_editor_page(request, result=result, **echo)


@router.post("/tools/{tool_id}/run")
def run_tool_form(
    request: Request,
    tool_id: str,
    remote_id: str = Form(""),
    identity_id: str = Form(""),
    remote_mode: str = Form("saved"),
    manual_ae_title: str = Form(""),
    manual_host: str = Form(""),
    manual_port: str = Form(""),
):
    manual_remote: RemoteNode | None = None
    if tool_id == "c-echo" and remote_mode == "manual":
        try:
            manual_remote = RemoteNode(
                name=f"{manual_ae_title.strip() or 'Manual entry'} (not saved)",
                ae_title=manual_ae_title,
                host=manual_host,
                port=int(manual_port) if str(manual_port).strip() else 104,
            )
        except (ValidationError, ValueError) as exc:
            message = _first_error(exc) if isinstance(exc, ValidationError) else "Port: invalid value"
            failure = ToolResult(tool_id=tool_id, tool_name=tool_id, ok=False, summary=message)
            if _hx(request):
                return templates.TemplateResponse(
                    request,
                    "partials/result.html",
                    {"request": request, "result": failure, "display_tool_name": display_tool_name},
                    status_code=400,
                )
            try:
                tool = get_tool(tool_id)
            except KeyError:
                tool = None
            return templates.TemplateResponse(
                request,
                tool.template if tool else "tool.html",
                page(
                    request,
                    nav="tools",
                    tool=tool,
                    tool_id=tool_id,
                    result=failure,
                    remote_id=remote_id,
                    remote_mode=remote_mode,
                    manual_ae_title=manual_ae_title,
                    manual_host=manual_host,
                    manual_port=manual_port,
                ),
                status_code=400,
            )
        remote_id = ""
    try:
        result = execute_tool(
            request,
            tool_id,
            remote_id or None,
            identity_id=identity_id or None,
            manual_remote=manual_remote,
        )
    except HTTPException as exc:
        failure = ToolResult(
            tool_id=tool_id,
            tool_name=tool_id,
            ok=False,
            summary=str(exc.detail),
        )
        if _hx(request):
            return templates.TemplateResponse(
                request,
                "partials/result.html",
                {"request": request, "result": failure, "display_tool_name": display_tool_name},
                status_code=exc.status_code,
            )
        raise
    if _hx(request):
        return templates.TemplateResponse(
            request,
            "partials/result.html",
            {"request": request, "result": result, "display_tool_name": display_tool_name},
        )
    try:
        tool = get_tool(tool_id)
    except KeyError:
        tool = None
    return templates.TemplateResponse(
        request,
        tool.template if tool else "tool.html",
        page(request, nav="tools", tool=tool, tool_id=tool_id, result=result),
    )
