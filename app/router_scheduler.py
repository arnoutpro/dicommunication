"""Dicom Router background service.

Runs each active RouteRule's C-FIND on its schedule. A rule with no
destinations only reports new matches. A rule with destinations additionally
C-MOVEs each new match to this workstation's local Storage SCP and C-STOREs
it on to every destination node — the retrieve/forward phase.

Mirrors the threading shape of WorklistSCP (app/mwl_scp.py): one background
thread started/stopped from the app lifespan, reading/writing through the
same ConfigStore other requests use. On top of that ticking loop, each rule
can also be started/paused/stopped/run-now on demand (see RouterScheduler's
request_pause/request_stop/start_rule/run_now); `_active` tracks which rule
is currently executing (scheduled or manual) and its cooperative interrupt
signal, checked between targets so Pause/Stop can cut a long batch short
without redoing or losing already-forwarded work.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import threading
import time
from datetime import date, datetime, time as dt_time, timedelta, timezone
from pathlib import Path
from typing import Any

from pydicom.dataset import Dataset
from pydicom.multival import MultiValue
from pynetdicom.sop_class import (
    StudyRootQueryRetrieveInformationModelFind,
)

from app.applog import log
from app.dicom_client import associate, associate_store, send_fitted
from app.retrieve import C_MOVE, Retriever, remote_method
from app.stow import stow_datasets, use_stow
from app.qido import qido_datasets, use_qido
from app.models import LocalAE, RemoteNode, ROUTE_RUN_MAX_MATCHES, RouteMatch, RouteRule, RouteRun, utc_now
from app.mwl_scp import STORAGE_INBOX, WorklistSCP
from app.dicom_watch import run_watch as run_dicom_watch
from app.pdf_watch import WatchError, run_watch
from app.store import ConfigStore
from app.tools.find_keys import _read_key, apply_key

TICK_SECONDS = 20
MAX_EXPORT_RECORDS = 5000
PENDING = {0xFF00, 0xFF01}


def _export_slug(name: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "-", name.strip()).strip("-").lower()
    return slug or "rule"


def _export_records(run: RouteRun) -> list[dict[str, Any]]:
    return [
        {
            "study_instance_uid": match.study_instance_uid,
            "series_instance_uid": match.series_instance_uid,
            "study_date": match.study_date,
            "accession_number": match.accession_number,
            "modality": match.modality,
            "study_description": match.study_description,
            "status": match.status,
        }
        for match in run.matches
    ]


def _write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    tmp_path = path.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    os.replace(tmp_path, path)


def _merge_export(existing: list[Any], records: list[dict[str, Any]], now: datetime) -> list[dict[str, Any]]:
    """Add new records to the cumulative list, update the ones already there.

    A record is identified by study UID plus series UID (empty for study-level
    rules). A record keeps its ``first_seen`` time; everything else is taken
    from the latest run. Oldest records drop out beyond MAX_EXPORT_RECORDS.
    """
    def key(rec: dict[str, Any]) -> tuple[str, str]:
        return (str(rec.get("study_instance_uid") or ""), str(rec.get("series_instance_uid") or ""))

    merged: dict[tuple[str, str], dict[str, Any]] = {}
    for rec in existing:
        if isinstance(rec, dict) and key(rec)[0]:
            merged[key(rec)] = rec
    stamp = now.isoformat()
    for rec in records:
        old = merged.pop(key(rec), None)  # re-inserted last: newest at the end
        merged[key(rec)] = {**rec, "first_seen": (old or {}).get("first_seen") or stamp, "last_seen": stamp}
    return list(merged.values())[-MAX_EXPORT_RECORDS:]


def export_run_matches(rule: RouteRule, run: RouteRun, now: datetime) -> None:
    """Write this run's matches to a JSON file for an external
    reporting/graphing tool to read — deliberately just a file drop, not a
    feature of its own: no patient-identifying fields, no UI to view it.

    ``export_mode == "daily"``: one file per rule per calendar day; a second
    run on the same day overwrites it. ``"single"``: one ``<rule>.json`` that
    accumulates every study the rule has matched, each listed once.
    """
    try:
        out_dir = Path(rule.export_dir).expanduser()
        out_dir.mkdir(parents=True, exist_ok=True)
        records = _export_records(run)
        if rule.export_mode == "single":
            out_path = out_dir / f"{_export_slug(rule.name)}.json"
            existing: list[Any] = []
            if out_path.exists():
                try:
                    loaded = json.loads(out_path.read_text(encoding="utf-8"))
                    existing = loaded.get("studies", []) if isinstance(loaded, dict) else []
                except (ValueError, OSError):
                    log.warning("Route rule %r: export file is unreadable; starting it again", rule.name)
            studies = _merge_export(existing if isinstance(existing, list) else [], records, now)
        else:
            out_path = out_dir / f"{_export_slug(rule.name)}-{now.date().isoformat()}.json"
            studies = records
        payload = {
            "rule_id": rule.id,
            "rule_name": rule.name,
            "exported_at": now.isoformat(),
            "count": len(studies),
            "studies": studies,
        }
        _write_json_atomic(out_path, payload)
    except OSError as exc:
        log.warning("Route rule %r: could not write export file: %s", rule.name, exc)


def status_file_name(rule: RouteRule) -> str:
    return f"{_export_slug(rule.name)}.status.json"


def write_status_snapshot(
    rule: RouteRule,
    run: RouteRun,
    now: datetime,
    status_counts: dict[str, int],
) -> None:
    """Write the rule's current status counts for the Lite dashboard.

    A snapshot of *all* studies the query matched (not only new ones), written
    on every run including empty and failed ones, so the reader can tell
    "nothing to do" from "checks stopped". Counts only: no patient fields.
    Atomic replace so the reader never sees a half-written file.
    """
    try:
        out_dir = Path(rule.export_dir).expanduser()
        out_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "rule_id": rule.id,
            "rule_name": rule.name,
            "status_key": rule.status_key,
            "checked_at": now.isoformat(),
            "interval_minutes": rule.interval_minutes if rule.schedule_mode == "interval" else None,
            "ok": run.ok,
            "error": run.error,
            "total": run.matched_count,
            "by_status": dict(sorted(status_counts.items())),
        }
        out_path = out_dir / status_file_name(rule)
        tmp_path = out_path.with_suffix(".json.tmp")
        tmp_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        os.replace(tmp_path, out_path)
    except OSError as exc:
        log.warning("Route rule %r: could not write status file: %s", rule.name, exc)


def _assoc_up(assoc: Any) -> bool:
    return bool(assoc is not None and getattr(assoc, "is_established", False))


def _release(assoc: Any) -> None:
    if not _assoc_up(assoc):
        return
    try:
        assoc.release()
    except Exception:  # noqa: BLE001
        try:
            assoc.abort()
        except Exception:  # noqa: BLE001
            pass


def _text(ds: Dataset, keyword: str) -> str:
    value = getattr(ds, keyword, "")
    if value is None:
        return ""
    if isinstance(value, (list, tuple, MultiValue)):  # e.g. ModalitiesInStudy: DX\\SR
        return ", ".join(str(part).strip() for part in value if str(part).strip())
    return str(value).strip()


def _date_query(rule: RouteRule) -> str:
    """DICOM DA/date-range value for the rule's date scope, in local calendar days."""
    today = date.today()
    if rule.date_scope == "today":
        return today.strftime("%Y%m%d")
    if rule.date_scope == "yesterday":
        return (today - timedelta(days=1)).strftime("%Y%m%d")
    if rule.date_scope == "last_n_days":
        start = today - timedelta(days=rule.date_last_n_days - 1)
        return f"{start.strftime('%Y%m%d')}-{today.strftime('%Y%m%d')}"
    return ""


