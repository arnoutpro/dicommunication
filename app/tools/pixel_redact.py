"""Query a PACS, pick studies, redact a burned-in region from their pixel data,
and send the cleaned instances back over C-STORE.

Same two-action shape as Dicom Anonymizer (query -> pick -> run), and the
query/browse plumbing below is a deliberate near-duplicate of
app/tools/anonymize.py's — same reasoning as that module has for not
sharing helpers with app/tools/find_advanced.py. The retrieve step is the
exception: it is the one that lost selections silently when a PACS closed the
association, so both tools now share anonymize.py's _retrieve_selections (it
reconnects, and reports every selection that came back empty).

What Pixel Redact adds on top of retrieve: blacking out one operator-configured
rectangle in every retrieved image's pixel data (app/tools/redact_engine.py)
and then C-STOREing the result to a destination node — by default the same
PACS the study came from. It does not touch other tags the way Anonymizer's
modes do; combine the two tools if a study needs both.
"""

from __future__ import annotations

import time
from typing import Any

from pydicom.dataset import Dataset
from pydicom.uid import generate_uid
from pynetdicom.sop_class import (
    StudyRootQueryRetrieveInformationModelFind,
)

from app.dicom_client import associate, capture_pynetdicom_log, context_rows, reject_reason, rejected_sop_message
from app.stow import stow_datasets, use_stow
from app.qido import qido_datasets, use_qido
from app.models import LocalAE, RemoteNode, ToolResult, ToolStep
from app.tools.anonymize import _method_suffix, _retrieve_selections, retrieve_summary
from app.tools.base import BaseTool, elapsed_ms
from app.retrieve import retrieve_gate
from app.tools.find_advanced import retrieve_storage_gate_message
from app.tools.find_keys import build_identifier, normalize_da, record_from_dataset, study_filter_values
from app.tools.redact_engine import RedactionError, parse_region, redact_pixels, verify_redaction
from app.tools.registry import register

PENDING = {0xFF00, 0xFF01}
MAX_QUERY_RESULTS = 500
MAX_BROWSE_RESULTS = 2000
MAX_ENTITIES_PER_RUN = 200

QUERY_COLUMNS = [
    "StudyInstanceUID",
    "PatientName",
    "PatientID",
    "StudyDate",
    "AccessionNumber",
    "StudyDescription",
    "ModalitiesInStudy",
]
SERIES_COLUMNS = [
    "StudyInstanceUID",
    "SeriesInstanceUID",
    "Modality",
    "SeriesNumber",
    "SeriesDescription",
    "NumberOfSeriesRelatedInstances",
]
IMAGE_COLUMNS = [
    "StudyInstanceUID",
    "SeriesInstanceUID",
    "SOPInstanceUID",
    "InstanceNumber",
]

# A PACS may queue what it stores and show it a moment later, so what is missing at first is looked for once more.
READ_BACK_RETRY_SECONDS = 2.0

LEVELS = ("STUDY", "SERIES", "IMAGE")
UID_MODES = ("new", "same")


def _study_query(local: LocalAE, remote: RemoteNode, values: dict[str, str], columns: list[str] | None = None):
    columns = columns or QUERY_COLUMNS
    identifier = build_identifier("STUDY", values, columns)
    if use_qido(remote):
        found, error = qido_datasets(local, remote, identifier, MAX_QUERY_RESULTS)
        return [record_from_dataset(ds, columns) for ds in found], error, []
    contexts: list[dict[str, Any]] = []
    assoc = None
    try:
        _ae, assoc = associate(local, remote, [StudyRootQueryRetrieveInformationModelFind])
        contexts = context_rows(assoc)
        rejected = rejected_sop_message(contexts, "Study Root Query/Retrieve FIND")
        if not getattr(assoc, "is_established", False):
            return [], rejected or reject_reason(assoc), contexts
        if not assoc.accepted_contexts:
            assoc.release()
            return [], rejected or "Study Root Query/Retrieve FIND was not accepted.", contexts
        records: list[dict[str, str]] = []
        error = None
        for status, identifier_ds in assoc.send_c_find(
            identifier, StudyRootQueryRetrieveInformationModelFind
        ):
            if not status:
                error = "No C-FIND response (timeout, abort, or invalid PDU)."
                break
            code = int(status.Status)
            if code in PENDING and identifier_ds is not None:
                if len(records) < MAX_QUERY_RESULTS:
                    records.append(record_from_dataset(identifier_ds, columns))
            elif code == 0x0000:
                continue
            else:
                error = f"C-FIND status 0x{code:04X}"
                break
        assoc.release()
        return records, error, contexts
    finally:
        if assoc is not None and getattr(assoc, "is_established", False):
            try:
                assoc.abort()
            except Exception:  # noqa: BLE001
                pass


