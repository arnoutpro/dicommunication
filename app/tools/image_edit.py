"""Dicom Image Edit: query a PACS, retrieve studies, series or images, rotate / flip / invert / crop them
(and a few more pixel edits, see app/tools/image_edit_engine.py) and C-STORE the result to a PACS.

The same two-action shape and the same plumbing as Dicom Pixel Redact (Study-level C-FIND, browse down to series or
images, C-GET / C-MOVE retrieve, verify, C-STORE, Image-level read back); only the edit in the middle differs, so the
query, browse, store and read-back helpers are Pixel Redact's, imported from there.

An edit is never silent about being an edit: the result is marked as a derived image, and by default it is stored
under a new SOP Instance UID next to the original, which stays on the PACS.
"""

from __future__ import annotations

import time
from typing import Any

from pydicom.dataset import Dataset
from pydicom.uid import generate_uid

from app.dicom_client import associate, associate_store, capture_pynetdicom_log, context_rows, rejected_sop_message, send_fitted
from app.models import LocalAE, RemoteNode, ToolResult, ToolStep
from app.qido import use_qido
from app.stow import stow_datasets, use_stow
from app.retrieve import retrieve_gate
from app.tools.anonymize import _method_suffix, _retrieve_selections, retrieve_summary
from app.tools.base import elapsed_ms
from app.tools.find_advanced import retrieve_storage_gate_message
from app.tools.image_edit_record import build_edit_record, is_editable_image, referenced_sop_uids
from app.tools.image_edit_engine import EditError, EditOps, apply_ops, parse_ops, verify_edit
from app.tools.pixel_redact import (
    IMAGE_COLUMNS,
    LEVELS,
    MAX_BROWSE_RESULTS,
    MAX_ENTITIES_PER_RUN,
    UID_MODES,
    PixelRedactTool,
    _browse,
    _child_query,
    _read_back,
    _renumber_for_new_series,
    _renumber_for_new_uid,
)
from app.tools.registry import register
from pynetdicom.sop_class import StudyRootQueryRetrieveInformationModelFind


def ops_code(ops: EditOps) -> str:
    """A short label for the audit log, e.g. ``rot90,fliph,inv``."""
    parts: list[str] = []
    if ops.tags_only:
        parts.append("tags")
    if ops.crop:
        parts.append("crop")
    if ops.rotate:
        parts.append(f"rot{ops.rotate}")
    if ops.flip_h:
        parts.append("fliph")
    if ops.flip_v:
        parts.append("flipv")
    if ops.grayscale:
        parts.append("gray")
    if ops.window or ops.window_from_image:
        parts.append("win")
    if ops.invert:
        parts.append("inv" if ops.invert == "pixels" else "pol")
    if ops.output:
        parts.append(ops.output)
    return ",".join(parts)


def series_images(local: LocalAE, remote: RemoteNode, picked: list[dict[str, Any]]):
    """Every image of the series the operator ticked, for Image level."""
    assoc = None
    rows: list[dict[str, str]] = []
    error: str | None = None
    try:
        if not use_qido(remote):
            _ae, assoc = associate(local, remote, [StudyRootQueryRetrieveInformationModelFind])
            rejected = rejected_sop_message(context_rows(assoc), "Study Root Query/Retrieve FIND")
            if not getattr(assoc, "is_established", False) or not assoc.accepted_contexts:
                return [], rejected or "Study Root Query/Retrieve FIND was not accepted."
        for item in picked:
            found, child_error = _child_query(
                local, remote, assoc, "IMAGE",
                {"StudyInstanceUID": item["study_uid"], "SeriesInstanceUID": item["series_uid"]},
                IMAGE_COLUMNS, MAX_BROWSE_RESULTS,
            )
            if child_error and not found:
                error = child_error
            rows.extend(found)
        if assoc is not None:
            assoc.release()
    finally:
        if assoc is not None and getattr(assoc, "is_established", False):
            try:
                assoc.abort()
            except Exception:  # noqa: BLE001
                pass
    return rows[:MAX_BROWSE_RESULTS], (error if not rows else None)


