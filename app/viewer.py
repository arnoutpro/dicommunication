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
from app.raw_inspect import SHOWABLE, payload_bytes, sniff
from app.waveform import render_waveform_png, waveform_items

MAX_VIEW_INSTANCES = 600
VIEW_TTL_SECONDS = 600
MAX_VIEWS = 4
MAX_CACHED_PNGS = 60
MAX_PDFS_SHOWN = 5
PDF_MIME = "application/pdf"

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
        # A page is one image, one frame of a multi-frame image, or one waveform item (an ECG's channel group).
        self.pages = [
            (index, frame)
            for index, ds in enumerate(self.datasets)
            for frame in range(frame_count(ds) if "PixelData" in ds else waveform_items(ds))
        ]

    def pdfs(self) -> list[int]:
        """Indexes of the datasets that hold a PDF (Encapsulated PDF Storage), the ones the viewer can show."""
        return [
            index
            for index, ds in enumerate(self.datasets)
            if "EncapsulatedDocument" in ds
            and (
                str(getattr(ds, "MIMETypeOfEncapsulatedDocument", "")).strip().lower() == PDF_MIME
                or sniff(bytes(ds.EncapsulatedDocument)[:32]) == "pdf"  # a PDF whose MIME type is missing or wrong
            )
        ][:MAX_PDFS_SHOWN]

    def pdf_bytes(self, number: int) -> bytes:
        """The PDF held by the ``number``-th PDF of this series, without the padding byte DICOM adds."""
        indexes = self.pdfs()
        if not 0 <= number < len(indexes):
            raise PreviewError("There is no such document in this series.")
        ds = self.datasets[indexes[number]]
        data = bytes(ds.EncapsulatedDocument)
        length = getattr(ds, "EncapsulatedDocumentLength", None)
        if length:
            data = data[: int(length)]
        elif data.endswith(b"\x00"):
            data = data[:-1]
        data = data.lstrip(b"\x00 \r\n\t")
        if not data.startswith(b"%PDF"):
            raise PreviewError("This document does not look like a PDF.")
        return data

    def is_waveform(self) -> bool:
        return bool(self.datasets) and "PixelData" not in self.datasets[0] and waveform_items(self.datasets[0]) > 0

    def raw_payload(self, number: int) -> tuple[bytes, str]:
        """A big value of the first object that the browser can show itself (PDF, PNG or JPEG), and its MIME type."""
        first = self.first_dataset()
        data = payload_bytes(first, number) if first is not None else None
        if data is None:
            raise PreviewError("There is no such value in this object.")
        kind = sniff(data)
        if kind not in SHOWABLE:
            raise PreviewError("The quick viewer can only show a PDF, PNG or JPEG from inside an object.")
        return data, SHOWABLE[kind]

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
            ds = self.datasets[index]
            png = render_preview_png(ds, frame, stretch)[0] if "PixelData" in ds else render_waveform_png(ds, frame)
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


MOVE_STATUS_HINTS = {
    "0xA701": "The PACS says it is out of resources for the number of matches.",
    "0xA702": "The PACS could not do its sub-operations: its C-STORE to this computer failed.",
    "0xA801": "The PACS does not know this AE Title as a C-MOVE destination.",
    "0xA900": "The PACS says the identifier does not match its data.",
    "0xB000": "The PACS finished with warnings (some sub-operations had a warning).",
    "0xC000": "The PACS could not process the request.",
    "0xC002": "The PACS could not process the C-MOVE identifier.",
    "0xC100": (
        "Unable to process (a vendor specific failure code). Some PACS give this for an object they cannot "
        "move, or one this computer refused to store. Check below whether the incoming association turned "
        "away a SOP Class."
    ),
}


def retrieve_details(
    *,
    local: object,
    remote: object,
    dest_ae: str,
    series_contexts: list[dict],
    move_contexts: list[dict],
    outcomes: list[dict],
    incoming: list[dict],
    datasets: list[Dataset],
) -> dict:
    """What the viewer shows under "Retrieve details": the associations, the C-GET or C-MOVE answer and what
    arrived. SOP Class and Transfer Syntax names and numbers only, nothing from the patient."""
    received: dict[tuple[str, str], int] = {}
    for ds in datasets:
        sop = str(getattr(ds, "SOPClassUID", "") or "")
        syntax = str(getattr(getattr(ds, "file_meta", None), "TransferSyntaxUID", "") or "")
        key = (_uid_name(sop), _uid_name(syntax))
        received[key] = received.get(key, 0) + 1
    moves = [{**move, "hint": MOVE_STATUS_HINTS.get(str(move.get("status") or ""), "")} for move in outcomes]
    refused = sorted({c["sop_class"] for entry in incoming for c in entry.get("rejected", [])})
    # How the images came (C-GET, C-MOVE): the panel is worded for that. With no method recorded (nothing was
    # attempted, or an older caller) it keeps the C-MOVE wording, the safe default for "nothing arrived".
    methods = list(dict.fromkeys(str(move["method"]) for move in moves if move.get("method")))
    via_move = not methods or "C-MOVE" in methods
    # A PACS proposes every SOP Class it can send in the association it makes back, so some are always
    # turned away. That only matters when what was asked for did not arrive in full.
    clean = bool(datasets) and bool(moves) and all(
        not move.get("error") and move.get("status") == "0x0000" and not move.get("failed") and not move.get("warning")
        for move in moves
    )
    return {
        "clean": clean,
        "calling_ae": getattr(local, "ae_title", ""),
        "remote": f"{getattr(remote, 'name', '')} ({getattr(remote, 'ae_title', '')} at "
        f"{getattr(remote, 'connect_host', '')}:{getattr(remote, 'port', '')})",
        "dest_ae": dest_ae,
        "listener": f"{getattr(local, 'host', '')}:{getattr(local, 'port', '')}",
        "series_contexts": series_contexts,
        "move_contexts": move_contexts,
        "moves": moves,
        "methods": methods,
        "via_move": via_move,
        "answer_title": f"{' and '.join(methods) if methods else 'C-MOVE'} answer",
        "incoming": incoming,
        "refused": refused,
        "received": [
            {"sop_class": sop, "transfer_syntax": syntax, "count": count} for (sop, syntax), count in sorted(received.items())
        ],
    }


def _uid_name(uid: str) -> str:
    if not uid:
        return "—"
    from pydicom.uid import UID

    from app.storage_sop_classes import sop_class_label

    return sop_class_label(uid, UID(uid).name)