def _child_query(
    local: LocalAE, remote: RemoteNode, assoc, level: str, values: dict[str, str], columns: list[str], cap: int
) -> tuple[list[dict[str, str]], str | None]:
    identifier = build_identifier(level, values, columns)
    if use_qido(remote):
        found, error = qido_datasets(local, remote, identifier, cap)
        return [record_from_dataset(ds, columns) for ds in found], error
    records: list[dict[str, str]] = []
    error = None
    for status, identifier_ds in assoc.send_c_find(identifier, StudyRootQueryRetrieveInformationModelFind):
        if not status:
            error = "No C-FIND response (timeout, abort, or invalid PDU)."
            break
        code = int(status.Status)
        if code in PENDING and identifier_ds is not None:
            if len(records) < cap:
                records.append(record_from_dataset(identifier_ds, columns))
        elif code == 0x0000:
            continue
        else:
            error = f"C-FIND status 0x{code:04X}"
            break
    return records, error


def _browse(local: LocalAE, remote: RemoteNode, study_uids: list[str], level: str):
    """Walk down from each selected study to Series or all the way to every image."""
    contexts: list[dict[str, Any]] = []
    assoc = None
    rows: list[dict[str, str]] = []
    error: str | None = None
    try:
        if not use_qido(remote):
            _ae, assoc = associate(local, remote, [StudyRootQueryRetrieveInformationModelFind])
            contexts = context_rows(assoc)
            rejected = rejected_sop_message(contexts, "Study Root Query/Retrieve FIND")
            if not getattr(assoc, "is_established", False):
                return [], rejected or reject_reason(assoc), contexts
            if not assoc.accepted_contexts:
                assoc.release()
                return [], rejected or "Study Root Query/Retrieve FIND was not accepted.", contexts
        for study_uid in study_uids:
            series_rows, series_error = _child_query(
                local, remote, assoc, "SERIES", {"StudyInstanceUID": study_uid}, SERIES_COLUMNS, MAX_BROWSE_RESULTS
            )
            if series_error and not series_rows:
                error = series_error
                continue
            if level == "SERIES":
                rows.extend(series_rows)
                continue
            for series_row in series_rows:
                series_uid = series_row.get("SeriesInstanceUID", "")
                image_rows, image_error = _child_query(
                    local, remote, assoc, "IMAGE",
                    {"StudyInstanceUID": study_uid, "SeriesInstanceUID": series_uid},
                    IMAGE_COLUMNS, MAX_BROWSE_RESULTS,
                )
                if image_error and not image_rows:
                    error = image_error
                    continue
                rows.extend(image_rows)
            if len(rows) >= MAX_BROWSE_RESULTS:
                break
        if assoc is not None:
            assoc.release()
        return rows[:MAX_BROWSE_RESULTS], (error if not rows else None), contexts
    finally:
        if assoc is not None and getattr(assoc, "is_established", False):
            try:
                assoc.abort()
            except Exception:  # noqa: BLE001
                pass


def _move_identifier(entity: dict[str, Any]) -> Dataset:
    identifier = Dataset()
    study_uid = str(entity.get("study_uid") or entity.get("StudyInstanceUID") or "")
    series_uid = str(entity.get("series_uid") or entity.get("SeriesInstanceUID") or "")
    sop_uid = str(entity.get("sop_instance_uid") or entity.get("SOPInstanceUID") or "")
    identifier.StudyInstanceUID = study_uid
    if sop_uid:
        identifier.QueryRetrieveLevel = "IMAGE"
        identifier.SeriesInstanceUID = series_uid
        identifier.SOPInstanceUID = sop_uid
    elif series_uid:
        identifier.QueryRetrieveLevel = "SERIES"
        identifier.SeriesInstanceUID = series_uid
    else:
        identifier.QueryRetrieveLevel = "STUDY"
    return identifier


