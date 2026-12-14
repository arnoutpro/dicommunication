"""Find a study (by Study Root C-FIND, by Patient Root C-FIND, or typed in
by hand), then build and C-STORE a small solid-black placeholder image
referencing that study's Patient/Study/Accession identifiers.

Same query/pick/run shape as Dicom Anonymizer and Dicom Pixel Redact. ``_query``
is Study Root C-FIND (reusing app/tools/find_keys.py, same keys/identifier
building as Dicom Pixel Redact's own study query) rather than Modality Worklist,
since a stored study is found this way whether its order is still open or
already closed — MWL only lists orders that haven't been performed yet, so
it can't find one after the event that created it.

That still isn't enough for an order whose study has no image yet stored at
all: Study Root C-FIND only finds a study that already has at least one
stored instance, so a closed-but-empty order is invisible to it too. Two
further lookups cover that case, both leaving Accession Number and Study
Instance UID blank on the returned record (filled in at Step 3 instead, see
``_run``'s ``accession_number``/``study_instance_uid`` overrides):
``_patient_query`` is Patient Root C-FIND at QueryRetrieveLevel PATIENT,
which many PACS keep a record for (patient registration/demographics)
independently of whether any study exists yet; ``_manual`` skips any
network lookup and takes typed-in Patient Name/ID as-is, for when even the
patient isn't registered in the PACS. Exactly one study is picked per run
(one image is sent, not a batch).
"""

from __future__ import annotations

import time
from typing import Any

from pydicom.dataset import Dataset
from pynetdicom.sop_class import (
    PatientRootQueryRetrieveInformationModelFind,
    SecondaryCaptureImageStorage,
    StudyRootQueryRetrieveInformationModelFind,
)

from app.dicom_client import (
    associate,
    capture_pynetdicom_log,
    context_rows,
    reject_reason,
    rejected_sop_message,
)
from app.dicom_image import build_black_image_dataset
from app.models import LocalAE, RemoteNode, ToolResult, ToolStep
from app.qido import qido_datasets, use_qido
from app.stow import stow_datasets, use_stow
from app.tools.base import BaseTool, elapsed_ms
from app.tools.find_keys import build_identifier, normalize_da, record_from_dataset
from app.tools.registry import register

MODALITIES = ["CR", "CT", "DX", "MG", "MR", "NM", "OT", "PT", "RF", "SC", "SR", "US", "XA"]

PENDING = {0xFF00, 0xFF01}
MAX_QUERY_RESULTS = 500
QUERY_COLUMNS = [
    "StudyInstanceUID",
    "PatientName",
    "PatientID",
    "StudyDate",
    "AccessionNumber",
    "StudyDescription",
    "ModalitiesInStudy",
]
BLANK_STUDY_COLUMNS = {
    "AccessionNumber": "",
    "StudyDate": "",
    "StudyDescription": "",
    "StudyInstanceUID": "",
    "ModalitiesInStudy": "",
}


def _text(dataset: Dataset, name: str) -> str:
    value = getattr(dataset, name, "")
    return "" if value is None else str(value).strip()