def _send_edited(local: LocalAE, destination: RemoteNode, datasets: list[Dataset]) -> tuple[int, str]:
    """C-STORE (or STOW-RS) every edited dataset. Compressed ones go in their own transfer syntax when the
    destination accepts it, and are decompressed for it when it does not."""
    if not datasets:
        return 0, ""
    if use_stow(destination):
        return stow_datasets(local, destination, datasets)
    if not any(str(getattr(ds, "SOPClassUID", "") or "") for ds in datasets):
        return 0, "Retrieved objects had no SOP Class UID."
    assoc = None
    stored = 0
    error = ""
    try:
        _ae, assoc = associate_store(local, destination, datasets)
        if not getattr(assoc, "is_established", False) or not assoc.accepted_contexts:
            return 0, rejected_sop_message(context_rows(assoc), "Storage") or "Storage association was not accepted."
        for ds in datasets:
            status = send_fitted(assoc, ds)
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


def _reference_warning(others: list[Dataset], edited_originals: set[str], geometry: bool, new_uids: bool) -> str:
    """Say so when a report, presentation state or key object that came with the study points at an edited image."""
    pointing = [ds for ds in others if referenced_sop_uids(ds) & edited_originals]
    if not pointing:
        return ""
    kinds = ", ".join(sorted({str(getattr(ds, "Modality", "") or "?") for ds in pointing}))
    count = len(pointing)
    text = f"{count} object(s) in the selection ({kinds}) refer to images that were edited. They are not changed."
    if new_uids:
        text += " They still point at the original images, which stay where they are."
    else:
        text += " They now point at the edited images."
    if geometry:
        text += (
            " Positions stored in them (measurements, annotations, markers) are in the coordinates of the image before"
            " the crop, rotation or flip, so they will not line up with the edited image."
        )
    return text + " Only objects retrieved with this selection were checked."


def _store_edit_record(
    local: LocalAE, destination: RemoteNode, description: str, stored: list[Dataset], originals: dict[int, str]
) -> ToolStep:
    """Write an SR for each study that got edited images, store it, and say how that went."""
    started = time.perf_counter()
    by_study: dict[str, list[tuple[Dataset, str]]] = {}
    for ds in stored:
        by_study.setdefault(str(getattr(ds, "StudyInstanceUID", "")), []).append((ds, originals[id(ds)]))
    records: list[Dataset] = []
    try:
        records = [build_edit_record(description, pairs) for pairs in by_study.values()]
    except Exception as exc:  # noqa: BLE001
        return ToolStep(name="Edit record", ok=False, message=f"Could not write the edit record: {type(exc).__name__}: {exc}")
    count, error = _send_edited(local, destination, records)
    missing: set[str] = set()
    if count:
        missing, _unchecked = _read_back(local, destination, records[:count])
    ok = count == len(records) and not error and not missing
    message = f"Stored {count} of {len(records)} edit record(s) (Basic Text SR) on {destination.name}"
    if error:
        message += f". Error: {error}"
    elif missing:
        message += f". {len(missing)} not listed by the PACS afterwards"
    return ToolStep(name="Edit record", ok=ok, message=message + ".", duration_ms=elapsed_ms(started))