def _retrieve_many(
    local: LocalAE, remote: RemoteNode, entities: list[dict[str, Any]], dest_ae: str, move_ready: bool = True
):
    """Retrieve each selected entity (C-GET or C-MOVE), reconnecting when the PACS drops the association."""
    datasets, error, contexts, _outcomes = _retrieve_selections(local, remote, entities, dest_ae, move_ready)
    return datasets, error, contexts


def browse_study_images(local: LocalAE, remote: RemoteNode, study_uid: str):
    """List every image in one study, for the region-preview picker."""
    return _browse(local, remote, [study_uid], "IMAGE")


def browse_study_series(local: LocalAE, remote: RemoteNode, study_uid: str):
    """List the series of one study, for the quick viewer."""
    return _browse(local, remote, [study_uid], "SERIES")


def retrieve_series(
    local: LocalAE, remote: RemoteNode, study_uid: str, series_uid: str, dest_ae: str, move_ready: bool = True
) -> tuple[list[Dataset], str | None, list[dict[str, Any]], list[dict[str, Any]]]:
    """Retrieve every instance of one series, for the quick viewer. Returns the datasets, the
    error, the association contexts and the C-MOVE outcome (status, sub-operation counts)."""
    entity = {"study_uid": study_uid, "series_uid": series_uid}
    return _retrieve_selections(local, remote, [entity], dest_ae, move_ready)


def retrieve_preview_instance(
    local: LocalAE, remote: RemoteNode, study_uid: str, series_uid: str, sop_uid: str, dest_ae: str,
    move_ready: bool = True,
) -> tuple[Dataset | None, str | None]:
    """Retrieve exactly one instance, for rendering a region-picker preview."""
    entity = {"study_uid": study_uid, "series_uid": series_uid, "sop_instance_uid": sop_uid}
    datasets, error, _contexts = _retrieve_many(local, remote, [entity], dest_ae, move_ready)
    if not datasets:
        return None, error or "Nothing was retrieved."
    return datasets[0], error


def storage_gate_message(local: LocalAE, options: dict[str, Any], remote: RemoteNode | None = None) -> str | None:
    """Same Accept-C-STORE / listener gate the run step checks, reused before a preview retrieve.

    With ``remote`` the gate only blocks when that remote must use C-MOVE (see app/retrieve.py)."""
    return storage_gate(local, options, remote)[0]


def storage_gate(
    local: LocalAE, options: dict[str, Any], remote: RemoteNode | None = None
) -> tuple[str | None, bool]:
    """(blocked message, whether C-MOVE can be used) for a retrieve from ``remote``."""
    dest_ae = str(options.get("_listen_ae") or local.ae_title).strip() or local.ae_title
    storage_enabled = bool(options.get("_storage_enabled", getattr(local, "storage_scp_enabled", False)))
    storage_running = bool(options.get("_storage_running", False))
    storage_error = str(options.get("_storage_error") or "").strip()
    message = retrieve_storage_gate_message(
        dest_ae=dest_ae, port=int(local.port), calling_ae=local.ae_title,
        enabled=storage_enabled, running=storage_running, storage_error=storage_error,
    )
    return retrieve_gate(remote, message) if remote is not None else (message, message is None)


def _renumber_for_new_uid(ds: Dataset) -> None:
    """Fresh SOPInstanceUID so the PACS accepts the cleaned image as a new
    object rather than colliding with the original; Study/Series UID are
    left alone so it lands next to the original instead of a new study.
    """
    new_sop_uid = generate_uid()
    ds.SOPInstanceUID = new_sop_uid
    file_meta = getattr(ds, "file_meta", None)
    if file_meta is not None:
        if "MediaStorageSOPInstanceUID" in file_meta or hasattr(file_meta, "MediaStorageSOPInstanceUID"):
            file_meta.MediaStorageSOPInstanceUID = new_sop_uid
        if "SOPClassUID" in ds and (
            "MediaStorageSOPClassUID" in file_meta or hasattr(file_meta, "MediaStorageSOPClassUID")
        ):
            file_meta.MediaStorageSOPClassUID = str(ds.SOPClassUID)


def _renumber_for_new_series(ds: Dataset, series_uid: str) -> None:
    """Move the cleaned image into its own new series, identified by
    ``series_uid`` (the same value for every instance from one original
    series, so they land together as one new series rather than one each).

    Always also assigns a fresh SOPInstanceUID: keeping the original one
    while changing its parent Series UID would leave the same SOP Instance
    UID claimed by two different series on the PACS, which is ambiguous
    regardless of the separate "same UID" choice for SOP Instance UID.
    """
    ds.SeriesInstanceUID = series_uid
    _renumber_for_new_uid(ds)