def _apply_extra_query(identifier: Dataset, extra_query: dict[str, str]) -> None:
    """Extra matching keys copied in from a loaded Dicomtag Analytics saved
    query — anything beyond the rule's own Modality/Study Date, including a
    private Vue/ELSCINT1 tag (see app.tools.find_keys). An unknown or
    unsupported keyword is skipped, not an error: a saved query can carry a
    key this PACS build doesn't offer, and the C-FIND should still run with
    what it does understand.
    """
    for keyword, value in extra_query.items():
        if not value:
            continue
        try:
            apply_key(identifier, keyword, value)
        except Exception:  # noqa: BLE001
            continue


def query_summary(rule: RouteRule) -> tuple[dict[str, str], list[str]]:
    """What a run of this rule asks the PACS, as plain text, and which of the
    rule's extra keys this app cannot apply (they are skipped, which makes the
    query broader than the saved one — so it must be visible)."""
    sent: dict[str, str] = {}
    date = _date_query(rule)
    if date:
        sent["StudyDate"] = date
    if rule.modality:
        sent["ModalitiesInStudy"] = rule.modality
    skipped: list[str] = []
    for keyword, value in rule.extra_query.items():
        if not value:
            continue
        try:
            apply_key(Dataset(), keyword, value)
        except Exception:  # noqa: BLE001
            skipped.append(keyword)
            continue
        sent[keyword] = value
    if rule.status_key:
        sent.setdefault(rule.status_key, "(returned, not filtered)")
    return sent, skipped


