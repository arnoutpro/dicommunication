"""Query a node over QIDO-RS instead of C-FIND.

The tools build the same Study / Series / Image identifier they always did (``build_identifier``); here it is
turned into a QIDO-RS request and the DICOM JSON answer is turned back into datasets, so the code that reads
the rows does not change. Used for a node whose ``query_method`` is ``qido-rs`` (Configuration, Remote nodes).

Matching differs a little from C-FIND and is the server's own: wildcards (``*``, ``?``) and date ranges
(``20260101-20260131``) are passed through as written, and many servers ignore a key they do not support instead
of refusing the query.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

from pydicom.dataset import Dataset
from pydicom.multival import MultiValue
from pydicom.valuerep import PersonName

from app.dicomweb_client import DICOM_JSON, node_headers, request
from app.models import LocalAE, RemoteNode

QIDO = "qido-rs"
PAGE_LIMIT = 1000  # asked for per request; the caller's cap trims what is kept
_SKIP = {"QueryRetrieveLevel", "SpecificCharacterSet"}
_PATH_UIDS = ("StudyInstanceUID", "SeriesInstanceUID")


def use_qido(remote: RemoteNode) -> bool:
    return remote.query_method == QIDO and bool(remote.dicomweb_url)


def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, PersonName):
        return str(value).strip()
    if isinstance(value, (list, tuple, MultiValue)):
        return ",".join(_text(item) for item in value if _text(item))
    if isinstance(value, bytes):
        return value.decode("ascii", "replace")
    return str(value).strip()


def query_path(identifier: Dataset) -> tuple[str, dict[str, str]]:
    """The QIDO-RS resource for the identifier's level, and the UIDs that went into the path (they are not repeated
    as query parameters)."""
    level = str(identifier.get("QueryRetrieveLevel", "STUDY") or "STUDY").upper()
    study = _text(identifier.get("StudyInstanceUID"))
    series = _text(identifier.get("SeriesInstanceUID"))
    used: dict[str, str] = {}
    if level == "STUDY":
        return "/studies", used
    if level == "SERIES":
        if study:
            used["StudyInstanceUID"] = study
            return f"/studies/{quote(study, safe='')}/series", used
        return "/series", used
    # IMAGE
    if study and series:
        used["StudyInstanceUID"], used["SeriesInstanceUID"] = study, series
        return f"/studies/{quote(study, safe='')}/series/{quote(series, safe='')}/instances", used
    if study:
        used["StudyInstanceUID"] = study
        return f"/studies/{quote(study, safe='')}/instances", used
    return "/instances", used


def query_string(identifier: Dataset, used: dict[str, str], limit: int) -> str:
    """Filled keys become match parameters, empty keys become ``includefield`` (what the server should return)."""
    matches: list[str] = []
    include: list[str] = []
    for elem in identifier:
        keyword = elem.keyword or ""
        if keyword in _SKIP or keyword in used:
            continue
        tag = f"{elem.tag.group:04X}{elem.tag.element:04X}"
        if elem.VR == "SQ":
            include.append(tag)
            continue
        value = _text(elem.value)
        if value:
            matches.append(f"{tag}={quote(value, safe='*?-:')}")
        else:
            include.append(tag)
    parts = matches + [f"includefield={tag}" for tag in include] + [f"limit={limit}"]
    return "&".join(parts)


MAX_PAGES = 2000  # a guard against a server that never runs out of matches


def _page(local: LocalAE, remote: RemoteNode, path: str, query: str) -> tuple[list[Any], str | None]:
    """One QIDO-RS request: the list of DICOM JSON matches, and an error message or None."""
    reply = request(
        f"{remote.dicomweb_url}{path}?{query}",
        headers={**node_headers(remote), "Accept": DICOM_JSON},
        timeout=float(local.timeout_seconds or 30),
        verify_tls=remote.dicomweb_verify_tls,
        cap=64 * 1024 * 1024,
    )
    if reply.error:
        return [], f"QIDO-RS: {reply.error}"
    if reply.status == 204:
        return [], None
    if reply.status in (401, 403):
        return [], f"QIDO-RS: HTTP {reply.status}, the DICOMweb server wants authentication (set the Authorization on the node) or refuses it."
    if reply.status != 200:
        return [], f"QIDO-RS: HTTP {reply.status}"
    try:
        payload = reply.json()
    except Exception:  # noqa: BLE001
        return [], "QIDO-RS: the answer was not DICOM JSON."
    if not isinstance(payload, list):
        return [], "QIDO-RS: the answer was not a list of matches."
    return payload, None


def qido_datasets(
    local: LocalAE, remote: RemoteNode, identifier: Dataset, cap: int
) -> tuple[list[Dataset], str | None]:
    """The matches as datasets (at most ``cap``), and an error message or None. Nothing is raised.

    A server answers with at most its own page size, whatever ``limit`` says, so the query is repeated with
    ``offset`` until a page comes back empty (or ``cap`` is reached), instead of silently keeping only the first page.
    A page that repeats the previous one means the server ignores ``offset``; the matches found so far are kept."""
    path, used = query_path(identifier)
    datasets: list[Dataset] = []
    seen = 0  # matches received, including ones that could not be read
    previous: list[Any] | None = None
    for _ in range(MAX_PAGES):
        want = min(max(cap - len(datasets), 1), PAGE_LIMIT)
        query = query_string(identifier, used, want)
        if seen:
            query += f"&offset={seen}"
        page, error = _page(local, remote, path, query)
        if error:
            if datasets:
                return datasets, f"{error} (after {len(datasets)} matches, the list is incomplete)"
            return [], error
        if not page or (previous is not None and page == previous):
            break
        previous = page
        seen += len(page)
        for item in page:
            if len(datasets) >= cap:
                return datasets, None
            try:
                datasets.append(Dataset.from_json(item))
            except Exception:  # noqa: BLE001
                continue
        if len(datasets) >= cap:
            break
    return datasets, None
