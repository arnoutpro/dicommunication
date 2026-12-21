"""Scheduled health checks of the remote nodes, with an alert when one stops answering.

Off by default. When it is on, a background thread runs a C-ECHO against every node (except the ones switched off in
their settings) every few minutes, keeps a short history for each node, and tells somebody when a node goes down and
when it comes back: in the app log, in the audit log and, when a webhook URL is set, with a JSON message that Slack,
Teams (incoming webhook), Mattermost and similar tools accept. A node is called down only after several failed checks
in a row, so one lost packet does not send an alert.

Nothing here touches patient data: a check is an association and a C-ECHO. The history holds times, the result and the
duration; messages hold the node's name, AE Title, address and the reason a connection failed.
"""

from __future__ import annotations

import json
import os
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, Field, ValidationError, field_validator

from app.applog import log
from app.models import LocalAE, RemoteNode
from app.store import ConfigStore

HISTORY_LIMIT = 288  # a day of checks at the default five minutes
TICK_SECONDS = 5.0
MAX_WORKERS = 8
HEALTH_ACTOR = "(health monitor)"
Status = Literal["up", "down", "unknown"]


def _now() -> datetime:
    return datetime.now(timezone.utc)


class HealthSettings(BaseModel):
    enabled: bool = False
    interval_minutes: int = Field(default=5, ge=1, le=1440)
    failures_before_alert: int = Field(default=2, ge=1, le=20)  # failed checks in a row before a node counts as down
    notify_recovery: bool = True
    webhook_url: str = ""  # kept in the data folder, never shown again
    webhook_verify_tls: bool = True

    @field_validator("webhook_url")
    @classmethod
    def _webhook_url(cls, value: str) -> str:
        value = (value or "").strip()
        if not value:
            return ""
        parts = urlsplit(value)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            raise ValueError("The webhook URL must start with http:// or https://")
        if "\n" in value or "\r" in value:
            raise ValueError("The webhook URL must be one line")
        return value


class Check(BaseModel):
    t: datetime
    ok: bool
    ms: float = 0.0


class NodeHealth(BaseModel):
    status: Status = "unknown"
    consecutive_failures: int = 0
    last_checked: datetime | None = None
    last_ok: datetime | None = None
    last_change: datetime | None = None
    last_message: str = ""
    history: list[Check] = Field(default_factory=list)

    def uptime_percent(self) -> float | None:
        if not self.history:
            return None
        return round(100.0 * sum(1 for check in self.history if check.ok) / len(self.history), 1)


class HealthFiles:
    """The settings and the state, two small JSON files in the data folder."""

    def __init__(self, data_dir: Path | str) -> None:
        self.settings_path = Path(data_dir) / "health_settings.json"
        self.state_path = Path(data_dir) / "health.json"
        self._lock = threading.RLock()

    def _write(self, path: Path, payload: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".tmp-", suffix=".json", dir=path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2)
            os.replace(tmp, path)
        except Exception:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise

    def load_settings(self) -> HealthSettings:
        with self._lock:
            try:
                return HealthSettings.model_validate(json.loads(self.settings_path.read_text(encoding="utf-8")))
            except (OSError, ValueError, ValidationError):
                return HealthSettings()

    def save_settings(self, settings: HealthSettings) -> HealthSettings:
        with self._lock:
            self._write(self.settings_path, settings.model_dump())
            return settings

    def load_state(self) -> dict[str, NodeHealth]:
        with self._lock:
            try:
                raw = json.loads(self.state_path.read_text(encoding="utf-8"))
                return {key: NodeHealth.model_validate(value) for key, value in raw.items()}
            except (OSError, ValueError, ValidationError, AttributeError):
                return {}

    def save_state(self, state: dict[str, NodeHealth]) -> None:
        with self._lock:
            self._write(self.state_path, {key: value.model_dump(mode="json") for key, value in state.items()})


def check_node(local: LocalAE, remote: RemoteNode) -> tuple[bool, float, str]:
    """One C-ECHO against the node: (ok, milliseconds, the reason when it failed)."""
    from app.tools import get_tool

    started = time.perf_counter()
    try:
        result = get_tool("c-echo").run(local, remote)
    except Exception as exc:  # noqa: BLE001
        return False, round((time.perf_counter() - started) * 1000, 1), f"{type(exc).__name__}: {exc}"
    ms = round((time.perf_counter() - started) * 1000, 1)
    if result.ok:
        return True, ms, ""
    failed = next((step for step in result.steps if not step.ok), None)
    return False, ms, (failed.message if failed else result.summary)[:300]


def is_teams_webhook(url: str) -> bool:
    """A Microsoft Teams webhook: the Workflows ("When a Teams webhook request is received") or the older connector URL."""
    host = (urlsplit(url).hostname or "").lower()
    return host.endswith((".logic.azure.com", ".powerplatform.com", ".webhook.office.com", ".office.com")) or host == "webhook.office.com"


def webhook_payload(url: str, text: str, **fields: Any) -> dict[str, Any]:
    """Slack, Mattermost and similar tools read ``text``. Teams Workflows only accept a message with an Adaptive Card."""
    if is_teams_webhook(url):
        card = {
            "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
            "type": "AdaptiveCard",
            "version": "1.4",
            "body": [{"type": "TextBlock", "text": text, "wrap": True}],
        }
        return {
            "type": "message",
            "attachments": [{"contentType": "application/vnd.microsoft.card.adaptive", "contentUrl": None, "content": card}],
        }
    return {"text": text, "source": "Dicommunication", **fields}


