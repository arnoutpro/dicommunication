"""An optional check for a newer release. It only tells; it never downloads or installs anything.

Off by default. When it is on, the app asks GitHub's public releases API once a day for the latest release and compares
its tag with the running version. The request carries nothing about this installation (no version, no host name, no
settings). If the release is newer, the About page and the sidebar say so and link to the release page, and to the
installers attached to it (Windows .msi, macOS .dmg). The links are for the person to click: nothing is downloaded by
the app itself.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from pydantic import BaseModel, ValidationError

from app import dicomweb_client
from app.applog import log

RELEASES_URL = "https://api.github.com/repos/arnoutpro/dicommunication/releases/latest"
CHECK_EVERY = timedelta(hours=24)
RETRY_AFTER_ERROR = timedelta(hours=1)
TICK_SECONDS = 30.0
TIMEOUT_SECONDS = 10.0
RELEASE_HOSTS = {"github.com", "www.github.com"}
DOWNLOAD_PREFIX = "/arnoutpro/dicommunication/releases/download/"
INSTALLER_LABELS = {".msi": "Windows installer", ".dmg": "macOS installer"}


class UpdateSettings(BaseModel):
    enabled: bool = False


class Download(BaseModel):
    name: str
    url: str
    size: int = 0
    label: str = ""

    @property
    def megabytes(self) -> str:
        return f"{self.size / (1024 * 1024):.0f} MB" if self.size else ""


class UpdateState(BaseModel):
    last_checked: datetime | None = None
    latest_version: str = ""
    release_url: str = ""
    published: str = ""
    downloads: list[Download] = []
    error: str = ""


_VERSION = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)")


def parse_version(text: str) -> tuple[int, int, int] | None:
    found = _VERSION.match((text or "").strip())
    return tuple(int(part) for part in found.groups()) if found else None  # type: ignore[return-value]


def is_newer(candidate: str, current: str) -> bool:
    new, old = parse_version(candidate), parse_version(current)
    return bool(new and old and new > old)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _release_url(value: Any) -> str:
    """The release page, only when it is a plain https link to GitHub (it is shown as a link on every page)."""
    parsed = urlparse(str(value or ""))
    return str(value) if parsed.scheme == "https" and parsed.hostname in RELEASE_HOSTS else ""


def _downloads(assets: Any) -> list[Download]:
    """The installers attached to the release: only .msi and .dmg files, only plain https links to this project's
    release downloads on GitHub (they are shown as links on every page)."""
    found: list[Download] = []
    for asset in assets if isinstance(assets, list) else []:
        if not isinstance(asset, dict):
            continue
        name, url = str(asset.get("name") or ""), str(asset.get("browser_download_url") or "")
        label = INSTALLER_LABELS.get(os.path.splitext(name)[1].lower())
        parsed = urlparse(url)
        if not label or parsed.scheme != "https" or parsed.hostname not in RELEASE_HOSTS or not parsed.path.startswith(DOWNLOAD_PREFIX):
            continue
        size = asset.get("size")
        found.append(Download(name=name[:200], url=url, label=label, size=size if isinstance(size, int) and size > 0 else 0))
    return found[:6]


def fetch_latest(url: str = RELEASES_URL) -> tuple[UpdateState | None, str]:
    """(state, "") for the latest release, or (None, reason). Reads only the tag, the page link and the date."""
    reply = dicomweb_client.request(
        url, headers={"User-Agent": "Dicommunication", "Accept": "application/vnd.github+json"},
        timeout=TIMEOUT_SECONDS, verify_tls=True, cap=1024 * 1024,
    )
    if reply.error:
        if "not trusted" in reply.error:
            return None, (
                "This computer does not trust GitHub's certificate. A network proxy that inspects traffic needs its "
                f"authority installed on this computer. ({reply.error.split(';')[0]})"
            )
        return None, reply.error
    if reply.status == 404:
        return None, "GitHub has no release to compare with."
    if reply.status in (403, 429):
        return None, "GitHub is limiting requests from this address; it will try again later."
    if reply.status != 200 or reply.truncated:
        return None, f"GitHub answered {reply.status}."
    try:
        payload = reply.json()
        tag = str(payload["tag_name"])
    except (ValueError, KeyError, TypeError):
        return None, "GitHub's answer was not a release."
    if parse_version(tag) is None:
        return None, "The latest release has a tag this version of the app cannot read."
    return UpdateState(
        latest_version=tag.lstrip("v"), release_url=_release_url(payload.get("html_url")),
        published=str(payload.get("published_at") or "")[:10], downloads=_downloads(payload.get("assets")),
    ), ""


class UpdateFiles:
    def __init__(self, data_dir: Path | str) -> None:
        self.settings_path = Path(data_dir) / "update_settings.json"
        self.state_path = Path(data_dir) / "update_state.json"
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

    def load_settings(self) -> UpdateSettings:
        with self._lock:
            try:
                return UpdateSettings.model_validate(json.loads(self.settings_path.read_text(encoding="utf-8")))
            except (OSError, ValueError, ValidationError):
                return UpdateSettings()

    def save_settings(self, settings: UpdateSettings) -> None:
        with self._lock:
            self._write(self.settings_path, settings.model_dump())

    def load_state(self) -> UpdateState:
        with self._lock:
            try:
                return UpdateState.model_validate(json.loads(self.state_path.read_text(encoding="utf-8")))
            except (OSError, ValueError, ValidationError):
                return UpdateState()

    def save_state(self, state: UpdateState) -> None:
        with self._lock:
            self._write(self.state_path, state.model_dump(mode="json"))


class UpdateChecker:
    def __init__(self, data_dir: Path | str, current_version: str, url: str = RELEASES_URL) -> None:
        self.files = UpdateFiles(data_dir)
        self.current_version = current_version
        self.url = url
        self._state = self.files.load_state()
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    # -- the background loop -------------------------------------------------------------------------------------
    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name="update-check", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2)
            self._thread = None

    def _loop(self) -> None:
        while not self._stop.wait(TICK_SECONDS):
            try:
                self.tick()
            except Exception:  # noqa: BLE001
                log.exception("Update check failed unexpectedly")

    def due(self, now: datetime | None = None) -> bool:
        now = now or _now()
        with self._lock:
            state = self._state
        if state.last_checked is None:
            return True
        return now - state.last_checked >= (RETRY_AFTER_ERROR if state.error else CHECK_EVERY)

    def tick(self, now: datetime | None = None) -> bool:
        """Check when it is on and due. Returns whether a check ran."""
        if not self.files.load_settings().enabled or not self.due(now):
            return False
        self.check_now(now)
        return True

    # -- one check -----------------------------------------------------------------------------------------------
    def check_now(self, now: datetime | None = None) -> UpdateState:
        latest, reason = fetch_latest(self.url)
        now = now or _now()
        with self._lock:
            if latest is None:
                # Keep what an earlier check found; only the error and the time change.
                state = self._state.model_copy(update={"last_checked": now, "error": reason})
                log.warning("Update check: %s", reason)
            else:
                latest.last_checked = now
                state = latest
                log.info(
                    "Update check: latest release %s%s", latest.latest_version,
                    " (newer than this version)" if is_newer(latest.latest_version, self.current_version) else "",
                )
            self._state = state
        self.files.save_state(state)
        return state

    # -- what the pages show -------------------------------------------------------------------------------------
    @property
    def state(self) -> UpdateState:
        with self._lock:
            return self._state

    def available(self) -> UpdateState | None:
        """The newer release, when the check is on and found one; what the sidebar and About show."""
        state = self.state
        if self.files.load_settings().enabled and is_newer(state.latest_version, self.current_version):
            return state
        return None