def _study_identifier(rule: RouteRule) -> Dataset:
    identifier = Dataset()
    identifier.QueryRetrieveLevel = "STUDY"
    identifier.PatientName = ""
    identifier.PatientID = ""
    identifier.AccessionNumber = ""
    identifier.StudyDate = _date_query(rule)
    identifier.StudyDescription = ""
    identifier.ModalitiesInStudy = rule.modality
    identifier.StudyInstanceUID = ""
    _apply_extra_query(identifier, rule.extra_query)
    # Ask for the status back — but never with an empty value when the same key
    # is also a filter, or the filter value is wiped before it is sent.
    if rule.status_key and rule.status_key not in rule.extra_query:
        try:
            apply_key(identifier, rule.status_key, "")
        except Exception:  # noqa: BLE001
            pass
    return identifier


def _series_identifier(rule: RouteRule, study_instance_uid: str) -> Dataset:
    """SERIES-level find under one study. Hierarchical Study Root requires the parent UID."""
    identifier = Dataset()
    identifier.QueryRetrieveLevel = "SERIES"
    identifier.StudyInstanceUID = study_instance_uid
    identifier.SeriesInstanceUID = ""
    identifier.SeriesDescription = ""
    identifier.Modality = rule.modality.split(",")[0] if rule.modality else ""
    if rule.station_ae_title:
        identifier.StationName = rule.station_ae_title
    return identifier


def compute_next_run(rule: RouteRule, after: datetime) -> datetime:
    """Next due time at/after ``after`` (UTC). Daily schedules are evaluated in local time."""
    if rule.schedule_mode == "interval":
        return after + timedelta(minutes=rule.interval_minutes)
    local_after = after.astimezone()
    times = sorted(dt_time.fromisoformat(t) for t in rule.daily_times)
    allowed_days = set(rule.days_of_week) or set(range(7))
    for day_offset in range(8):
        candidate_date = (local_after + timedelta(days=day_offset)).date()
        if candidate_date.weekday() not in allowed_days:
            continue
        for slot in times:
            candidate = datetime.combine(candidate_date, slot, tzinfo=local_after.tzinfo)
            if candidate > local_after:
                return candidate.astimezone(timezone.utc)
    return after + timedelta(days=1)


def _run_find(local: LocalAE, remote: RemoteNode, identifier: Dataset) -> tuple[bool, list[Dataset], str]:
    if use_qido(remote):
        found, error = qido_datasets(local, remote, identifier, 100000)
        return not error, found, error or ""
    assoc = None
    records: list[Dataset] = []
    error = ""
    try:
        _ae, assoc = associate(local, remote, [StudyRootQueryRetrieveInformationModelFind])
        if not _assoc_up(assoc) or not assoc.accepted_contexts:
            error = "Study Root Query/Retrieve FIND was not accepted."
            return False, [], error
        for status, identifier_ds in assoc.send_c_find(identifier, StudyRootQueryRetrieveInformationModelFind):
            if not status:
                error = "No C-FIND response (timeout, abort, or invalid PDU)."
                break
            code = int(status.Status)
            if code in PENDING and identifier_ds is not None:
                records.append(identifier_ds)
            elif code == 0x0000:
                continue
            else:
                error = f"C-FIND status 0x{code:04X}"
                break
    except Exception as exc:  # noqa: BLE001
        error = f"{type(exc).__name__}: {exc}"
    finally:
        _release(assoc)
    return not error, records, error


