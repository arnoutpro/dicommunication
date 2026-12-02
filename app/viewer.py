"""Quick look at a study or a series from Dicomtag Analytics.

A deliberately small viewer: the images of one series are fetched with C-MOVE
and held **in memory only** for a few minutes, so someone can scroll through
them to check what a study holds. No measurements, annotations or zoom, and the
images are scaled down to at most 768 px, so it is not for diagnosis.

Nothing is written to disk and nothing from the images is logged. A viewed
series is dropped when the viewer closes, after ``VIEW_TTL_SECONDS``, or when
newer ones push it out (``MAX_VIEWS``).
"""

from __future__ import annotations

import secrets
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass, field

from pydicom.dataset import Dataset

from app.tools.dicom_preview import PreviewError, frame_count, render_preview_png

MAX_VIEW_INSTANCES = 600
VIEW_TTL_SECONDS = 600
MAX_VIEWS = 4
MAX_CACHED_PNGS = 60

# Series that hold documents, annotations or measurements rather than pictures.
NON_IMAGE_MODALITIES = frozenset(
    {"SR", "PR", "KO", "DOC", "SEG", "REG", "RWV", "PLAN", "RTSTRUCT", "RTPLAN", "RTDOSE", "RTRECORD", "FID", "EEG", "ECG"}
)


def _int(value: object, default: int = 0) -> int:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def sort_instances(datasets: list[Dataset]) -> list[Dataset]:
    return sorted(datasets, key=lambda ds: (_int(getattr(ds, "InstanceNumber", 0)), str(getattr(ds, "SOPInstanceUID", ""))))


@dataclass
class ViewedSeries:
    datasets: list[Dataset]
    truncated: bool = False
    created: float = field(default_factory=time.monotonic)
    pages: list[tuple[int, int]] = field(default_factory=list)  # (dataset index, frame index)
    png_cache: "OrderedDict[tuple[int, bool], bytes]" = field(default_factory=OrderedDict)
    lock: threading.Lock = field(default_factory=threading.Lock)

    def __post_init__(self) -> None:
        self.pages = [
            (index, frame)
            for index, ds in enumerate(self.datasets)
            if "PixelData" in ds
            for frame in range(frame_count(ds))
        ]

    def first_dataset(self) -> Dataset | None:
        return self.datasets[0] if self.datasets else None

    def render(self, page: int, stretch: bool = False) -> bytes:
        """PNG for one page (an image, or one frame of a multi-frame image)."""
        if not 0 <= page < len(self.pages):
            raise PreviewError("There is no such image in this series.")
        key = (page, stretch)
        with self.lock:
            cached = self.png_cache.get(key)
            if cached is not None:
                self.png_cache.move_to_end(key)
                return cached
            index, frame = self.pages[page]
            png = render_preview_png(self.datasets[index], frame, stretch)[0]
            self.png_cache[key] = png
            while len(self.png_cache) > MAX_CACHED_PNGS:
                self.png_cache.popitem(last=False)
            return png


class ViewStore:
    """The few series being looked at right now, in memory, each under a random token."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._views: "OrderedDict[str, ViewedSeries]" = OrderedDict()

    def _purge(self) -> None:
        limit = time.monotonic() - VIEW_TTL_SECONDS
        for token in [t for t, v in self._views.items() if v.created < limit]:
            del self._views[token]

    def put(self, datasets: list[Dataset]) -> tuple[str, ViewedSeries]:
        ordered = sort_instances(datasets)
        truncated = len(ordered) > MAX_VIEW_INSTANCES
        view = ViewedSeries(ordered[:MAX_VIEW_INSTANCES], truncated=truncated)
        token = secrets.token_urlsafe(16)
        with self._lock:
            self._purge()
            self._views[token] = view
            while len(self._views) > MAX_VIEWS:
                self._views.popitem(last=False)
        return token, view

    def get(self, token: str) -> ViewedSeries | None:
        with self._lock:
            self._purge()
            view = self._views.get(token)
            if view is not None:
                view.created = time.monotonic()  # still in use: keep it a little longer
            return view

    def release(self, tokens: list[str]) -> None:
        with self._lock:
            for token in tokens:
                self._views.pop(token, None)

    def clear(self) -> None:
        with self._lock:
            self._views.clear()


VIEWS = ViewStore()
RETRIEVE_LOCK = threading.Lock()  # one retrieve at a time: the local C-STORE inbox is shared


def first_image_series(series: list[dict[str, str]]) -> dict[str, str] | None:
    for row in series:
        if (row.get("Modality") or "").upper() not in NON_IMAGE_MODALITIES:
            return row
    return series[0] if series else None
