"""Radiology exams per day and modality, for the dashboard.

A saved Dicomtag Analytics query (Study level, with Study Instance UID, Study Date and Modalities in Study) says
which studies to look at. The Vue PACS ignores the Practice Settings Code (07a3,105c) in a C-FIND, so the code is read
from one image of each new study. A study whose code matches (24_01 for radiology) adds 1 to its day for every one of
its modalities. Only counts are kept per day, plus the UID of every study already looked at so none is fetched twice.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import threading
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from pydantic import BaseModel, Field, ValidationError, field_validator
from pydicom.dataset import Dataset
from pynetdicom.sop_class import StudyRootQueryRetrieveInformationModelFind

from app.applog import log
from app.dicom_client import associate
from app.models import LocalAE, RemoteNode, SavedQuery
from app.retrieve import C_MOVE, remote_method
from app.store import ConfigStore
from app.tools.find_keys import build_identifier
from app.tools.pixel_redact import IMAGE_COLUMNS, SERIES_COLUMNS, _child_query, retrieve_preview_instance

PRIVATE_CREATOR = "ELSCINT1"
CODE_GROUP, CODE_ELEMENT = 0x07A3, 0x5C  # (07a3,105c) is element 0x5c of the ELSCINT1 private block
REQUIRED_RETURN_KEYS = ("StudyInstanceUID", "StudyDate", "ModalitiesInStudy")
KEEP_DAYS = 400
GIVE_UP_AFTER = 5
TICK_SECONDS = 60


def _now() -> datetime:
    return datetime.now(timezone.utc)


class ModalityHistorySettings(BaseModel):
    enabled: bool = False
    query_id: str = ""
    practice_code: str = "24_01"
    interval_minutes: int = Field(default=60, ge=5, le=1440)
    max_per_run: int = Field(default=200, ge=1, le=5000)
    pause_ms: int = Field(default=200, ge=0, le=10000)
    ignore_modalities: list[str] = Field(default_factory=lambda: ["SR", "PR", "KO"])
    days_shown: int = Field(default=30, ge=7, le=120)

    @field_validator("practice_code")
    @classmethod
    def _code(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Enter the practice settings code to count, for example 24_01.")
        return value

    @field_validator("ignore_modalities", mode="before")
    @classmethod
    def _ignored(cls, value: Any) -> list[str]:
        if isinstance(value, str):
            value = re.split(r"[,\s\\]+", value)
        return sorted({str(item).strip().upper() for item in value if str(item).strip()})


class ModalityHistoryState(BaseModel):
    days: dict[str, dict[str, int]] = Field(default_factory=dict)  # "2026-12-14" -> {"CT": 12, "DX": 40}
    seen: dict[str, str] = Field(default_factory=dict)  # study UID -> study day it was counted on
    failed: dict[str, int] = Field(default_factory=dict)  # study UID -> failed attempts so far
    last_run: datetime | None = None
    last_ok: bool = True
    last_message: str = ""


class ModalityHistoryFiles:
    def __init__(self, data_dir: Path | str) -> None:
        self.settings_path = Path(data_dir) / "modality_history_settings.json"
        self.state_path = Path(data_dir) / "modality_history.json"
        self._lock = threading.RLock()

    def _write(self, path: Path, payload: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".tmp-", suffix=".json", dir=path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2, default=str)
            os.replace(tmp, path)
        except Exception:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise

    def load_settings(self) -> ModalityHistorySettings:
        with self._lock:
            try:
                return ModalityHistorySettings.model_validate(json.loads(self.settings_path.read_text(encoding="utf-8")))
            except (OSError, ValueError, ValidationError):
                return ModalityHistorySettings()

    def save_settings(self, settings: ModalityHistorySettings) -> ModalityHistorySettings:
        with self._lock:
            self._write(self.settings_path, settings.model_dump())
            return settings

    def load_state(self) -> ModalityHistoryState:
        with self._lock:
            try:
                return ModalityHistoryState.model_validate(json.loads(self.state_path.read_text(encoding="utf-8")))
            except (OSError, ValueError, ValidationError):
                return ModalityHistoryState()

    def save_state(self, state: ModalityHistoryState) -> None:
        with self._lock:
            self._write(self.state_path, state.model_dump(mode="json"))


# --- reading the pieces -----------------------------------------------------------------------------------------------


def date_filter(query: SavedQuery, today: date) -> str:
    """The Study Date match value for a saved query, recomputed for ``today`` when it was saved with a preset."""
    preset = query.date_preset
    fmt = "%Y%m%d"
    if preset == "today":
        return today.strftime(fmt)
    if preset == "yesterday":
        return (today - timedelta(days=1)).strftime(fmt)
    if preset in ("7", "30"):
        return f"{(today - timedelta(days=int(preset) - 1)).strftime(fmt)}-{today.strftime(fmt)}"
    if preset == "month":
        return f"{today.replace(day=1).strftime(fmt)}-{today.strftime(fmt)}"
    return query.values.get("StudyDate", "")


def study_identifier(query: SavedQuery, today: date) -> Dataset:
    """The Study level C-FIND of the saved query, always asking for the UID, date and modalities."""
    values = dict(query.values)
    day = date_filter(query, today)
    if day:
        values["StudyDate"] = day
    include = list(dict.fromkeys([*query.include, *REQUIRED_RETURN_KEYS]))
    return build_identifier("STUDY", values, include)


def _text(ds: Dataset, keyword: str) -> str:
    value = ds.get(keyword)
    if value is None:
        return ""
    if isinstance(value, (list, tuple)) or value.__class__.__name__ == "MultiValue":
        return "\\".join(str(part).strip() for part in value if str(part).strip())
    return str(value).strip()


def iso_day(value: str) -> str:
    digits = re.sub(r"\D", "", value or "")[:8]
    if len(digits) != 8:
        return ""
    return f"{digits[:4]}-{digits[4:6]}-{digits[6:]}"


def modalities_of(raw: str, ignored: list[str]) -> list[str]:
    """The exam modalities of a study: DX\\SR gives ["DX"] when SR is ignored."""
    found = {part.strip().upper() for part in re.split(r"[\\,/+ ]+", raw or "") if part.strip()}
    return sorted(found - set(ignored))


def practice_code(ds: Dataset) -> str:
    """The trimmed Practice Settings Code of a retrieved image, or "" when the file does not carry it."""
    try:
        block = ds.private_block(CODE_GROUP, PRIVATE_CREATOR)
        value = block[CODE_ELEMENT].value
    except Exception:  # noqa: BLE001 - no such creator or element
        element = ds.get((CODE_GROUP, 0x1000 | CODE_ELEMENT))
        value = element.value if element is not None else ""
    if isinstance(value, bytes):
        value = value.decode("ascii", "replace")
    return str(value or "").strip().strip("\x00").strip()


def first_instance(local: LocalAE, remote: RemoteNode, study_uid: str, skip: list[str]) -> tuple[dict[str, str] | None, str]:
    """One image to read the code from: the first image of the first series that is not a report or presentation."""
    assoc = None
    try:
        from app.qido import use_qido

        if not use_qido(remote):
            _ae, assoc = associate(local, remote, [StudyRootQueryRetrieveInformationModelFind])
            if not getattr(assoc, "is_established", False) or not assoc.accepted_contexts:
                return None, "The PACS did not accept the Study Root Query/Retrieve FIND."
        series, error = _child_query(local, remote, assoc, "SERIES", {"StudyInstanceUID": study_uid}, SERIES_COLUMNS, 200)
        if not series:
            return None, error or "The study lists no series."
        wanted = [row for row in series if row.get("Modality", "").upper() not in skip] or series
        series_uid = wanted[0].get("SeriesInstanceUID", "")
        images, error = _child_query(
            local, remote, assoc, "IMAGE", {"StudyInstanceUID": study_uid, "SeriesInstanceUID": series_uid}, IMAGE_COLUMNS, 1
        )
        if not images:
            return None, error or "The series lists no images."
        return {"study": study_uid, "series": series_uid, "sop": images[0].get("SOPInstanceUID", "")}, ""
    except Exception as exc:  # noqa: BLE001
        return None, f"{type(exc).__name__}: {exc}"
    finally:
        if assoc is not None and getattr(assoc, "is_established", False):
            try:
                assoc.release()
            except Exception:  # noqa: BLE001
                pass


def fetch_code(local: LocalAE, remote: RemoteNode, study_uid: str, skip: list[str], move_ready: bool) -> tuple[str | None, str]:
    """(code, "") for a study, or (None, why not). Retrieves exactly one image and keeps nothing of it."""
    instance, error = first_instance(local, remote, study_uid, skip)
    if instance is None:
        return None, error
    ds, error = retrieve_preview_instance(
        local, remote, instance["study"], instance["series"], instance["sop"], local.ae_title, move_ready
    )
    if ds is None:
        return None, error or "The retrieve returned no image."
    return practice_code(ds), ""


# --- one pass ---------------------------------------------------------------------------------------------------------

Find = Callable[[LocalAE, RemoteNode, Dataset], tuple[bool, list[Dataset], str]]
Fetch = Callable[[LocalAE, RemoteNode, str, list[str], bool], tuple["str | None", str]]


def run_once(
    settings: ModalityHistorySettings,
    state: ModalityHistoryState,
    query: SavedQuery,
    local: LocalAE,
    remote: RemoteNode,
    *,
    find: Find,
    fetch: Fetch,
    move_ready: bool,
    now: datetime,
    stop: threading.Event | None = None,
    pause: Callable[[float], None] = time.sleep,
) -> str:
    """Look up the studies not seen yet and add the matching ones to the daily counts. Returns a one line summary."""
    identifier = study_identifier(query, now.astimezone().date())
    ok, records, error = find(local, remote, identifier)
    if not ok:
        raise RuntimeError(error or "The study query failed.")
    target = settings.practice_code.casefold()
    looked = counted = matched = skipped = failures = 0
    for record in records:
        if stop is not None and stop.is_set():
            break
        uid = _text(record, "StudyInstanceUID")
        day = iso_day(_text(record, "StudyDate"))
        if not uid or not day or uid in state.seen:
            continue
        if state.failed.get(uid, 0) >= GIVE_UP_AFTER:
            continue
        mods = modalities_of(_text(record, "ModalitiesInStudy"), settings.ignore_modalities)
        if looked >= settings.max_per_run:
            skipped += 1
            continue
        looked += 1
        code, why = fetch(local, remote, uid, settings.ignore_modalities, move_ready)
        if code is None:
            state.failed[uid] = state.failed.get(uid, 0) + 1
            failures += 1
            log.info("Modality history: study %s skipped this run: %s", uid, why)
        else:
            state.failed.pop(uid, None)
            state.seen[uid] = day
            if code.strip().casefold() == target and mods:
                matched += 1
                bucket = state.days.setdefault(day, {})
                for modality in mods:
                    bucket[modality] = bucket.get(modality, 0) + 1
                    counted += 1
        pause(settings.pause_ms / 1000)
    _prune(state, now)
    parts = [f"{len(records)} studies in the query", f"{looked} looked up", f"{matched} with code {settings.practice_code}"]
    if failures:
        parts.append(f"{failures} could not be read (tried again next time)")
    if skipped:
        parts.append(f"{skipped} left for the next run (limit {settings.max_per_run} per run)")
    return ", ".join(parts)


def _prune(state: ModalityHistoryState, now: datetime) -> None:
    oldest = (now.date() - timedelta(days=KEEP_DAYS)).isoformat()
    for day in [d for d in state.days if d < oldest]:
        del state.days[day]
    for uid in [u for u, d in state.seen.items() if d < oldest]:
        del state.seen[uid]


# --- the scheduler ----------------------------------------------------------------------------------------------------


class ModalityHistory:
    def __init__(self, store: ConfigStore, storage_scp: Any) -> None:
        self.store = store
        self.storage_scp = storage_scp
        self.files = ModalityHistoryFiles(store.data_dir)
        self.audit: Any = None  # set by create_app
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._run_lock = threading.Lock()
        self._next_due: datetime | None = None

    def start(self) -> None:
        if self._thread is not None:
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, name="modality-history", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=5)
        self._thread = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    @property
    def busy(self) -> bool:
        return self._run_lock.locked()

    @property
    def next_due(self) -> datetime | None:
        return self._next_due

    def reset(self) -> None:
        self._next_due = None

    def _loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                self.tick()
            except Exception as exc:  # noqa: BLE001
                log.warning("Modality history tick failed: %s", exc)
            self._stop_event.wait(TICK_SECONDS)

    def tick(self, now: datetime | None = None) -> bool:
        now = now or _now()
        settings = self.files.load_settings()
        if not settings.enabled:
            self._next_due = None
            return False
        if self._next_due is None:
            self._next_due = now  # first look soon after switching on
        if now < self._next_due:
            return False
        self.run(now)
        self._next_due = _now() + timedelta(minutes=settings.interval_minutes)
        return True

    def run(self, now: datetime | None = None) -> str:
        """One pass now. Returns the summary, or raises nothing: a failure is recorded in the state instead."""
        if not self._run_lock.acquire(blocking=False):
            return "A pass is already running."
        now = now or _now()
        state = self.files.load_state()
        message = ""
        try:
            settings = self.files.load_settings()
            query = self.store.get_saved_query(settings.query_id) if settings.query_id else None
            if query is None:
                raise RuntimeError("Pick a saved query in the settings.")
            config = self.store.load()
            remote = config.get_remote(query.remote_id)
            if remote is None:
                raise RuntimeError("The node of the saved query no longer exists.")
            local = config.local
            move_ready = bool(local.storage_scp_enabled and getattr(self.storage_scp, "running", False))
            if not move_ready and remote_method(remote) == C_MOVE:
                raise RuntimeError("This node needs C-MOVE and the local Storage SCP is not listening. Switch it on under Local DICOM AE.")
            from app.router_scheduler import _run_find

            message = run_once(
                settings, state, query, local, remote,
                find=_run_find, fetch=fetch_code, move_ready=move_ready, now=now, stop=self._stop_event,
            )
            state.last_ok = True
        except Exception as exc:  # noqa: BLE001
            message = f"{type(exc).__name__}: {exc}" if not isinstance(exc, RuntimeError) else str(exc)
            state.last_ok = False
            log.warning("Modality history pass failed: %s", message)
        finally:
            state.last_run = now
            state.last_message = message
            self.files.save_state(state)
            self._run_lock.release()
        return state.last_message

    def counts(self, days: int, today: date | None = None) -> list[tuple[str, dict[str, int]]]:
        """(day, {modality: n}) for the last ``days`` days up to today, oldest first, empty days included."""
        today = today or date.today()
        state = self.files.load_state()
        out = []
        for offset in range(days - 1, -1, -1):
            day = (today - timedelta(days=offset)).isoformat()
            out.append((day, dict(state.days.get(day, {}))))
        return out