def _move_identifier(study_instance_uid: str, series_instance_uid: str = "") -> Dataset:
    identifier = Dataset()
    identifier.StudyInstanceUID = study_instance_uid
    if series_instance_uid:
        identifier.QueryRetrieveLevel = "SERIES"
        identifier.SeriesInstanceUID = series_instance_uid
    else:
        identifier.QueryRetrieveLevel = "STUDY"
    return identifier


def _retrieve(
    local: LocalAE,
    remote: RemoteNode,
    dest_ae: str,
    study_instance_uid: str,
    series_instance_uid: str = "",
    move_ready: bool = True,
) -> tuple[list[Dataset], str]:
    """Retrieve one study or series (C-GET or C-MOVE, see app/retrieve.py); return what arrived.

    An error is only reported when nothing arrived — a retrieve that fails after
    partially storing objects still hands back what was received, same as the
    Structured Report retrieve in app/tools/find_advanced.py.
    """
    error = ""
    STORAGE_INBOX.begin()
    retriever = Retriever(local, remote, dest_ae, move_ready=move_ready)
    try:
        result = retriever.fetch(_move_identifier(study_instance_uid, series_instance_uid))
        error = result.error
        retriever.close()
    except Exception as exc:  # noqa: BLE001
        error = f"{type(exc).__name__}: {exc}"
        retriever.abort()
    finally:
        time.sleep(0.05)
        datasets = STORAGE_INBOX.finish()
    return datasets, ("" if datasets else error)


def _forward(local: LocalAE, destination: RemoteNode, datasets: list[Dataset]) -> tuple[int, str]:
    """C-STORE (or STOW-RS, when the node is set to it) every dataset to one destination. Returns (stored_count, error)."""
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
        _ae, assoc = associate_store(local, destination, datasets)
        if not _assoc_up(assoc) or not assoc.accepted_contexts:
            return 0, "Storage association was not accepted."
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
        _release(assoc)
    return stored, error