def _send_back(local: LocalAE, destination: RemoteNode, datasets: list[Dataset]) -> tuple[int, str]:
    """C-STORE (or STOW-RS, when the node is set to it) every dataset to destination, using each one's own SOP Class."""
    if not datasets:
        return 0, ""
    if use_stow(destination):
        return stow_datasets(local, destination, datasets)
    sop_classes: list[str] = []
    for ds in datasets:
        sop = str(getattr(ds, "SOPClassUID", "") or "")
        if sop and sop not in sop_classes:
            sop_classes.append(sop)
    if not sop_classes:
        return 0, "Retrieved objects had no SOP Class UID."
    assoc = None
    stored = 0
    error = ""
    try:
        _ae, assoc = associate(local, destination, sop_classes)
        if not getattr(assoc, "is_established", False) or not assoc.accepted_contexts:
            return 0, rejected_sop_message(context_rows(assoc), "Storage") or "Storage association was not accepted."
        for ds in datasets:
            status = assoc.send_c_store(ds)
            if not status:
                error = "No C-STORE response (timeout, abort, or invalid PDU)."
                break
            code = int(status.Status)
            if code == 0x0000:
                stored += 1
            else:
                error = f"C-STORE status 0x{code:04X}"
                break
    except Exception as exc:  # noqa: BLE001
        error = f"{type(exc).__name__}: {exc}"
    finally:
        if assoc is not None and getattr(assoc, "is_established", False):
            try:
                assoc.release()
            except Exception:  # noqa: BLE001
                pass
    return stored, error


def _read_back(local: LocalAE, destination: RemoteNode, sent: list[Dataset]) -> tuple[set[str], str]:
    """Ask the destination (C-FIND at Image level, one query per series) which of the instances just stored
    it can list. Returns (the SOP Instance UIDs that are missing, "") or (set(), why it could not check).
    Looks twice when something is missing: see READ_BACK_RETRY_SECONDS."""
    wanted: dict[tuple[str, str], set[str]] = {}
    for ds in sent:
        key = (str(getattr(ds, "StudyInstanceUID", "")), str(getattr(ds, "SeriesInstanceUID", "")))
        wanted.setdefault(key, set()).add(str(getattr(ds, "SOPInstanceUID", "")))
    pending = {key: set(uids) for key, uids in wanted.items()}
    for attempt in range(2):
        assoc = None
        try:
            if not use_qido(destination):  # QIDO-RS needs no association
                _ae, assoc = associate(local, destination, [StudyRootQueryRetrieveInformationModelFind])
                if not getattr(assoc, "is_established", False) or not assoc.accepted_contexts:
                    return set(), "the PACS did not accept a Study Root C-FIND"
            for key in list(pending):
                rows, error = _child_query(
                    local, destination, assoc, "IMAGE",
                    {"StudyInstanceUID": key[0], "SeriesInstanceUID": key[1]}, ["SOPInstanceUID"], MAX_BROWSE_RESULTS,
                )
                if error and not rows:
                    return set(), error
                pending[key] -= {row.get("SOPInstanceUID", "") for row in rows}
                if not pending[key]:
                    del pending[key]
            if assoc is not None:
                assoc.release()
        except Exception as exc:  # noqa: BLE001
            return set(), f"{type(exc).__name__}: {exc}"
        finally:
            if assoc is not None and getattr(assoc, "is_established", False):
                try:
                    assoc.abort()
                except Exception:  # noqa: BLE001
                    pass
        if not pending:
            break
        if attempt == 0 and READ_BACK_RETRY_SECONDS:
            time.sleep(READ_BACK_RETRY_SECONDS)
    return set().union(*pending.values()) if pending else set(), ""