def send_webhook(settings: HealthSettings, text: str, **fields: Any) -> str:
    """POST the message as JSON (``text`` is what Slack and Mattermost show; Teams gets an Adaptive Card). Returns "" or the reason it failed."""
    from app.dicomweb_client import request

    if not settings.webhook_url:
        return "No webhook URL is set."
    body = json.dumps(webhook_payload(settings.webhook_url, text, **fields)).encode()
    reply = request(
        settings.webhook_url,
        method="POST",
        headers={"Content-Type": "application/json", "Accept": "*/*"},
        timeout=10.0,
        verify_tls=settings.webhook_verify_tls,
        data=body,
        cap=64 * 1024,
    )
    if reply.error:
        return reply.error
    if not 200 <= reply.status < 300:
        return f"The webhook answered HTTP {reply.status}."
    return ""


class HealthMonitor:
    def __init__(self, store: ConfigStore) -> None:
        self.store = store
        self.files = HealthFiles(store.data_dir)
        self.audit: Any = None  # set by create_app
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._run_lock = threading.Lock()
        self._next_due: datetime | None = None

    # --- thread -------------------------------------------------------------------------------

    def start(self) -> None:
        if self._thread is not None:
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, name="health-monitor", daemon=True)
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
                self.tick()
            except Exception as exc:  # noqa: BLE001
                log.warning("Health monitor tick failed: %s", exc)
            self._stop_event.wait(TICK_SECONDS)

    def tick(self, now: datetime | None = None) -> bool:
        """Run the checks when they are due. True when a round ran."""
        settings = self.files.load_settings()
        if not settings.enabled:
            self._next_due = None
            return False
        now = now or _now()
        if self._next_due is None:
            self._next_due = now  # the first round runs as soon as the monitor is on
        if now < self._next_due:
            return False
        self.check_all(now)
        self._next_due = now + timedelta(minutes=settings.interval_minutes)
        return True

    def reset(self) -> None:
        """After the settings changed: run the next round as soon as the monitor is on."""
        self._next_due = None

    @property
    def next_due(self) -> datetime | None:
        return self._next_due

    # --- the checks ---------------------------------------------------------------------------

    def monitored(self) -> list[RemoteNode]:
        return [remote for remote in self.store.load().remotes if remote.health_check]

    def check_all(self, now: datetime | None = None) -> dict[str, NodeHealth]:
        """Check every monitored node now (in parallel), update the history, and alert on a change."""
        with self._run_lock:
            config = self.store.load()
            remotes = [remote for remote in config.remotes if remote.health_check]
            settings = self.files.load_settings()
            now = now or _now()
            outcomes: dict[str, tuple[bool, float, str]] = {}
            if remotes:
                local = config.local.model_copy(update={"timeout_seconds": min(float(config.local.timeout_seconds), 8.0)})
                with ThreadPoolExecutor(max_workers=min(MAX_WORKERS, len(remotes))) as pool:
                    futures = {remote.id: pool.submit(check_node, local, remote) for remote in remotes}
                    outcomes = {rid: future.result() for rid, future in futures.items()}
            state = self.files.load_state()
            known = {remote.id for remote in config.remotes}
            for stale in [rid for rid in state if rid not in known]:
                del state[stale]  # a node that was deleted
            for remote in remotes:
                ok, ms, message = outcomes[remote.id]
                self._apply(state.setdefault(remote.id, NodeHealth()), remote, settings, ok, ms, message, now)
            self.files.save_state(state)
            return state

    def _apply(self, health: NodeHealth, remote: RemoteNode, settings: HealthSettings, ok: bool, ms: float, message: str, now: datetime) -> None:
        health.last_checked = now
        health.history.append(Check(t=now, ok=ok, ms=ms))
        del health.history[:-HISTORY_LIMIT]
        previous = health.status
        if ok:
            health.consecutive_failures = 0
            health.last_ok = now
            health.last_message = ""
            health.status = "up"
            if previous == "down":
                health.last_change = now
                self._alert(remote, settings, recovered=True, health=health)
            elif previous == "unknown":
                health.last_change = now
        else:
            health.consecutive_failures += 1
            health.last_message = message
            if health.consecutive_failures >= settings.failures_before_alert and previous != "down":
                health.status = "down"
                health.last_change = now
                self._alert(remote, settings, recovered=False, health=health)
            elif previous == "unknown" and health.consecutive_failures < settings.failures_before_alert:
                pass  # not enough failures yet to call it down; it stays unknown

    # --- alerts -------------------------------------------------------------------------------

    def _alert(self, remote: RemoteNode, settings: HealthSettings, *, recovered: bool, health: NodeHealth) -> None:
        where = f"{remote.name} ({remote.ae_title} at {remote.connect_host}:{remote.port})"
        if recovered:
            text = f"Dicommunication: {where} answers again."
            log.info("Node health: %s answers again", where)
        else:
            text = f"Dicommunication: {where} is not answering after {health.consecutive_failures} failed checks. {health.last_message}".strip()
            log.warning("Node health: %s is down: %s", where, health.last_message)
        if self.audit is not None:
            try:
                self.audit.record(
                    user=HEALTH_ACTOR, action="Node health", status="ok" if recovered else "failed",
                    detail=f"node={remote.name} · " + ("back up" if recovered else f"down after {health.consecutive_failures} failed checks"),
                )
            except Exception:  # noqa: BLE001
                log.exception("Could not write the audit entry for the health of %s", remote.name)
        if settings.webhook_url and (not recovered or settings.notify_recovery):
            error = send_webhook(
                settings, text, node=remote.name, ae_title=remote.ae_title, state="up" if recovered else "down",
            )
            if error:
                log.warning("Node health: the webhook could not be reached: %s", error)

    # --- for the pages ------------------------------------------------------------------------

    def snapshot(self) -> list[tuple[RemoteNode, NodeHealth | None]]:
        state = self.files.load_state()
        return [(remote, state.get(remote.id)) for remote in self.store.load().dicom_remotes]