def _iso_date(value: str) -> str:
    """DICOM YYYYMMDD (or already YYYY-MM-DD) as YYYY-MM-DD; "" when it is not a date."""
    text = (value or "").strip()
    for fmt in ("%Y%m%d", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return ""


SCHEDULER_ACTOR = {"user": "(scheduler)", "trigger": "schedule"}
MANUAL_ACTOR = {"user": "(no login)", "trigger": "manual"}


class RouterScheduler:
    def __init__(self, store: ConfigStore, storage_scp: WorklistSCP) -> None:
        self.store = store
        self.storage_scp = storage_scp
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._active_lock = threading.Lock()
        # rule_id -> interrupt signal for whichever run (scheduled or manual)
        # is currently executing that rule. Presence of a key means running.
        self._active: dict[str, threading.Event] = {}
        # Set by create_app. Each run writes one entry here (see _audit_run).
        self.audit: Any = None

    def start(self) -> None:
        if self._thread is not None:
            return
        self._stop_event.clear()
        shutil.rmtree(self.store.data_dir / "router_tmp", ignore_errors=True)  # anything a crashed run left unpacked
        self._thread = threading.Thread(target=self._loop, name="router-scheduler", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=5)
        self._thread = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def _loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                self._tick()
            except Exception as exc:  # noqa: BLE001
                log.warning("Router scheduler tick failed: %s", exc)
            self._stop_event.wait(TICK_SECONDS)

    def _tick(self) -> None:
        now = utc_now()
        for rule in self.store.list_route_rules():
            if rule.status != "active":
                continue
            if rule.next_run_at is not None and rule.next_run_at > now:
                continue
            event = self._register(rule.id)
            if event is None:
                continue  # already running (a manual trigger got there first)
            try:
                self._run_audited(rule, event, SCHEDULER_ACTOR, now=now)
            except Exception as exc:  # noqa: BLE001
                log.warning("Route rule %r failed: %s", rule.name, exc)
            finally:
                self._unregister(rule.id)

    def is_running(self, rule_id: str) -> bool:
        with self._active_lock:
            return rule_id in self._active

    def _register(self, rule_id: str) -> threading.Event | None:
        """Claim a rule for execution. None means it's already running."""
        with self._active_lock:
            if rule_id in self._active:
                return None
            event = threading.Event()
            self._active[rule_id] = event
            return event

    def _unregister(self, rule_id: str) -> None:
        with self._active_lock:
            self._active.pop(rule_id, None)

    def request_pause(self, rule_id: str) -> RouteRule:
        """Stop scheduling this rule and interrupt a run in progress, if any.

        next_run_at is left untouched (purely informational while paused —
        starting always computes a fresh one, see start_rule).
        """
        updated = self.store.set_route_rule_status(rule_id, "paused")
        self._interrupt_if_running(rule_id)
        return updated

    def request_stop(self, rule_id: str) -> RouteRule:
        """Stop scheduling this rule, clear its next run, interrupt if running."""
        updated = self.store.set_route_rule_status(rule_id, "stopped", next_run_at=None)
        self._interrupt_if_running(rule_id)
        return updated

    def start_rule(self, rule_id: str, actor: dict[str, str] | None = None) -> str:
        """Mark active and run right now.

        The triggered run's own completion computes a fresh next_run_at (see
        run_rule) since the rule is active by the time it finishes — so this
        doesn't need to compute one itself. Returns "started" or
        "already_running" (from the run-now that follows).
        """
        updated = self.store.set_route_rule_status(rule_id, "active")
        return self.run_now(rule_id, rule=updated, actor=actor)

    def run_now(self, rule_id: str, *, rule: RouteRule | None = None, actor: dict[str, str] | None = None) -> str:
        """Run a rule immediately in the background, regardless of its status."""
        rule = rule or self._require_rule(rule_id)
        event = self._register(rule.id)
        if event is None:
            return "already_running"
        thread = threading.Thread(
            target=self._run_registered,
            args=(rule, event, actor or MANUAL_ACTOR),
            name=f"route-rule-{rule.id}",
            daemon=True,
        )
        thread.start()
        return "started"

    def _run_audited(
        self, rule: RouteRule, event: threading.Event, actor: dict[str, str], *, now: datetime | None = None
    ) -> RouteRun:
        """run_rule plus one audit entry for the run, also when it blows up."""
        try:
            run = self.run_rule(rule, now=now, interrupt=event)
        except Exception:
            self._audit_run(rule, None, actor)
            raise
        self._audit_run(rule, run, actor)
        return run

    def _audit_run(self, rule: RouteRule, run: RouteRun | None, actor: dict[str, str]) -> None:
        """One entry per run. Rule name, node names and counts only: no patient data, UIDs or error text.
        A failure to write it is logged and does not affect the run."""
        if self.audit is None:
            return
        try:
            config = self.store.load()
            parts = [f"rule={rule.name[:60]}", f"trigger={actor.get('trigger', 'manual')}"]
            if rule.is_folder_watch:
                parts.append("kind=folder " + ("PDF" if rule.kind == "pdf_folder" else "DICOM"))
                target = config.get_remote(rule.pdf_destination_id)
                if target is not None:
                    parts.append(f"to={target.name}")
                    parts.append("via=" + ("stow-rs" if target.dicomweb_url and target.store_method == "stow-rs" else "dimse"))
            else:
                source = config.get_remote(rule.source_remote_id)
                parts.append(f"node={source.name if source else '(removed)'}")
                names = [node.name for node in (config.get_remote(rid) for rid in rule.destination_remote_ids) if node is not None]
                if names:
                    parts.append("to=" + ",".join(names)[:80])
                web = []
                if source is not None and source.dicomweb_url:
                    web += (["qido-rs"] if source.query_method == "qido-rs" else []) + (["wado-rs"] if source.retrieve_method == "wado-rs" else [])
                if any(node.dicomweb_url and node.store_method == "stow-rs" for node in (config.get_remote(rid) for rid in rule.destination_remote_ids) if node is not None):
                    web.append("stow-rs")
                parts.append("via=" + (",".join(web) or "dimse"))
            if run is not None:
                parts.append(f"matched={run.matched_count} new={run.new_count}")
                outcomes: dict[str, int] = {}
                for match in run.matches:
                    outcomes[match.status] = outcomes.get(match.status, 0) + 1
                if outcomes:
                    parts.append(" ".join(f"{status}={count}" for status, count in sorted(outcomes.items())))
                result = "interrupted" if run.status == "interrupted" else ("pass" if run.ok else "fail")
                ok = run.ok
            else:
                result, ok = "fail (crashed)", False
            parts.append(f"result={result}")
            self.audit.record(
                user=actor.get("user", ""), role=actor.get("role", ""), ip=actor.get("ip", ""),
                action="Run Dicom Router", method=actor.get("method", ""), path=actor.get("path", ""),
                status="ok" if ok else "failed", detail=" · ".join(parts),
            )
        except Exception:  # noqa: BLE001
            log.exception("Could not write the audit entry for route rule %r", rule.name)

    def _run_registered(self, rule: RouteRule, event: threading.Event, actor: dict[str, str] | None = None) -> None:
        try:
            self._run_audited(rule, event, actor or MANUAL_ACTOR)
        except Exception:  # noqa: BLE001
            log.exception("Route rule %r failed", rule.name)
        finally:
            self._unregister(rule.id)

    def _interrupt_if_running(self, rule_id: str) -> None:
        with self._active_lock:
            event = self._active.get(rule_id)
        if event is not None:
            event.set()

    def _require_rule(self, rule_id: str) -> RouteRule:
        rule = self.store.get_route_rule(rule_id)
        if rule is None:
            raise KeyError(rule_id)
        return rule

    def run_rule(
        self,
        rule: RouteRule,
        *,
        now: datetime | None = None,
        interrupt: threading.Event | None = None,
    ) -> RouteRun:
        """Run one rule's C-FIND (and, with destinations configured, retrieve+forward).

        Checked between targets (never mid-association): if `interrupt` is
        set, finishes the target in progress and stops before starting the
        next one. Each target is marked seen — persisted immediately, not
        batched at the end — as soon as it's fully handled, so an interrupted
        run never redoes work: whatever it didn't reach is still "new" and
        picked up by the next run, scheduled or manual.
        """
        now = now or utc_now()
        started = time.perf_counter()
        if rule.is_folder_watch:
            return self._run_folder_watch(rule, now, started, interrupt)
        config = self.store.load()
        local = config.local
        remote = config.get_remote(rule.source_remote_id)
        run = RouteRun(rule_id=rule.id, rule_name=rule.name, started_at=now)
        studies: list[dict[str, str]] = []
        status_counts: dict[str, int] = {}
        modality_counts: dict[str, dict[str, int]] = {}
        day_counts: dict[str, dict[str, int]] = {}
        run.query_sent, run.skipped_keys = query_summary(rule)
        interrupted = bool(interrupt is not None and interrupt.is_set())

        if remote is None:
            run.ok = False
            run.error = "Source PACS is no longer configured."
        elif interrupted:
            run.ok = True
            run.status = "interrupted"
        else:
            ok, study_datasets, error = _run_find(local, remote, _study_identifier(rule))
            run.ok = ok
            run.error = error
            if ok:
                studies = [
                    {
                        "study_instance_uid": _text(ds, "StudyInstanceUID"),
                        "patient_name": _text(ds, "PatientName"),
                        "patient_id": _text(ds, "PatientID"),
                        "study_date": _text(ds, "StudyDate"),
                        "accession_number": _text(ds, "AccessionNumber"),
                        "modality": _text(ds, "ModalitiesInStudy"),
                        "study_description": _text(ds, "StudyDescription"),
                        "status": (_read_key(ds, rule.status_key) or "(none)") if rule.status_key else "",
                    }
                    for ds in study_datasets
                    if _text(ds, "StudyInstanceUID")
                ]
                run.matched_count = len(studies)
                for study in studies:
                    kind = "+".join(part.strip() for part in study["modality"].split(",") if part.strip()) or "Unknown"
                    bucket = modality_counts.setdefault(study["status"], {})
                    bucket[kind] = bucket.get(kind, 0) + 1
                    if rule.status_key:
                        status_counts[study["status"]] = status_counts.get(study["status"], 0) + 1
                    day = _iso_date(study["study_date"])
                    if day:
                        per_status = day_counts.setdefault(day, {})
                        per_status[study["status"]] = per_status.get(study["status"], 0) + 1
                destinations = [
                    node
                    for node in (config.get_remote(rid) for rid in rule.destination_remote_ids)
                    if node is not None
                ]
                # Which of the studies were already in the results of an earlier check (handled then), and which are
                # new. A study level rule remembers study UIDs; a series level rule remembers series UIDs, so a study
                # counts as seen when every one of its series was handled before.
                targets: list[dict[str, str]] = []
                new_status_counts: dict[str, int] = {}
                seen_studies = 0
                for study in studies:
                    if rule.level == "SERIES":
                        fresh = [
                            target
                            for target in self._expand_targets(local, remote, rule, study)
                            if target.get("_error") or not rule.has_seen(target["series_instance_uid"])
                        ]
                    else:
                        fresh = [] if rule.has_seen(study["study_instance_uid"]) else [{**study, "series_instance_uid": ""}]
                    if not fresh:
                        seen_studies += 1
                        continue
                    targets.extend(fresh)
                    new_status_counts[study["status"]] = new_status_counts.get(study["status"], 0) + 1
                run.new_count = len(targets)
                run.seen_count = seen_studies
                run.new_status_counts = dict(sorted(new_status_counts.items())) if rule.status_key else {}

                for target in targets[:ROUTE_RUN_MAX_MATCHES]:
                    if interrupt is not None and interrupt.is_set():
                        interrupted = True
                        break
                    match = RouteMatch(
                        study_instance_uid=target["study_instance_uid"],
                        series_instance_uid=target.get("series_instance_uid", ""),
                        patient_name=target["patient_name"],
                        patient_id=target["patient_id"],
                        study_date=target["study_date"],
                        accession_number=target["accession_number"],
                        modality=target["modality"],
                        study_description=target["study_description"],
                    )
                    dedupe_uid = match.series_instance_uid or match.study_instance_uid
                    newly_handled = False
                    if target.get("_error"):
                        match.status = "failed"
                        match.error = target["_error"]
                    elif not rule.destination_remote_ids:
                        newly_handled = True
                    else:
                        newly_handled = self._retrieve_and_forward(local, remote, destinations, match)
                    run.matches.append(match)
                    if newly_handled:
                        rule.mark_seen([dedupe_uid])
                        try:
                            self.store.save_route_rule_run_state(rule)
                        except KeyError:
                            break  # rule was deleted while this run was in flight
                run.status = "interrupted" if interrupted else "completed"
                if rule.export_dir and run.matches:
                    export_run_matches(rule, run, now)

        if run.ok and run.status == "completed" and rule.alert_status and rule.status_key:
            from app.rule_alerts import check_rule

            check_rule(rule, studies, now, self.store.data_dir, getattr(self, "audit", None))
        run.duration_ms = (time.perf_counter() - started) * 1000
        run.status_counts = dict(sorted(status_counts.items()))
        run.day_counts = {day: dict(sorted(counts.items())) for day, counts in sorted(day_counts.items())}
        run.modality_counts = {label: dict(sorted(kinds.items())) for label, kinds in sorted(modality_counts.items())}
        if rule.export_dir and rule.status_key and run.status != "interrupted":
            write_status_snapshot(rule, run, now, status_counts)
        return self._finish_run(rule, run, now)

    def _finish_run(self, rule: RouteRule, run: RouteRun, now: datetime) -> RouteRun:
        """Record the run on the rule (last run, next run) and in the history."""
        rule.last_run_at = now
        rule.last_run_ok = run.ok
        rule.last_error = run.error
        # Scheduling is only this run's business while the rule is (still)
        # active — a status flip requested mid-run (Pause/Stop) already wrote
        # its own next_run_at and must not be raced by a stale recompute here.
        current = self.store.get_route_rule(rule.id)
        if current is not None:
            if current.status == "active":
                rule.next_run_at = compute_next_run(rule, now)
            else:
                rule.next_run_at = current.next_run_at
            try:
                self.store.save_route_rule_run_state(rule)
            except KeyError:
                pass  # rule was deleted while this run was in flight
        self.store.add_route_run(run)
        return run

    def _run_folder_watch(
        self, rule: RouteRule, now: datetime, started: float, interrupt: threading.Event | None
    ) -> RouteRun:
        """A "watch a folder" rule (PDFs or DICOM): send what is in the folder, move what was stored."""
        config = self.store.load()
        run = RouteRun(rule_id=rule.id, rule_name=rule.name, started_at=now)
        remote = config.get_remote(rule.pdf_destination_id)
        try:
            local = config.calling_ae(rule.pdf_identity_id or None)
        except KeyError:
            local = None
        if remote is None:
            run.ok, run.error = False, "The PACS this rule sends to is no longer configured."
        elif local is None:
            run.ok, run.error = False, "The virtual AE this rule presents as no longer exists."
        elif interrupt is not None and interrupt.is_set():
            run.status = "interrupted"
        else:
            try:
                if rule.kind == "dicom_folder":
                    outcome, sent_keys = run_dicom_watch(
                        rule, local, remote, now, interrupt, workdir=self.store.data_dir / "router_tmp" / rule.id
                    )
                else:
                    outcome, sent_keys = run_watch(rule, local, remote, now, interrupt)
            except WatchError as exc:
                run.ok, run.error = False, str(exc)
            else:
                run.matches = outcome.matches
                run.matched_count = run.new_count = outcome.sent + outcome.failed
                run.status_counts = {
                    label: number
                    for label, number in (("Sent", outcome.sent), ("Failed", outcome.failed), ("Waiting", outcome.waiting))
                    if number
                }
                if outcome.sent or outcome.failed:
                    run.day_counts = {
                        now.astimezone().date().isoformat(): {
                            label: number for label, number in (("Sent", outcome.sent), ("Failed", outcome.failed)) if number
                        }
                    }
                    run.day_counts_mode = "add"
                rule.mark_pdf_sent(sent_keys)
                if outcome.failed:
                    run.ok = False
                    unit = "PDF" if rule.kind == "pdf_folder" else "item"
                    run.error = (
                        f"{outcome.failed} {unit}{'s' if outcome.failed != 1 else ''} could not be sent; they are tried again next run"
                        + (" unless they were not valid PDFs." if rule.kind == "pdf_folder" else ".")
                    )
                if outcome.stuck:
                    run.ok = False
                    run.error = (run.error + " " if run.error else "") + (
                        f"{outcome.stuck} {'file' if rule.kind == 'pdf_folder' else 'item'}{'s' if outcome.stuck != 1 else ''} could not be moved into the Sent folder; "
                        "check that the app's account may write to the watch folder."
                    )
                log.info(
                    "%s watch %s: %d sent, %d failed, %d waiting%s",
                    "PDF" if rule.kind == "pdf_folder" else "DICOM",
                    rule.name, outcome.sent, outcome.failed, outcome.waiting,
                    f", {outcome.more} more next run" if outcome.more else "",
                )
        run.duration_ms = (time.perf_counter() - started) * 1000
        return self._finish_run(rule, run, now)

    def _expand_targets(
        self, local: LocalAE, remote: RemoteNode, rule: RouteRule, study: dict[str, str]
    ) -> list[dict[str, str]]:
        """One target per study (STUDY level) or per matching series (SERIES level)."""
        if rule.level != "SERIES":
            return [{**study, "series_instance_uid": ""}]
        ok, series_datasets, error = _run_find(
            local, remote, _series_identifier(rule, study["study_instance_uid"])
        )
        if not ok:
            return [{**study, "series_instance_uid": "", "_error": error}]
        targets = []
        for ds in series_datasets:
            series_uid = _text(ds, "SeriesInstanceUID")
            if not series_uid:
                continue
            targets.append(
                {
                    **study,
                    "series_instance_uid": series_uid,
                    "modality": _text(ds, "Modality") or study["modality"],
                    "study_description": _text(ds, "SeriesDescription") or study["study_description"],
                }
            )
        return targets

    def _retrieve_and_forward(
        self,
        local: LocalAE,
        remote: RemoteNode,
        destinations: list[RemoteNode],
        match: RouteMatch,
    ) -> bool:
        move_ready = bool(local.storage_scp_enabled and self.storage_scp.running)
        if not move_ready and remote_method(remote) == C_MOVE:
            match.status = "failed"
            match.error = "Local Storage SCP is not enabled/listening; cannot C-MOVE here."
            return False
        if not destinations:
            match.status = "failed"
            match.error = "No configured destination is reachable in the current config."
            return False

        dest_ae = local.ae_title
        datasets, error = _retrieve(
            local, remote, dest_ae, match.study_instance_uid, match.series_instance_uid, move_ready
        )
        if not datasets:
            match.status = "failed"
            match.error = error or "The retrieve returned no objects."
            return False
        match.status = "retrieved"

        failures: list[str] = []
        for destination in destinations:
            stored, forward_error = _forward(local, destination, datasets)
            if stored < len(datasets):
                failures.append(f"{destination.name}: {forward_error or f'{stored}/{len(datasets)} stored'}")
        if failures:
            match.status = "failed"
            match.error = "; ".join(failures)
            return False
        match.status = "forwarded"
        return True