class PixelRedactTool(BaseTool):
    id = "dicom-pixel-redact"
    name = "Dicom Pixel Redact"
    description = (
        "Query a PACS, retrieve studies/series/images, black out a configured "
        "rectangle of burned-in pixel data (patient info, device overlays), and "
        "send the cleaned instances back over C-STORE."
    )
    category = "dimse"
    template = "pixel_redact.html"

    def run(self, local: LocalAE, remote: RemoteNode | None, options: dict[str, Any] | None = None) -> ToolResult:
        if remote is None:
            return ToolResult(tool_id=self.id, tool_name=self.name, ok=False, summary="Select a remote DICOM node first.")
        options = options or {}
        action = str(options.get("action") or "query").strip()
        if action == "run":
            return self._run(local, remote, options)
        return self._query(local, remote, options)

    def _query(self, local: LocalAE, remote: RemoteNode, options: dict[str, Any]) -> ToolResult:
        study_date = normalize_da(str(options.get("study_date") or "").strip())
        if not study_date:
            return ToolResult(
                tool_id=self.id, tool_name=self.name, ok=False, summary="Study Date is required.",
                remote_id=remote.id, remote_name=remote.name,
            )
        values: dict[str, str] = {"StudyDate": study_date}
        patient_id = str(options.get("patient_id") or "").strip()
        accession_number = str(options.get("accession_number") or "").strip()
        modality = str(options.get("modality") or "").strip()
        if patient_id:
            values["PatientID"] = patient_id
        if accession_number:
            values["AccessionNumber"] = accession_number
        if modality:
            values["ModalitiesInStudy"] = modality
        try:
            values.update(study_filter_values(options))
        except ValueError as exc:
            return ToolResult(tool_id=self.id, tool_name=self.name, ok=False, summary=str(exc), remote_id=remote.id, remote_name=remote.name)

        started = time.perf_counter()
        with capture_pynetdicom_log() as log_stream:
            find_started = time.perf_counter()
            records, error, contexts = _study_query(local, remote, values)
            log = log_stream.getvalue().strip()

        ok = not error
        message = f"Found {len(records)} stud" + ("y" if len(records) == 1 else "ies") if ok else (error or "Query failed.")
        steps = [ToolStep(name="C-FIND", ok=ok, message=message, duration_ms=elapsed_ms(find_started))]
        return ToolResult(
            tool_id=self.id, tool_name=self.name, ok=ok, summary=message,
            remote_id=remote.id, remote_name=remote.name,
            duration_ms=elapsed_ms(started), steps=steps, log=log, contexts=contexts, records=records,
        )

    def _resolve_entities(
        self, local: LocalAE, remote: RemoteNode, options: dict[str, Any], level: str
    ) -> ToolResult | tuple[list[dict[str, Any]], ToolStep | None]:
        """The studies, series or images to retrieve for the checked studies, or a failed ToolResult.

        Shared with Dicom Send, which retrieves the same way and only differs in what it does next.
        """
        entities = [{"study_uid": uid} for uid in (options.get("study_uids") or []) if uid]
        if not entities:
            return ToolResult(
                tool_id=self.id, tool_name=self.name, ok=False, summary="Select at least one study first.",
                remote_id=remote.id, remote_name=remote.name,
            )

        browse_step: ToolStep | None = None
        if level != "STUDY":
            study_uids = [str(item.get("study_uid") or "") for item in entities if item.get("study_uid")]
            browse_started = time.perf_counter()
            with capture_pynetdicom_log():
                rows, browse_error, _contexts = _browse(local, remote, study_uids, level)
            noun = "series" if level == "SERIES" else "image"
            if not rows:
                return ToolResult(
                    tool_id=self.id, tool_name=self.name, ok=False,
                    summary=browse_error or f"No {noun}s found for the selected studies.",
                    remote_id=remote.id, remote_name=remote.name,
                    steps=[ToolStep(name=f"Find {noun}s", ok=False, message=browse_error or f"No {noun}s found.")],
                )
            entities = rows
            browse_step = ToolStep(
                name=f"Find {noun}s", ok=True,
                message=f"Found {len(rows)} {noun}" + ("" if len(rows) == 1 else "s")
                + (f" (last error: {browse_error})" if browse_error else "") + " across the selected studies.",
                duration_ms=elapsed_ms(browse_started),
            )
        return entities[:MAX_ENTITIES_PER_RUN], browse_step

    def _run(self, local: LocalAE, remote: RemoteNode, options: dict[str, Any]) -> ToolResult:
        level = str(options.get("level") or "STUDY").strip().upper()
        if level not in LEVELS:
            level = "STUDY"
        resolved = self._resolve_entities(local, remote, options, level)
        if isinstance(resolved, ToolResult):
            return resolved
        entities, browse_step = resolved

        region = parse_region(
            options.get("region_x"), options.get("region_y"), options.get("region_width"), options.get("region_height")
        )
        region_label = str(options.get("region_label") or "").strip()[:60]
        uid_mode = str(options.get("uid_mode") or "new").strip()
        if uid_mode not in UID_MODES:
            uid_mode = "new"
        new_series_uid = bool(options.get("new_series_uid"))

        config_remotes = options.get("_remotes") or {}
        destination_id = str(options.get("destination_remote_id") or remote.id).strip() or remote.id
        destination = config_remotes.get(destination_id) or remote

        dest_ae = str(options.get("_listen_ae") or local.ae_title).strip() or local.ae_title
        storage_enabled = bool(options.get("_storage_enabled", getattr(local, "storage_scp_enabled", False)))
        storage_running = bool(options.get("_storage_running", False))
        storage_error = str(options.get("_storage_error") or "").strip()
        blocked = retrieve_storage_gate_message(
            dest_ae=dest_ae, port=int(local.port), calling_ae=local.ae_title,
            enabled=storage_enabled, running=storage_running, storage_error=storage_error,
        )
        blocked, move_ready = retrieve_gate(remote, blocked)
        if blocked:
            return ToolResult(tool_id=self.id, tool_name=self.name, ok=False, summary=blocked, remote_id=remote.id, remote_name=remote.name)

        started = time.perf_counter()
        steps: list[ToolStep] = [browse_step] if browse_step else []
        records: list[dict[str, Any]] = []
        with capture_pynetdicom_log() as log_stream:
            move_started = time.perf_counter()
            datasets, move_error, contexts, outcomes = _retrieve_selections(local, remote, entities, dest_ae, move_ready)
            if not datasets:
                steps.append(ToolStep(
                    name="Retrieve", ok=False, message=move_error or "No instances were stored on this AE.",
                    duration_ms=elapsed_ms(move_started),
                ))
                log = log_stream.getvalue().strip()
                return ToolResult(
                    tool_id=self.id, tool_name=self.name, ok=False,
                    summary=move_error or "Nothing retrieved; nothing redacted.",
                    remote_id=remote.id, remote_name=remote.name,
                    duration_ms=elapsed_ms(started), steps=steps, log=log, contexts=contexts,
                )
            empty = [item for item in outcomes if not item["count"]]
            table = "\n".join(
                f"{item['label']}: {item['count']} instance(s)"
                + (f" via {item['method']}" if item.get("method") and item["count"] else "")
                + (f" ({item['error']})" if item["error"] else "")
                + "".join(f"\n    note: {note}" for note in item.get("notes") or [])
                for item in outcomes
            )
            steps.append(ToolStep(
                name="Retrieve", ok=not empty,
                message=f"Retrieved {len(datasets)} instance(s) from {len(entities) - len(empty)} of {len(entities)} selection(s)"
                + _method_suffix(outcomes)
                + (f". Nothing came back for: {'; '.join(item['label'] + (' (' + item['error'] + ')' if item['error'] else '') for item in empty)}" if empty else "")
                + (f". Last error: {move_error}" if move_error and not empty else ""),
                duration_ms=elapsed_ms(move_started),
                details={"output": table},
            ))

            redact_started = time.perf_counter()
            cleaned: list[Dataset] = []
            series_uid_map: dict[str, str] = {}
            unverified = 0
            for ds in datasets:
                sop_uid = str(getattr(ds, "SOPInstanceUID", ""))
                try:
                    redact_pixels(ds, region, region_label)
                except RedactionError as exc:
                    records.append({
                        "study_instance_uid": str(getattr(ds, "StudyInstanceUID", "")),
                        "series_instance_uid": str(getattr(ds, "SeriesInstanceUID", "")),
                        "sop_instance_uid": sop_uid,
                        "status": "failed",
                        "error": str(exc),
                    })
                    continue
                problem = verify_redaction(ds, region, region_label)
                if problem:
                    unverified += 1
                    records.append({
                        "study_instance_uid": str(getattr(ds, "StudyInstanceUID", "")),
                        "series_instance_uid": str(getattr(ds, "SeriesInstanceUID", "")),
                        "sop_instance_uid": sop_uid,
                        "status": "failed",
                        "error": f"Not sent, redaction check failed: {problem}",
                    })
                    continue
                if new_series_uid:
                    original_series = str(getattr(ds, "SeriesInstanceUID", ""))
                    new_series = series_uid_map.setdefault(original_series, generate_uid())
                    _renumber_for_new_series(ds, new_series)
                elif uid_mode == "new":
                    _renumber_for_new_uid(ds)
                cleaned.append(ds)
            steps.append(ToolStep(
                name="Redact", ok=bool(cleaned) and len(cleaned) == len(datasets),
                message=f"Redacted {len(cleaned)} of {len(datasets)} instance(s) "
                f"(x={region.x}, y={region.y}, w={region.width or 'full'}, h={region.height})"
                + (f', labeled "{region_label}"' if region_label else "")
                + (f", into {len(series_uid_map)} new series" if new_series_uid else ""),
                duration_ms=elapsed_ms(redact_started),
            ))

            if unverified:
                steps.append(ToolStep(
                    name="Verify", ok=False,
                    message=f"{unverified} instance(s) still had unredacted pixels in the region after redaction and were NOT sent.",
                ))
            elif cleaned:
                steps.append(ToolStep(
                    name="Verify", ok=True,
                    message=f"Re-read {len(cleaned)} cleaned instance(s): the region is blacked out in every one.",
                ))

            send_started = time.perf_counter()
            stored, send_error = _send_back(local, destination, cleaned)
            send_ms = elapsed_ms(send_started)
            missing: set[str] = set()
            unchecked = ""
            read_started = time.perf_counter()
            if stored:
                missing, unchecked = _read_back(local, destination, cleaned[:stored])
            for index, ds in enumerate(cleaned):
                if index < stored and str(getattr(ds, "SOPInstanceUID", "")) in missing:
                    status, err = "failed", "Stored (C-STORE succeeded) but not listed by the PACS afterwards."
                elif index < stored:
                    status, err = "sent", ""
                elif index == stored:
                    status, err = "failed", send_error or "C-STORE failed"
                else:
                    status, err = "failed", "Not attempted — association stopped after a prior C-STORE failure."
                records.append({
                    "study_instance_uid": str(getattr(ds, "StudyInstanceUID", "")),
                    "series_instance_uid": str(getattr(ds, "SeriesInstanceUID", "")),
                    "sop_instance_uid": str(getattr(ds, "SOPInstanceUID", "")),
                    "status": status,
                    "error": err,
                })
            steps.append(ToolStep(
                name="C-STORE", ok=stored == len(cleaned) and not send_error,
                message=f"Sent {stored} of {len(cleaned)} cleaned instance(s) to {destination.name} "
                f"as {'new' if (uid_mode == 'new' or new_series_uid) else 'original'} SOP Instance UID(s)"
                + (", in new Series Instance UID(s)" if new_series_uid else "")
                + (f". Error: {send_error}" if send_error else ""),
                duration_ms=send_ms,
            ))
            if stored:
                if unchecked:
                    read_message = (
                        f"Could not check that the {stored} stored instance(s) are on {destination.name} ({unchecked}). "
                        "They were accepted by C-STORE; this is not confirmed."
                    )
                elif missing:
                    read_message = (
                        f"{len(missing)} of {stored} stored instance(s) are not listed by {destination.name} "
                        "although the C-STORE succeeded. They may still be queued, or the PACS dropped them."
                    )
                else:
                    read_message = f"Read back from {destination.name}: all {stored} stored instance(s) are listed."
                steps.append(ToolStep(name="Read back", ok=not missing, message=read_message, duration_ms=elapsed_ms(read_started)))
            log = log_stream.getvalue().strip()

        ok = bool(steps) and all(step.ok for step in steps)
        if stored and destination.id == remote.id and (uid_mode == "new" or new_series_uid):
            steps.append(ToolStep(
                name="Originals", ok=True,
                message=f"The original instance(s) with the burned-in text are still on {remote.name}; the cleaned "
                "copies were stored next to them. Remove the originals there if they must not remain.",
            ))
        if ok:
            summary = f"Redacted and sent {stored} instance(s) to {destination.name}." + retrieve_summary(outcomes)
        elif stored:
            problems = [step.message for step in steps if not step.ok]
            summary = f"Redacted and sent {stored} instance(s) to {destination.name}, but not everything: " + " | ".join(problems) + retrieve_summary(outcomes)
        else:
            summary = next((s.message for s in steps if not s.ok), "Pixel Redact run failed")
        return ToolResult(
            tool_id=self.id, tool_name=self.name, ok=ok, summary=summary,
            remote_id=remote.id, remote_name=remote.name,
            duration_ms=elapsed_ms(started), steps=steps, log=log, contexts=contexts, records=records,
        )


register(PixelRedactTool())