class ImageEditTool(PixelRedactTool):
    # The Study-level query and the result table are Dicom Pixel Redact's, unchanged. The run differs.
    id = "dicom-image-edit"
    name = "Dicom Image Edit"
    description = (
        "Query a PACS, retrieve studies, series or images, rotate, flip, invert or crop them "
        "and send the edited copies back over C-STORE."
    )
    category = "dimse"
    template = "image_edit.html"

    def _resolve_entities(self, local, remote, options, level):
        """Studies, ticked series, or their images, as a list of retrieve selections (or a failed ToolResult)."""
        entities = [e for e in (options.get("entities") or []) if isinstance(e, dict) and e.get("study_uid")]
        if not entities:
            return ToolResult(
                tool_id=self.id, tool_name=self.name, ok=False, summary="Select at least one study first.",
                remote_id=remote.id, remote_name=remote.name,
            )
        picked = [e for e in entities if e.get("series_uid")]
        whole = [e for e in entities if not e.get("series_uid")]
        step: ToolStep | None = None
        if level != "STUDY" and (whole or picked):
            started = time.perf_counter()
            rows: list[dict[str, Any]] = list(picked) if level == "SERIES" else []
            error: str | None = None
            with capture_pynetdicom_log():
                if whole:
                    found, error, _contexts = _browse(local, remote, [e["study_uid"] for e in whole], level)
                    rows += found
                if picked and level == "IMAGE":
                    found, picked_error = series_images(local, remote, picked)
                    rows += found
                    error = error or picked_error
            noun = "series" if level == "SERIES" else "image"
            if not rows:
                return ToolResult(
                    tool_id=self.id, tool_name=self.name, ok=False,
                    summary=error or f"No {noun}s found for the selection.",
                    remote_id=remote.id, remote_name=remote.name,
                    steps=[ToolStep(name=f"Find {noun}s", ok=False, message=error or f"No {noun}s found.")],
                )
            entities = rows
            step = ToolStep(
                name=f"Find {noun}s", ok=True,
                message=f"Found {len(rows)} {noun}" + ("" if len(rows) == 1 else "s") + (f" (last error: {error})" if error else "") + ".",
                duration_ms=elapsed_ms(started),
            )
        return entities[:MAX_ENTITIES_PER_RUN], step

    def _run(self, local: LocalAE, remote: RemoteNode, options: dict[str, Any]) -> ToolResult:
        level = str(options.get("level") or "STUDY").strip().upper()
        if level not in LEVELS:
            level = "STUDY"
        try:
            ops = parse_ops(options)
            if ops.is_empty():
                raise ValueError("Choose at least one edit: rotate, flip, invert, crop, grayscale or a window.")
        except ValueError as exc:
            return ToolResult(tool_id=self.id, tool_name=self.name, ok=False, summary=str(exc), remote_id=remote.id, remote_name=remote.name)
        resolved = self._resolve_entities(local, remote, options, level)
        if isinstance(resolved, ToolResult):
            return resolved
        entities, browse_step = resolved

        uid_mode = str(options.get("uid_mode") or "new").strip()
        if uid_mode not in UID_MODES:
            uid_mode = "new"
        new_series_uid = bool(options.get("new_series_uid"))
        new_uids = uid_mode == "new" or new_series_uid
        if not new_uids and not options.get("confirm_overwrite"):
            return ToolResult(
                tool_id=self.id, tool_name=self.name, ok=False, remote_id=remote.id, remote_name=remote.name,
                summary="Sending back with the original UIDs overwrites the images on the PACS. Tick the confirmation to do that.",
            )

        config_remotes = options.get("_remotes") or {}
        destination_id = str(options.get("destination_remote_id") or remote.id).strip() or remote.id
        destination = config_remotes.get(destination_id) or remote

        dest_ae = str(options.get("_listen_ae") or local.ae_title).strip() or local.ae_title
        blocked = retrieve_storage_gate_message(
            dest_ae=dest_ae, port=int(local.port), calling_ae=local.ae_title,
            enabled=bool(options.get("_storage_enabled", getattr(local, "storage_scp_enabled", False))),
            running=bool(options.get("_storage_running", False)),
            storage_error=str(options.get("_storage_error") or "").strip(),
        )
        blocked, move_ready = retrieve_gate(remote, blocked)
        if blocked:
            return ToolResult(tool_id=self.id, tool_name=self.name, ok=False, summary=blocked, remote_id=remote.id, remote_name=remote.name)

        started = time.perf_counter()
        steps: list[ToolStep] = [browse_step] if browse_step else []
        records: list[dict[str, Any]] = []

        def record(ds: Dataset, status: str, error: str = "") -> None:
            records.append({
                "study_instance_uid": str(getattr(ds, "StudyInstanceUID", "")),
                "series_instance_uid": str(getattr(ds, "SeriesInstanceUID", "")),
                "sop_instance_uid": str(getattr(ds, "SOPInstanceUID", "")),
                "status": status, "error": error,
            })

        with capture_pynetdicom_log() as log_stream:
            move_started = time.perf_counter()
            datasets, move_error, contexts, outcomes = _retrieve_selections(local, remote, entities, dest_ae, move_ready)
            if not datasets:
                steps.append(ToolStep(name="Retrieve", ok=False, message=move_error or "No instances were stored on this AE.", duration_ms=elapsed_ms(move_started)))
                return ToolResult(
                    tool_id=self.id, tool_name=self.name, ok=False, summary=move_error or "Nothing retrieved; nothing edited.",
                    remote_id=remote.id, remote_name=remote.name, duration_ms=elapsed_ms(started),
                    steps=steps, log=log_stream.getvalue().strip(), contexts=contexts,
                )
            empty = [item for item in outcomes if not item["count"]]
            table = "\n".join(
                f"{item['label']}: {item['count']} instance(s)"
                + (f" via {item['method']}" if item.get("method") and item["count"] else "")
                + (f" ({item['error']})" if item["error"] else "")
                for item in outcomes
            )
            steps.append(ToolStep(
                name="Retrieve", ok=not empty,
                message=f"Retrieved {len(datasets)} instance(s) from {len(entities) - len(empty)} of {len(entities)} selection(s)"
                + _method_suffix(outcomes)
                + (f". Nothing came back for: {'; '.join(item['label'] for item in empty)}" if empty else "")
                + (f". Last error: {move_error}" if move_error and not empty else ""),
                duration_ms=elapsed_ms(move_started), details={"output": table},
            ))

            # Reports, presentation states, key objects and segmentations travel with a study but hold no pixels to
            # edit: they are left alone and said so, not counted as failures.
            others = [ds for ds in datasets if not is_editable_image(ds)]
            datasets = [ds for ds in datasets if is_editable_image(ds)]
            for ds in others:
                record(ds, "skipped", f"Not an image ({getattr(ds, 'Modality', '') or 'no modality'}); left as it is.")
            if others:
                kinds = ", ".join(sorted({str(getattr(ds, "Modality", "") or "?") for ds in others}))
                steps.append(ToolStep(
                    name="Skipped", ok=True,
                    message=f"{len(others)} object(s) without editable pixels were left as they are ({kinds}).",
                ))
            if not datasets:
                steps.append(ToolStep(name="Edit", ok=False, message="The selection holds no images to edit."))
                return ToolResult(
                    tool_id=self.id, tool_name=self.name, ok=False, summary="The selection holds no images to edit.",
                    remote_id=remote.id, remote_name=remote.name, duration_ms=elapsed_ms(started), steps=steps,
                    log=log_stream.getvalue().strip(), contexts=contexts, records=records,
                )
            originals: dict[int, str] = {id(ds): str(getattr(ds, "SOPInstanceUID", "")) for ds in datasets}

            edit_started = time.perf_counter()
            edited: list[Dataset] = []
            series_uid_map: dict[str, str] = {}
            warnings: dict[str, int] = {}
            description = ops.describe()
            unverified = 0
            for ds in datasets:
                try:
                    report = apply_ops(ds, ops)
                except EditError as exc:
                    record(ds, "failed", str(exc))
                    continue
                problem = verify_edit(ds, report)
                report.expected = None
                if problem:
                    unverified += 1
                    record(ds, "failed", f"Not sent, edit check failed: {problem}")
                    continue
                for warning in report.warnings:
                    warnings[warning] = warnings.get(warning, 0) + 1
                if new_series_uid:
                    _renumber_for_new_series(ds, series_uid_map.setdefault(str(getattr(ds, "SeriesInstanceUID", "")), generate_uid()))
                elif uid_mode == "new":
                    _renumber_for_new_uid(ds)
                edited.append(ds)
            steps.append(ToolStep(
                name="Edit", ok=bool(edited) and len(edited) == len(datasets),
                message=f"Edited {len(edited)} of {len(datasets)} instance(s): {description}"
                + (f", into {len(series_uid_map)} new series" if new_series_uid else ""),
                duration_ms=elapsed_ms(edit_started),
                details={"output": "\n".join(f"{item['sop_instance_uid']}: {item['error']}" for item in records if item["status"] == "failed")} if records else {},
            ))
            if warnings:
                steps.append(ToolStep(name="Check", ok=True, message=" ".join(f"{text} ({count} instance(s))" for text, count in warnings.items())))
            note = _reference_warning(others, {originals[id(ds)] for ds in edited}, ops.changes_geometry, new_uids)
            if note:
                steps.append(ToolStep(name="References", ok=True, message=note))
            if unverified:
                steps.append(ToolStep(name="Verify", ok=False, message=f"{unverified} instance(s) did not match the edit when re-read and were NOT sent."))
            elif edited:
                steps.append(ToolStep(name="Verify", ok=True, message=f"Re-read {len(edited)} edited instance(s): the pixels match the edit."))

            send_started = time.perf_counter()
            stored, send_error = _send_edited(local, destination, edited)
            send_ms = elapsed_ms(send_started)
            missing: set[str] = set()
            unchecked = ""
            read_started = time.perf_counter()
            if stored:
                missing, unchecked = _read_back(local, destination, edited[:stored])
            for index, ds in enumerate(edited):
                if index < stored and str(getattr(ds, "SOPInstanceUID", "")) in missing:
                    record(ds, "failed", "Stored (C-STORE succeeded) but not listed by the PACS afterwards.")
                elif index < stored:
                    record(ds, "sent")
                elif index == stored:
                    record(ds, "failed", send_error or "C-STORE failed")
                else:
                    record(ds, "failed", "Not attempted — association stopped after a prior C-STORE failure.")
            steps.append(ToolStep(
                name="C-STORE", ok=stored == len(edited) and not send_error,
                message=f"Sent {stored} of {len(edited)} edited instance(s) to {destination.name} "
                f"as {'new' if new_uids else 'original'} SOP Instance UID(s)"
                + (", in new Series Instance UID(s)" if new_series_uid else "")
                + (f". Error: {send_error}" if send_error else ""),
                duration_ms=send_ms,
            ))
            if stored:
                if unchecked:
                    read_message = f"Could not check that the {stored} stored instance(s) are on {destination.name} ({unchecked}). They were accepted by C-STORE; this is not confirmed."
                elif missing:
                    read_message = f"{len(missing)} of {stored} stored instance(s) are not listed by {destination.name} although the C-STORE succeeded."
                else:
                    read_message = f"Read back from {destination.name}: all {stored} stored instance(s) are listed."
                steps.append(ToolStep(name="Read back", ok=not missing, message=read_message, duration_ms=elapsed_ms(read_started)))
            if stored and options.get("edit_record"):
                sent_ok = [ds for ds in edited[:stored] if str(getattr(ds, "SOPInstanceUID", "")) not in missing]
                steps.append(_store_edit_record(local, destination, description, sent_ok, originals))
            log = log_stream.getvalue().strip()

        ok = bool(steps) and all(step.ok for step in steps)
        if stored and destination.id == remote.id and new_uids:
            steps.append(ToolStep(
                name="Originals", ok=True,
                message=f"The original instance(s) are still on {remote.name}; the edited copies were stored next to them. "
                "Remove the originals there if they must not remain.",
            ))
        if ok:
            summary = f"Edited and sent {stored} instance(s) to {destination.name}." + retrieve_summary(outcomes)
        elif stored:
            summary = f"Edited and sent {stored} instance(s) to {destination.name}, but not everything: " + " | ".join(s.message for s in steps if not s.ok) + retrieve_summary(outcomes)
        else:
            summary = next((s.message for s in steps if not s.ok), "Image Edit run failed")
        return ToolResult(
            tool_id=self.id, tool_name=self.name, ok=ok, summary=summary,
            remote_id=remote.id, remote_name=remote.name,
            duration_ms=elapsed_ms(started), steps=steps, log=log, contexts=contexts, records=records,
        )


register(ImageEditTool())