class SendImageTool(BaseTool):
    id = "send-image"
    name = "Send Image to PACS"
    description = (
        "Find a study — by Study Root C-FIND (works whether its order is "
        "still open or already closed), by Patient Root C-FIND (for an "
        "order with no image yet stored at all, but a patient already "
        "registered in the PACS), or typed in by hand — pick it, choose a "
        "modality, and C-STORE a small solid-black placeholder image "
        "(Secondary Capture) carrying that study's Patient/Study/Accession "
        "identifiers. The image has no real pixel content; it exists to "
        "exercise the storage path, not for review."
    )
    category = "dimse"
    template = "send_image.html"

    def run(
        self,
        local: LocalAE,
        remote: RemoteNode | None,
        options: dict[str, Any] | None = None,
    ) -> ToolResult:
        options = options or {}
        action = str(options.get("action") or "query").strip()
        if action == "run":
            return self._run(local, remote, options)
        if action == "manual":
            return self._manual(remote, options)
        if action == "patient":
            return self._patient_query(local, remote, options)
        return self._query(local, remote, options)

    def _web_result(
        self, remote: RemoteNode, started: float, step: ToolStep, summary: str, records: list[dict[str, Any]] | None = None
    ) -> ToolResult:
        return ToolResult(
            tool_id=self.id,
            tool_name=self.name,
            ok=step.ok,
            summary=summary if step.ok else step.message,
            remote_id=remote.id,
            remote_name=remote.name,
            duration_ms=elapsed_ms(started),
            steps=[step],
            records=(records or []) if step.ok else [],
        )

    def _query_qido(
        self, local: LocalAE, remote: RemoteNode, identifier: Dataset, started: float, *, patients: bool
    ) -> ToolResult:
        """The study (or patient) query for a node that is queried with QIDO-RS. QIDO-RS has no patient level, so
        the patients are the distinct patients of the matching studies."""
        query_started = time.perf_counter()
        found, error = qido_datasets(local, remote, identifier, MAX_QUERY_RESULTS * (20 if patients else 1))
        if error:
            return self._web_result(remote, started, ToolStep(name="QIDO-RS", ok=False, message=error, duration_ms=elapsed_ms(query_started)), "")
        records: list[dict[str, Any]] = []
        if patients:
            seen: set[tuple[str, str]] = set()
            for dataset in found:
                key = (_text(dataset, "PatientID"), _text(dataset, "PatientName"))
                if key in seen or len(records) >= MAX_QUERY_RESULTS:
                    continue
                seen.add(key)
                records.append({"PatientName": key[1], "PatientID": key[0], **BLANK_STUDY_COLUMNS})
            noun = f"patient{'s' if len(records) != 1 else ''}"
        else:
            records = [record_from_dataset(dataset, QUERY_COLUMNS) for dataset in found[:MAX_QUERY_RESULTS]]
            noun = f"stud{'y' if len(records) == 1 else 'ies'}"
        step = ToolStep(
            name="QIDO-RS", ok=True, message=f"{len(records)} {noun} found",
            duration_ms=elapsed_ms(query_started), details={"count": len(records)},
        )
        return self._web_result(remote, started, step, f"QIDO-RS found {len(records)} {noun} on {remote.name}", records)

    def _manual(
        self, remote: RemoteNode | None, options: dict[str, Any]
    ) -> ToolResult:
        patient_name = str(options.get("patient_name") or "").strip()
        patient_id = str(options.get("patient_id") or "").strip()
        if not patient_name or not patient_id:
            return ToolResult(
                tool_id=self.id,
                tool_name=self.name,
                ok=False,
                summary="Patient Name and Patient ID are required.",
            )
        record = {"PatientName": patient_name, "PatientID": patient_id, **BLANK_STUDY_COLUMNS}
        return ToolResult(
            tool_id=self.id,
            tool_name=self.name,
            ok=True,
            summary="Using manually entered details — not looked up in the PACS or Worklist.",
            remote_id=remote.id if remote else None,
            remote_name=remote.name if remote else None,
            records=[record],
        )

    def _patient_query(
        self, local: LocalAE, remote: RemoteNode | None, options: dict[str, Any]
    ) -> ToolResult:
        if remote is None:
            return ToolResult(
                tool_id=self.id,
                tool_name=self.name,
                ok=False,
                summary="Select a remote DICOM node that provides Query/Retrieve (Patient Root C-FIND).",
            )
        identifier = Dataset()
        identifier.QueryRetrieveLevel = "PATIENT"
        identifier.PatientName = str(options.get("patient_name") or "").strip()
        identifier.PatientID = str(options.get("patient_id") or "").strip()
        identifier.PatientBirthDate = ""
        identifier.PatientSex = ""

        started = time.perf_counter()
        if use_qido(remote):
            study_level = build_identifier(
                "STUDY",
                {k: v for k, v in (("PatientName", identifier.PatientName), ("PatientID", identifier.PatientID)) if v},
                ["PatientName", "PatientID", "StudyInstanceUID"],
            )
            return self._query_qido(local, remote, study_level, started, patients=True)
        steps: list[ToolStep] = []
        contexts: list[dict[str, Any]] = []
        records: list[dict[str, Any]] = []
        assoc = None
        with capture_pynetdicom_log() as log_stream:
            try:
                assoc_started = time.perf_counter()
                _ae, assoc = associate(
                    local, remote, [PatientRootQueryRetrieveInformationModelFind]
                )
                contexts = context_rows(assoc)
                rejected = rejected_sop_message(
                    contexts,
                    "Patient Root Query/Retrieve FIND",
                    "This node is not a Q/R SCP.",
                )
                if not assoc.is_established:
                    steps.append(
                        ToolStep(
                            name="Association",
                            ok=False,
                            message=rejected or reject_reason(assoc),
                            duration_ms=elapsed_ms(assoc_started),
                        )
                    )
                elif not assoc.accepted_contexts:
                    steps.append(
                        ToolStep(
                            name="Association",
                            ok=False,
                            message=rejected
                            or (
                                "Association opened, but Patient Root Query/Retrieve FIND "
                                "was not accepted."
                            ),
                            duration_ms=elapsed_ms(assoc_started),
                        )
                    )
                    assoc.release()
                else:
                    steps.append(
                        ToolStep(
                            name="Association",
                            ok=True,
                            message="Patient Root FIND SOP Class accepted",
                            duration_ms=elapsed_ms(assoc_started),
                        )
                    )
                    find_started = time.perf_counter()
                    failed_status = None
                    for status, identifier_ds in assoc.send_c_find(
                        identifier, PatientRootQueryRetrieveInformationModelFind
                    ):
                        if not status:
                            failed_status = "No C-FIND response (timeout, abort, or invalid PDU)."
                            break
                        code = int(status.Status)
                        if code in PENDING and identifier_ds is not None:
                            if len(records) < MAX_QUERY_RESULTS:
                                records.append(
                                    {
                                        "PatientName": _text(identifier_ds, "PatientName"),
                                        "PatientID": _text(identifier_ds, "PatientID"),
                                        **BLANK_STUDY_COLUMNS,
                                    }
                                )
                        elif code == 0x0000:
                            continue
                        else:
                            failed_status = f"C-FIND status 0x{code:04X}"
                            break
                    if failed_status:
                        steps.append(
                            ToolStep(
                                name="C-FIND",
                                ok=False,
                                message=failed_status,
                                duration_ms=elapsed_ms(find_started),
                            )
                        )
                    else:
                        steps.append(
                            ToolStep(
                                name="C-FIND",
                                ok=True,
                                message=f"{len(records)} patient{'s' if len(records) != 1 else ''} found",
                                duration_ms=elapsed_ms(find_started),
                                details={"count": len(records)},
                            )
                        )
                    assoc.release()
                    steps.append(ToolStep(name="Release", ok=True, message="Association released"))
            except Exception as exc:  # noqa: BLE001
                steps.append(
                    ToolStep(
                        name="C-FIND",
                        ok=False,
                        message=f"{type(exc).__name__}: {exc}",
                        duration_ms=elapsed_ms(started),
                    )
                )
            finally:
                if assoc is not None and getattr(assoc, "is_established", False):
                    try:
                        assoc.abort()
                    except Exception:  # noqa: BLE001
                        pass
            log = log_stream.getvalue().strip()

        ok = bool(steps) and all(step.ok for step in steps)
        failed = next((step for step in steps if not step.ok), None)
        summary = (
            f"Patient Root C-FIND found {len(records)} patient{'s' if len(records) != 1 else ''} on {remote.ae_title}"
            if ok
            else (failed.message if failed else "C-FIND failed")
        )
        return ToolResult(
            tool_id=self.id,
            tool_name=self.name,
            ok=ok,
            summary=summary,
            remote_id=remote.id,
            remote_name=remote.name,
            duration_ms=elapsed_ms(started),
            steps=steps,
            log=log,
            contexts=contexts,
            records=records,
        )

    def _query(
        self, local: LocalAE, remote: RemoteNode | None, options: dict[str, Any]
    ) -> ToolResult:
        if remote is None:
            return ToolResult(
                tool_id=self.id,
                tool_name=self.name,
                ok=False,
                summary="Select a remote DICOM node that provides Query/Retrieve (Study Root C-FIND).",
            )
        values = {
            "PatientName": str(options.get("patient_name") or "").strip(),
            "PatientID": str(options.get("patient_id") or "").strip(),
            "AccessionNumber": str(options.get("accession_number") or "").strip(),
            "StudyDate": normalize_da(str(options.get("study_date") or "")),
            "ModalitiesInStudy": str(options.get("modality") or "").strip().upper(),
        }
        values = {keyword: value for keyword, value in values.items() if value}
        identifier = build_identifier("STUDY", values, QUERY_COLUMNS)

        started = time.perf_counter()
        if use_qido(remote):
            return self._query_qido(local, remote, identifier, started, patients=False)
        steps: list[ToolStep] = []
        contexts: list[dict[str, Any]] = []
        records: list[dict[str, Any]] = []
        assoc = None
        with capture_pynetdicom_log() as log_stream:
            try:
                assoc_started = time.perf_counter()
                _ae, assoc = associate(
                    local, remote, [StudyRootQueryRetrieveInformationModelFind]
                )
                contexts = context_rows(assoc)
                rejected = rejected_sop_message(
                    contexts,
                    "Study Root Query/Retrieve FIND",
                    "This node is not a Q/R SCP.",
                )
                if not assoc.is_established:
                    steps.append(
                        ToolStep(
                            name="Association",
                            ok=False,
                            message=rejected or reject_reason(assoc),
                            duration_ms=elapsed_ms(assoc_started),
                        )
                    )
                elif not assoc.accepted_contexts:
                    steps.append(
                        ToolStep(
                            name="Association",
                            ok=False,
                            message=rejected
                            or (
                                "Association opened, but Study Root Query/Retrieve FIND "
                                "was not accepted."
                            ),
                            duration_ms=elapsed_ms(assoc_started),
                        )
                    )
                    assoc.release()
                else:
                    steps.append(
                        ToolStep(
                            name="Association",
                            ok=True,
                            message="Study Root FIND SOP Class accepted",
                            duration_ms=elapsed_ms(assoc_started),
                        )
                    )
                    find_started = time.perf_counter()
                    failed_status = None
                    for status, identifier_ds in assoc.send_c_find(
                        identifier, StudyRootQueryRetrieveInformationModelFind
                    ):
                        if not status:
                            failed_status = "No C-FIND response (timeout, abort, or invalid PDU)."
                            break
                        code = int(status.Status)
                        if code in PENDING and identifier_ds is not None:
                            if len(records) < MAX_QUERY_RESULTS:
                                records.append(record_from_dataset(identifier_ds, QUERY_COLUMNS))
                        elif code == 0x0000:
                            continue
                        else:
                            failed_status = f"C-FIND status 0x{code:04X}"
                            break
                    if failed_status:
                        steps.append(
                            ToolStep(
                                name="C-FIND",
                                ok=False,
                                message=failed_status,
                                duration_ms=elapsed_ms(find_started),
                            )
                        )
                    else:
                        steps.append(
                            ToolStep(
                                name="C-FIND",
                                ok=True,
                                message=f"{len(records)} stud{'y' if len(records) == 1 else 'ies'} found",
                                duration_ms=elapsed_ms(find_started),
                                details={"count": len(records)},
                            )
                        )
                    assoc.release()
                    steps.append(ToolStep(name="Release", ok=True, message="Association released"))
            except Exception as exc:  # noqa: BLE001
                steps.append(
                    ToolStep(
                        name="C-FIND",
                        ok=False,
                        message=f"{type(exc).__name__}: {exc}",
                        duration_ms=elapsed_ms(started),
                    )
                )
            finally:
                if assoc is not None and getattr(assoc, "is_established", False):
                    try:
                        assoc.abort()
                    except Exception:  # noqa: BLE001
                        pass
            log = log_stream.getvalue().strip()

        ok = bool(steps) and all(step.ok for step in steps)
        failed = next((step for step in steps if not step.ok), None)
        summary = (
            f"Study Root C-FIND found {len(records)} stud{'y' if len(records) == 1 else 'ies'} on {remote.ae_title}"
            if ok
            else (failed.message if failed else "C-FIND failed")
        )
        return ToolResult(
            tool_id=self.id,
            tool_name=self.name,
            ok=ok,
            summary=summary,
            remote_id=remote.id,
            remote_name=remote.name,
            duration_ms=elapsed_ms(started),
            steps=steps,
            log=log,
            contexts=contexts,
            records=records,
        )

    def _run(
        self, local: LocalAE, remote: RemoteNode | None, options: dict[str, Any]
    ) -> ToolResult:
        order = options.get("order") or {}
        patient_name = str(order.get("PatientName") or "").strip()
        patient_id = str(order.get("PatientID") or "").strip()
        if not patient_name or not patient_id:
            return ToolResult(
                tool_id=self.id, tool_name=self.name, ok=False, summary="Pick a study first."
            )
        modality = str(options.get("modality") or "").strip().upper()
        if not modality:
            return ToolResult(
                tool_id=self.id, tool_name=self.name, ok=False, summary="Choose a modality."
            )

        config_remotes: dict[str, RemoteNode] = options.get("_remotes") or {}
        destination_id = str(options.get("destination_remote_id") or (remote.id if remote else "")).strip()
        destination = config_remotes.get(destination_id) or remote
        if destination is None:
            return ToolResult(
                tool_id=self.id,
                tool_name=self.name,
                ok=False,
                summary="Select a destination PACS node.",
            )

        dataset = build_black_image_dataset(
            patient_name=patient_name,
            patient_id=patient_id,
            modality=modality,
            accession_number=str(
                options.get("accession_number") or order.get("AccessionNumber") or ""
            ),
            study_instance_uid=str(
                options.get("study_instance_uid") or order.get("StudyInstanceUID") or ""
            ),
            study_description=str(
                options.get("study_description") or order.get("StudyDescription") or ""
            ),
            body_part_examined=str(options.get("body_part_examined") or ""),
            series_description=str(options.get("series_description") or ""),
        )

        started = time.perf_counter()
        steps: list[ToolStep] = []
        contexts: list[dict[str, Any]] = []
        record = {
            "patient_name": str(dataset.PatientName),
            "patient_id": str(dataset.PatientID),
            "accession_number": str(dataset.AccessionNumber or ""),
            "study_instance_uid": str(dataset.StudyInstanceUID),
            "sop_instance_uid": str(dataset.SOPInstanceUID),
            "modality": str(dataset.Modality),
            "status": "pending",
        }
        if use_stow(destination):
            store_started = time.perf_counter()
            stored, error = stow_datasets(local, destination, [dataset])
            record["status"] = "stored" if stored and not error else "failed"
            step = ToolStep(
                name="STOW-RS",
                ok=bool(stored) and not error,
                message="Stored over STOW-RS (DICOMweb)" if stored and not error else (error or "STOW-RS stored nothing."),
                duration_ms=elapsed_ms(store_started),
            )
            return ToolResult(
                tool_id=self.id,
                tool_name=self.name,
                ok=step.ok,
                summary=f"Stored 1 {modality} image on {destination.name} (STOW-RS)" if step.ok else step.message,
                remote_id=remote.id if remote else None,
                remote_name=remote.name if remote else None,
                duration_ms=elapsed_ms(started),
                steps=[step],
                records=[record],
            )
        assoc = None
        with capture_pynetdicom_log() as log_stream:
            try:
                assoc_started = time.perf_counter()
                _ae, assoc = associate(local, destination, [SecondaryCaptureImageStorage])
                contexts = context_rows(assoc)
                rejected = rejected_sop_message(contexts, "Secondary Capture Image Storage")
                if not assoc.is_established:
                    steps.append(
                        ToolStep(
                            name="Association",
                            ok=False,
                            message=rejected or reject_reason(assoc),
                            duration_ms=elapsed_ms(assoc_started),
                        )
                    )
                elif not assoc.accepted_contexts:
                    steps.append(
                        ToolStep(
                            name="Association",
                            ok=False,
                            message=rejected
                            or "Secondary Capture Image Storage was not accepted.",
                            duration_ms=elapsed_ms(assoc_started),
                        )
                    )
                    assoc.release()
                else:
                    steps.append(
                        ToolStep(
                            name="Association",
                            ok=True,
                            message="Secondary Capture Image Storage accepted",
                            duration_ms=elapsed_ms(assoc_started),
                        )
                    )
                    store_started = time.perf_counter()
                    status = assoc.send_c_store(dataset)
                    if status:
                        code = int(status.Status)
                        ok = code == 0x0000
                        record["status"] = "stored" if ok else f"0x{code:04X}"
                        steps.append(
                            ToolStep(
                                name="C-STORE",
                                ok=ok,
                                message=(
                                    f"DIMSE status 0x{code:04X} Success"
                                    if ok
                                    else f"DIMSE status 0x{code:04X}"
                                ),
                                duration_ms=elapsed_ms(store_started),
                                details={"status": f"0x{code:04X}"},
                            )
                        )
                    else:
                        record["status"] = "no response"
                        steps.append(
                            ToolStep(
                                name="C-STORE",
                                ok=False,
                                message="No C-STORE response (timeout, abort, or invalid PDU).",
                                duration_ms=elapsed_ms(store_started),
                            )
                        )
                    assoc.release()
                    steps.append(ToolStep(name="Release", ok=True, message="Association released"))
            except Exception as exc:  # noqa: BLE001
                steps.append(
                    ToolStep(
                        name="C-STORE",
                        ok=False,
                        message=f"{type(exc).__name__}: {exc}",
                        duration_ms=elapsed_ms(started),
                    )
                )
            finally:
                if assoc is not None and getattr(assoc, "is_established", False):
                    try:
                        assoc.abort()
                    except Exception:  # noqa: BLE001
                        pass
            log = log_stream.getvalue().strip()

        ok = bool(steps) and all(step.ok for step in steps)
        if ok:
            summary = f"Stored 1 {modality} image on {destination.ae_title}"
        else:
            failed = next((step for step in steps if not step.ok), None)
            summary = failed.message if failed else "Send failed"
        return ToolResult(
            tool_id=self.id,
            tool_name=self.name,
            ok=ok,
            summary=summary,
            remote_id=remote.id if remote else None,
            remote_name=remote.name if remote else None,
            duration_ms=elapsed_ms(started),
            steps=steps,
            log=log,
            contexts=contexts,
            records=[record],
        )


register(SendImageTool())
