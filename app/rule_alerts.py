"""Alert when exams stay in one status for too long (for example PENDING FINAL), through the Node health webhook.

A Dicom Router rule with a status check key counts its matched exams per status at every check. When the rule also has an
*alert status* and an *alert after* time, this module remembers when each exam was first seen in that status. An exam
that is still in it after the set time counts as stuck, and one message is sent for the exams that became stuck since the
last check. An exam that leaves the status is forgotten, so one that comes back starts again.

Only a short hash of the Study Instance UID is kept (in ``route_alerts.json``); messages hold counts and the rule name,
never a patient name, ID or accession number.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from app.applog import log
from app.health_monitor import HealthFiles, send_webhook
from app.models import RouteRule

ALERT_ACTOR = "(router alerts)"
_lock = threading.RLock()


def _key(study_uid: str) -> str:
    return hashlib.sha256(study_uid.encode()).hexdigest()[:16]


def _load(path: Path) -> dict:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(path: Path, state: dict) -> None:
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", suffix=".json", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(state, handle)
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _age(minutes: float) -> str:
    minutes = int(minutes)
    if minutes < 120:
        return f"{minutes} min"
    return f"{minutes // 60} h {minutes % 60:02d} min"


def stuck_exams(rule: RouteRule, studies: Iterable[dict], now: datetime, data_dir: Path) -> tuple[int, int, float]:
    """Update what is remembered for ``rule`` and return (stuck now, newly stuck, age in minutes of the oldest stuck one)."""
    wanted = rule.alert_status.strip().casefold()
    path = Path(data_dir) / "route_alerts.json"
    with _lock:
        state = _load(path)
        old = state.get(rule.id, {})
        current: dict[str, dict] = {}
        for study in studies:
            if str(study.get("status", "")).strip().casefold() != wanted:
                continue
            key = _key(study["study_instance_uid"])
            current[key] = old.get(key) or {"since": now.astimezone(timezone.utc).isoformat(), "alerted": False}
        stuck = newly = 0
        oldest = 0.0
        for entry in current.values():
            try:
                age = (now - datetime.fromisoformat(entry["since"])).total_seconds() / 60
            except (ValueError, TypeError):
                entry["since"] = now.astimezone(timezone.utc).isoformat()
                continue
            if age >= rule.alert_after_minutes:
                stuck += 1
                oldest = max(oldest, age)
                if not entry["alerted"]:
                    newly += 1
        if newly:
            for entry in current.values():
                entry["alerted"] = entry["alerted"] or _is_due(entry, now, rule.alert_after_minutes)
        state[rule.id] = current
        _save(path, state)
    return stuck, newly, oldest


def _is_due(entry: dict, now: datetime, after: int) -> bool:
    try:
        return (now - datetime.fromisoformat(entry["since"])).total_seconds() / 60 >= after
    except (ValueError, TypeError):
        return False


def forget_rule(rule_id: str, data_dir: Path) -> None:
    path = Path(data_dir) / "route_alerts.json"
    with _lock:
        state = _load(path)
        if state.pop(rule_id, None) is not None:
            _save(path, state)


def check_rule(rule: RouteRule, studies: list[dict], now: datetime, data_dir: Path, audit=None) -> str:
    """Send the message for a rule whose exams got stuck. Returns "" when nothing was due or it was sent, else the reason."""
    if not rule.alert_status or not rule.status_key:
        return ""
    try:
        stuck, newly, oldest = stuck_exams(rule, studies, now, data_dir)
    except Exception:  # noqa: BLE001 - an alert must never break a run
        log.exception("Router alert: could not update the state of rule %s", rule.name)
        return "state error"
    if not newly:
        return ""
    noun = "exam is" if stuck == 1 else "exams are"
    text = (
        f"Dicommunication: {stuck} {noun} stuck in {rule.alert_status} on rule '{rule.name}' "
        f"for more than {_age(rule.alert_after_minutes)} (the oldest for {_age(oldest)})."
    )
    log.warning("Router alert: %s", text)
    if audit is not None:
        try:
            audit.record(
                user=ALERT_ACTOR, action="Router alert", status="failed",
                detail=f"rule={rule.name} · {stuck} stuck in {rule.alert_status} · oldest {_age(oldest)}",
            )
        except Exception:  # noqa: BLE001
            log.exception("Could not write the audit entry for the alert of %s", rule.name)
    settings = HealthFiles(data_dir).load_settings()
    if not settings.webhook_url:
        return "No webhook URL is set (Configuration > Node health)."
    error = send_webhook(settings, text, rule=rule.name, status=rule.alert_status, stuck=stuck, state="stuck")
    if error:
        log.warning("Router alert: the webhook could not be reached: %s", error)
        # Try again at the next check instead of losing the alert.
        with _lock:
            path = Path(data_dir) / "route_alerts.json"
            state = _load(path)
            for entry in state.get(rule.id, {}).values():
                entry["alerted"] = False
            _save(path, state)
    return error
