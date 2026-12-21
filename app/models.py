"""Configuration and result models for the PACS admin toolkit."""

from __future__ import annotations

import re
import uuid
from urllib.parse import urlsplit
from datetime import datetime, timezone
from typing import Any, Iterable, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

AE_TITLE_MAX = 16
AE_TITLE_PATTERN = re.compile(r"^[\x20-\x7e]+$")


def new_record_id() -> str:
    """Identifier for a stored record. Server-assigned, never taken from a request."""
    return uuid.uuid4().hex[:12]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


TYPED_AE_PREFIX = "ae:"  # "Present as" can be a saved virtual AE's id, or "ae:" and an AE Title typed on the page


def normalize_ae_title(value: str) -> str:
    """Normalize a DICOM Application Entity Title (16-char printable ASCII)."""
    value = value.strip()
    if not value:
        raise ValueError("AE Title is required")
    if len(value) > AE_TITLE_MAX:
        raise ValueError(f"AE Title must be {AE_TITLE_MAX} characters or fewer")
    if "\\" in value:
        raise ValueError("AE Title cannot contain a backslash")
    if not AE_TITLE_PATTERN.fullmatch(value):
        raise ValueError("AE Title must be printable ASCII")
    return value


class LocalAE(BaseModel):
    """Identity of this workstation when it talks to other DICOM nodes."""

    ae_title: str = "DICOMM"
    host: str = "0.0.0.0"
    hostname: str = ""
    port: int = Field(default=11112, ge=1, le=65535)
    timeout_seconds: float = Field(default=10.0, gt=0, le=120)
    max_pdu: int = Field(default=16382, ge=4096, le=131072)
    implementation_version: str = "DICOMM_1"
    station_ae_title: str = ""
    mwl_scp_enabled: bool = False
    storage_scp_enabled: bool = False
    # Prefer HTJ2K lossless (High-Throughput JPEG 2000) when images come here: offered first by the Storage SCP and
    # for C-GET, and asked for first over WADO-RS. Uncompressed stays possible for a PACS that cannot send it.
    htj2k: bool = False
    # Set by the Stop listening / Start listening button: the SCP is switched on above but not running, so the
    # port is free for another program (such as a viewer) until it is started again. Not part of exported settings.
    listener_paused: bool = False
    # DICOM TLS for the listener (MWL and C-STORE share one port, so it is all or nothing), optional and off by default.
    # Without a certificate file the app's own self-signed certificate (the one the web pages use) is served. The
    # files are paths on this computer; they are not exported with the settings. See app/dicom_tls.py.
    tls: bool = False
    tls_cert_file: str = ""
    tls_key_file: str = ""  # empty when the key is in the certificate file
    tls_ca_file: str = ""  # authorities whose client certificates are accepted
    tls_require_client_cert: bool = False  # mutual TLS: refuse a peer that shows no certificate from that authority

    @field_validator("tls_cert_file", "tls_key_file", "tls_ca_file")
    @classmethod
    def _tls_file(cls, value: str) -> str:
        value = (value or "").strip()
        if "\n" in value or "\r" in value or "\x00" in value:
            raise ValueError("A file path must be one line")
        return value

    @model_validator(mode="after")
    def _tls_complete(self) -> LocalAE:
        if self.tls_key_file and not self.tls_cert_file:
            raise ValueError("A TLS key needs the certificate file too")
        if self.tls_require_client_cert and not self.tls_ca_file:
            raise ValueError("To require a client certificate, set the CA certificate file that signs them")
        return self

    @field_validator("ae_title")
    @classmethod
    def _ae_title(cls, value: str) -> str:
        return normalize_ae_title(value)

    @field_validator("host")
    @classmethod
    def _host(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Host is required")
        return value

    @field_validator("hostname")
    @classmethod
    def _hostname(cls, value: str) -> str:
        return (value or "").strip()

    @field_validator("implementation_version")
    @classmethod
    def _implementation_version(cls, value: str) -> str:
        value = (value or "").strip() or "DICOMM_1"
        if len(value) > 16:
            raise ValueError("Implementation version must be 16 characters or fewer")
        return value

    @field_validator("station_ae_title")
    @classmethod
    def _station_ae_title(cls, value: str) -> str:
        value = (value or "").strip()
        if not value:
            return ""
        return normalize_ae_title(value)


class VirtualAE(BaseModel):
    """A saved calling-AE identity for impersonating a modality without extra listen ports."""

    id: str = Field(default_factory=new_record_id)
    name: str
    ae_title: str
    station_ae_title: str = ""
    modality: str = ""
    notes: str = ""

    @field_validator("name")
    @classmethod
    def _required_name(cls, value: str) -> str:
        value = (value or "").strip()
        if not value:
            raise ValueError("This field is required")
        return value

    @field_validator("ae_title")
    @classmethod
    def _ae_title(cls, value: str) -> str:
        return normalize_ae_title(value)

    @field_validator("station_ae_title")
    @classmethod
    def _station_ae_title(cls, value: str) -> str:
        value = (value or "").strip()
        if not value:
            return ""
        return normalize_ae_title(value)

    @field_validator("modality", "notes")
    @classmethod
    def _optional_text(cls, value: str) -> str:
        return (value or "").strip()

    @property
    def scheduled_station_ae_title(self) -> str:
        return self.station_ae_title or self.ae_title


class RemoteNode(BaseModel):
    """A peer DICOM Application Entity (PACS, modality, VNA, test SCP)."""

    id: str = Field(default_factory=new_record_id)
    name: str
    ae_title: str = ""  # required, except for an HL7 interface, which has none
    host: str = ""
    hostname: str = ""
    port: int = Field(default=11112, ge=1, le=65535)
    notes: str = ""
    kind: Literal["pacs", "mwl", "modality", "vna", "hl7", "other"] = "other"
    provides_mwl: bool = False
    # How images are fetched from this node: "auto" tries C-GET and falls back to C-MOVE; see app/retrieve.py.
    retrieve_method: Literal["auto", "c-get", "c-move", "wado-rs"] = "auto"
    # DICOMweb, optional. With a URL the node can also be queried with QIDO-RS, retrieved from with WADO-RS and stored to
    # with STOW-RS; each is a choice per node and DIMSE stays the default. See app/dicomweb_client.py.
    dicomweb_url: str = ""
    dicomweb_authorization: str = ""  # the whole Authorization header value; kept in the data folder, never exported or shown
    dicomweb_verify_tls: bool = True
    query_method: Literal["c-find", "qido-rs"] = "c-find"
    store_method: Literal["c-store", "stow-rs"] = "c-store"
    health_check: bool = True  # included in the scheduled health checks (Node health), when those are on
    # DICOM TLS (the DICOM connection itself, not DICOMweb), optional and off by default. The files are paths on this
    # computer; they are not exported with the settings. See app/dicom_tls.py.
    tls: bool = False
    tls_verify: bool = True  # check the node's certificate; off only for a lab node with a self-signed one
    tls_check_hostname: bool = True  # also check that the certificate is for the address used
    tls_ca_file: str = ""  # PEM file with the certificate (authority) to trust; empty uses this computer's trusted authorities
    tls_client_cert: str = ""  # PEM file, for a node that wants this side to identify itself (mutual TLS)
    tls_client_key: str = ""  # PEM file with its private key; empty when the key is in the certificate file
    created_at: datetime = Field(default_factory=utc_now)

    @field_validator("dicomweb_url")
    @classmethod
    def _dicomweb_url(cls, value: str) -> str:
        value = (value or "").strip().rstrip("/")
        if not value:
            return ""
        parts = urlsplit(value)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            raise ValueError("DICOMweb URL must start with http:// or https://")
        if parts.username or parts.password:
            raise ValueError("Do not put a user name or password in the DICOMweb URL; use the Authorization field")
        if parts.query or parts.fragment:
            raise ValueError("DICOMweb URL has no query string (for example https://pacs.example.org/dicom-web)")
        return value

    @field_validator("tls_ca_file", "tls_client_cert", "tls_client_key")
    @classmethod
    def _tls_file(cls, value: str) -> str:
        value = (value or "").strip()
        if "\n" in value or "\r" in value or "\x00" in value:
            raise ValueError("A file path must be one line")
        return value

    @field_validator("dicomweb_authorization")
    @classmethod
    def _dicomweb_authorization(cls, value: str) -> str:
        value = (value or "").strip()
        if "\n" in value or "\r" in value:
            raise ValueError("The Authorization value must be one line")
        return value

    @field_validator("name")
    @classmethod
    def _required_name(cls, value: str) -> str:
        value = (value or "").strip()
        if not value:
            raise ValueError("This field is required")
        return value

    @field_validator("host", "hostname", "notes")
    @classmethod
    def _optional_text(cls, value: str) -> str:
        return (value or "").strip()

    @field_validator("ae_title")
    @classmethod
    def _ae_title(cls, value: str) -> str:
        # An empty value is checked with the node type, since an HL7 interface has no AE title.
        return normalize_ae_title(value) if (value or "").strip() else ""

    @model_validator(mode="after")
    def _normalize_connection_and_kind(self) -> RemoteNode:
        if self.kind != "hl7" and not self.ae_title:
            raise ValueError("AE Title is required (only a node of type HL7 interface can leave it empty)")
        if self.kind == "hl7":
            # Not a DICOM node: no C-ECHO health check, and the DICOM tools do not list it.
            self.health_check = False
            self.provides_mwl = False
        if not self.host and not self.hostname:
            raise ValueError("IP address or hostname is required")
        if not self.host:
            self.host = self.hostname
        # No host or IP starts with "-". ping would read one as an option
        # (Network PING passes the host straight into its argv).
        for value in (self.host, self.hostname):
            if value.startswith("-"):
                raise ValueError("Host cannot start with '-'")
        if self.tls_client_key and not self.tls_client_cert:
            raise ValueError("A TLS client key needs the client certificate too")
        if self.kind == "mwl":
            self.provides_mwl = True
        wants_web = [
            label for label, on in (
                ("retrieve with WADO-RS", self.retrieve_method == "wado-rs"),
                ("query with QIDO-RS", self.query_method == "qido-rs"),
                ("store with STOW-RS", self.store_method == "stow-rs"),
            ) if on
        ]
        if wants_web and not self.dicomweb_url:
            raise ValueError(f"Fill in the DICOMweb URL to {wants_web[0]}")
        return self

    @property
    def connect_host(self) -> str:
        return self.host or self.hostname

    @property
    def endpoint(self) -> str:
        return f"{self.connect_host}:{self.port}"

    @property
    def kind_label(self) -> str:
        labels = {
            "pacs": "PACS",
            "mwl": "DMWL",
            "modality": "Modality",
            "vna": "VNA",
            "hl7": "HL7 interface",
            "other": "Other",
        }
        return labels.get(self.kind, self.kind)


HHMM_PATTERN = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
MAX_SEEN_STUDY_UIDS = 5000
WATCH_KINDS = ("pdf_folder", "dicom_folder")  # rule kinds that watch a folder
MAX_PDF_SENT_KEYS = 5000
ROUTE_RUN_MAX_MATCHES = 500


class RouteRule(BaseModel):
    """A scheduled C-FIND against a PACS, with optional retrieve/forward.

    Runs the C-FIND and records new matches (``seen_study_uids`` tracks what
    has already been fully handled so a rule doesn't redo it on every tick —
    see RouterScheduler for how that also makes a paused/stopped run resume
    without repeating work). ``destination_remote_ids``, when set, additionally
    retrieves and forwards each new match.

    ``status`` is the rule's own start/pause/stop state, independent of its
    schedule: "active" is eligible to fire on schedule; "paused" and
    "stopped" are both skipped by the scheduler and can both still be run
    manually (Run now). Starting either one always computes a fresh
    next_run_at from that moment (RouterScheduler.start_rule) — they differ
    only in ``next_run_at`` while inactive: Stop clears it (nothing
    scheduled), Pause leaves the old value in place purely as a "would have
    run at" record.
    """

    id: str = Field(default_factory=new_record_id)
    name: str
    status: Literal["active", "paused", "stopped"] = "active"

    # "query" is the rule described above. "pdf_folder" watches a folder: each run sends the PDFs
    # in it to a PACS as Encapsulated PDF Storage (the PDF to DICOM tool's engine) and moves the
    # sent ones into a "Sent" subfolder. It uses the schedule below and none of the query fields.
    # "dicom_folder" does the same for DICOM files (loose files, study folders, .zip and .7z): it shares the
    # pdf_folder, pdf_destination_id, pdf_identity_id and pdf_sent_keys fields below, and uses none of the PDF-only ones.
    kind: Literal["query", "pdf_folder", "dicom_folder"] = "query"

    source_remote_id: str = ""
    level: Literal["STUDY", "SERIES"] = "STUDY"
    modality: str = ""
    date_scope: Literal["today", "yesterday", "last_n_days", "all"] = "today"
    date_last_n_days: int = Field(default=1, ge=1, le=365)
    station_ae_title: str = ""
    extra_query: dict[str, str] = Field(default_factory=dict)

    schedule_mode: Literal["interval", "daily"] = "interval"
    interval_minutes: int = Field(default=15, ge=1, le=10080)
    daily_times: list[str] = Field(default_factory=list)
    days_of_week: list[int] = Field(default_factory=list)

    destination_remote_ids: list[str] = Field(default_factory=list)

    # Quick-and-dirty data export, independent of destination_remote_ids:
    # when set, each run appends that run's matches (non-identifying fields
    # only — no PatientName/PatientID) to a dated JSON file in this folder,
    # for an external reporting/graphing tool to read. See RouterScheduler.
    export_dir: str = ""
    # "daily": one <rule>-YYYY-MM-DD.json per day. "single": one <rule>.json
    # that keeps every study the rule has matched (deduplicated).
    export_mode: Literal["daily", "single"] = "daily"

    # Status check: a find key (e.g. "TamarStudyStatus") to ask the PACS for and
    # count per value. With export_dir set, every run (even an empty or failed
    # one) rewrites <rule>.status.json there — counts only, no patient data —
    # for the Dicommunication Lite dashboard to read.
    status_key: str = ""
    # Stuck-exam alert (needs status_key): when an exam has had this status for alert_after_minutes, a message goes to
    # the webhook set under Configuration > Node health (see app/rule_alerts.py).
    alert_status: str = ""
    alert_after_minutes: int = Field(default=60, ge=1, le=10080)

    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    last_run_at: datetime | None = None
    next_run_at: datetime | None = None
    last_run_ok: bool | None = None
    last_error: str = ""
    seen_study_uids: list[str] = Field(default_factory=list)

    # --- kind == "pdf_folder" -----------------------------------------------------------------
    pdf_folder: str = ""
    pdf_destination_id: str = ""
    pdf_identity_id: str = ""  # "Present as"; empty is this workstation's AE
    pdf_modality: str = "DOC"
    # How each PDF gets its patient: "per_file" (named after its file, one patient per PDF),
    # "typed" (pdf_patient_name / pdf_patient_id on every PDF) or "generated" (one made-up patient).
    pdf_patient_mode: Literal["per_file", "typed", "generated"] = "per_file"
    pdf_patient_name: str = ""
    pdf_patient_id: str = ""
    pdf_accession_number: str = ""
    pdf_generate_accession: bool = False
    pdf_study_description: str = ""
    pdf_generate_study_description: bool = False
    pdf_document_title: str = ""
    pdf_generate_document_title: bool = True
    pdf_name_pattern: str = ""
    # What a finished run remembers so a file whose move into "Sent" failed is not sent twice:
    # a short hash of name, size and modification time per sent file (never the name itself).
    pdf_sent_keys: list[str] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def _required_name(cls, value: str) -> str:
        value = (value or "").strip()
        if not value:
            raise ValueError("This field is required")
        return value

    @field_validator("source_remote_id")
    @classmethod
    def _strip_source(cls, value: str) -> str:
        return (value or "").strip()

    @field_validator("station_ae_title")
    @classmethod
    def _optional_station(cls, value: str) -> str:
        value = (value or "").strip()
        if not value:
            return ""
        return normalize_ae_title(value)

    @field_validator("export_dir")
    @classmethod
    def _optional_export_dir(cls, value: str) -> str:
        return (value or "").strip()

    @field_validator("status_key")
    @classmethod
    def _optional_status_key(cls, value: str) -> str:
        return (value or "").strip()

    @field_validator("alert_status")
    @classmethod
    def _optional_alert_status(cls, value: str) -> str:
        return (value or "").strip()

    @field_validator("modality")
    @classmethod
    def _modality(cls, value: str) -> str:
        parts = [part.strip().upper() for part in (value or "").split(",") if part.strip()]
        return ",".join(parts)

    @field_validator("daily_times")
    @classmethod
    def _daily_times(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for item in value:
            text = (item or "").strip()
            if not text:
                continue
            if not HHMM_PATTERN.fullmatch(text):
                raise ValueError(f"Invalid time {text!r}, expected HH:MM (24h)")
            if text not in cleaned:
                cleaned.append(text)
        return sorted(cleaned)

    @field_validator("days_of_week")
    @classmethod
    def _days_of_week(cls, value: list[int]) -> list[int]:
        for day in value:
            if not 0 <= day <= 6:
                raise ValueError("Days of week must be 0 (Monday) through 6 (Sunday)")
        return sorted(set(value))

    @field_validator("destination_remote_ids")
    @classmethod
    def _dedupe_destinations(cls, value: list[str]) -> list[str]:
        seen: list[str] = []
        for item in value:
            item = (item or "").strip()
            if item and item not in seen:
                seen.append(item)
        return seen

    @field_validator(
        "pdf_folder", "pdf_destination_id", "pdf_identity_id", "pdf_patient_name", "pdf_patient_id",
        "pdf_accession_number", "pdf_study_description", "pdf_document_title", "pdf_name_pattern",
    )
    @classmethod
    def _strip_pdf_text(cls, value: str) -> str:
        return (value or "").strip()

    @field_validator("pdf_modality")
    @classmethod
    def _pdf_modality(cls, value: str) -> str:
        text = (value or "").strip().upper() or "DOC"
        if not re.fullmatch(r"[A-Z0-9_ ]{1,16}", text):
            raise ValueError("Stored as (Modality) takes up to 16 capital letters, digits, spaces or underscores")
        return text

    @model_validator(mode="after")
    def _require_daily_times(self) -> RouteRule:
        if self.schedule_mode == "daily" and not self.daily_times:
            raise ValueError("Add at least one time of day for a daily schedule")
        if self.kind == "query":
            if not self.source_remote_id:
                raise ValueError("Source PACS is required")
        else:
            if not self.pdf_folder:
                raise ValueError("Watch folder is required")
            if not self.pdf_destination_id:
                raise ValueError("Send to is required")
            if self.kind == "pdf_folder":
                if self.pdf_name_pattern:
                    from app.pdf_names import compile_pattern

                    compile_pattern(self.pdf_name_pattern)
                if self.pdf_patient_mode == "typed":
                    if not self.pdf_patient_name:
                        raise ValueError("Patient Name is required, or choose another way to name the patient")
                    if not self.pdf_patient_id:
                        raise ValueError("Patient ID is required, or choose another way to name the patient")
        return self

    @property
    def is_folder_watch(self) -> bool:
        return self.kind in WATCH_KINDS

    @property
    def watch_unit(self) -> str:
        """What a folder-watch rule counts: PDFs, or items (a file, a study folder or an archive)."""
        return "PDFs" if self.kind == "pdf_folder" else "items"

    def mark_pdf_sent(self, keys: Iterable[str]) -> None:
        """Remember sent files (most recent first, bounded like seen_study_uids)."""
        merged = list(self.pdf_sent_keys)
        for key in keys:
            key = (key or "").strip()
            if key and key not in merged:
                merged.insert(0, key)
        self.pdf_sent_keys = merged[:MAX_PDF_SENT_KEYS]

    def has_seen(self, study_instance_uid: str) -> bool:
        return study_instance_uid in self.seen_study_uids

    def mark_seen(self, study_instance_uids: Iterable[str]) -> None:
        """Remember matched studies so re-runs only report new ones.

        Kept as a bounded, most-recent-first list rather than growing forever —
        a rule that runs every few minutes for years must not turn its own
        dedupe memory into the thing that makes it slow to load.
        """
        merged = list(self.seen_study_uids)
        for uid in study_instance_uids:
            uid = (uid or "").strip()
            if uid and uid not in merged:
                merged.insert(0, uid)
        self.seen_study_uids = merged[:MAX_SEEN_STUDY_UIDS]

    @property
    def schedule_label(self) -> str:
        if self.schedule_mode == "daily":
            days = self.days_of_week
            day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
            day_text = "every day" if not days else ", ".join(day_names[d] for d in days)
            return f"{', '.join(self.daily_times)} ({day_text})"
        if self.interval_minutes % 60 == 0:
            hours = self.interval_minutes // 60
            return f"every {hours} hour{'s' if hours != 1 else ''}"
        return f"every {self.interval_minutes} min"


class RouteMatch(BaseModel):
    """One study a route run found (and, in a later phase, retrieved/forwarded)."""

    study_instance_uid: str
    series_instance_uid: str = ""
    patient_name: str = ""
    patient_id: str = ""
    study_date: str = ""
    accession_number: str = ""
    modality: str = ""
    study_description: str = ""
    status: Literal["found", "retrieved", "forwarded", "failed"] = "found"
    error: str = ""


class RouteRun(BaseModel):
    """History entry for one execution of a RouteRule.

    ``status`` is "completed" unless a Pause or Stop request interrupted the
    run partway through — see RouterScheduler. An interrupted run's
    completed matches are still fully handled (marked seen); the studies it
    didn't get to just show up as new again on the next run.
    """

    id: str = Field(default_factory=new_record_id)
    rule_id: str
    rule_name: str = ""
    started_at: datetime = Field(default_factory=utc_now)
    duration_ms: float = 0
    ok: bool = True
    error: str = ""
    status: Literal["completed", "interrupted"] = "completed"
    matched_count: int = 0
    new_count: int = 0
    # How many of the matched studies were already in the results of an earlier check (None: not recorded, as in an older
    # history entry), and, for a rule with a status key, how many of the new ones had each status value. Counts only.
    seen_count: int | None = None
    new_status_counts: dict[str, int] = Field(default_factory=dict)
    # The studies found, with patient details. Used while the run is in memory (the
    # export file, forwarding) and never written to the history: exclude=True keeps
    # it out of every dump, so only the counts below are stored.
    matches: list[RouteMatch] = Field(default_factory=list, exclude=True)
    # Counts of what happened to the studies (found / retrieved / forwarded / failed),
    # and how often each failure message occurred. No patient data.
    outcome_counts: dict[str, int] = Field(default_factory=dict)
    error_counts: dict[str, int] = Field(default_factory=dict)
    # Proof of what this run asked and got, without patient data: the keys
    # sent to the PACS, rule keys the app could not apply, and a count per
    # value of the rule's status key (when it has one).
    query_sent: dict[str, str] = Field(default_factory=dict)
    skipped_keys: list[str] = Field(default_factory=list)
    status_counts: dict[str, int] = Field(default_factory=dict)
    # Studies per status (key "" when the rule has no status key), then per
    # modality combination in the study ("CT", "DX+SR"). Counts only.
    modality_counts: dict[str, dict[str, int]] = Field(default_factory=dict)
    # Studies per study date (YYYY-MM-DD), then per status (key "" when the rule has no
    # status key). Counts only: it feeds the history charts on the status dashboard.
    day_counts: dict[str, dict[str, int]] = Field(default_factory=dict)
    # "latest": a later run's count for a day replaces the earlier one (a query sees the same day
    # again). "add": the counts are added (a folder watch sends different files each time).
    day_counts_mode: Literal["latest", "add"] = "latest"


class LoggingSettings(BaseModel):
    """Rotating application log written next to config.json."""

    level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    max_bytes: int = Field(default=2 * 1024 * 1024, ge=256 * 1024, le=50 * 1024 * 1024)
    backup_count: int = Field(default=3, ge=1, le=20)

    @property
    def max_megabytes(self) -> int:
        return max(1, round(self.max_bytes / (1024 * 1024)))


class AppConfig(BaseModel):
    local: LocalAE = Field(default_factory=LocalAE)
    identities: list[VirtualAE] = Field(default_factory=list)
    remotes: list[RemoteNode] = Field(default_factory=list)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)

    def get_remote(self, remote_id: str) -> RemoteNode | None:
        for remote in self.remotes:
            if remote.id == remote_id:
                return remote
        return None

    def get_identity(self, identity_id: str | None) -> VirtualAE | None:
        if not identity_id or identity_id.startswith(TYPED_AE_PREFIX):
            return None
        for identity in self.identities:
            if identity.id == identity_id:
                return identity
        return None

    def calling_ae(self, identity_id: str | None = None) -> LocalAE:
        """Workstation listen settings with an optional virtual calling AE Title."""
        if not identity_id:
            return self.local
        if identity_id.startswith(TYPED_AE_PREFIX):
            try:
                title = normalize_ae_title(identity_id[len(TYPED_AE_PREFIX):])
            except ValueError as exc:
                raise KeyError(str(exc)) from None
            return self.local.model_copy(update={"ae_title": title})
        identity = self.get_identity(identity_id)
        if identity is None:
            raise KeyError(identity_id)
        return self.local.model_copy(
            update={
                "ae_title": identity.ae_title,
                "station_ae_title": identity.scheduled_station_ae_title,
            }
        )

    @property
    def dicom_remotes(self) -> list[RemoteNode]:
        """The remote nodes the DICOM tools can use: everything except an HL7 interface."""
        return [remote for remote in self.remotes if remote.kind != "hl7"]

    @property
    def hl7_remotes(self) -> list[RemoteNode]:
        return [remote for remote in self.remotes if remote.kind == "hl7"]

    def mwl_remotes(self) -> list[RemoteNode]:
        return [remote for remote in self.remotes if remote.provides_mwl]


class ToolStep(BaseModel):
    name: str
    ok: bool
    message: str
    duration_ms: float | None = None
    details: dict[str, Any] = Field(default_factory=dict)


class ToolResult(BaseModel):
    id: str = Field(default_factory=new_record_id)
    tool_id: str
    tool_name: str
    ok: bool
    summary: str
    remote_id: str | None = None
    remote_name: str | None = None
    started_at: datetime = Field(default_factory=utc_now)
    duration_ms: float = 0
    steps: list[ToolStep] = Field(default_factory=list)
    log: str = ""
    contexts: list[dict[str, Any]] = Field(default_factory=list)
    records: list[dict[str, Any]] = Field(default_factory=list)
    calling_ae: str | None = None


class EchoBoardRow(BaseModel):
    remote: RemoteNode
    result: ToolResult | None = None
    status: str = "unknown"


class EchoBoard(BaseModel):
    rows: list[EchoBoardRow] = Field(default_factory=list)
    total: int = 0
    passed: int = 0
    failed: int = 0
    unknown: int = 0
    duration_ms: float | None = None
    ran_at: datetime | None = None


class WorklistQuery(BaseModel):
    patient_name: str = ""
    patient_id: str = ""
    accession_number: str = ""
    modality: str = ""
    station_ae_title: str = ""
    scheduled_date: str = ""

    @field_validator(
        "patient_name",
        "patient_id",
        "accession_number",
        "modality",
        "station_ae_title",
        "scheduled_date",
    )
    @classmethod
    def _strip(cls, value: str) -> str:
        return (value or "").strip()


class WorklistEntry(BaseModel):
    id: str = Field(default_factory=new_record_id)
    patient_name: str
    patient_id: str
    patient_birth_date: str = ""
    patient_sex: str = ""
    accession_number: str = ""
    requested_procedure_id: str = ""
    requested_procedure_description: str = ""
    modality: str = "CT"
    station_ae_title: str = ""
    station_name: str = ""
    scheduled_date: str = ""
    scheduled_time: str = ""
    scheduled_physician: str = ""
    study_instance_uid: str = ""
    scheduled_procedure_step_id: str = ""

    @field_validator(
        "patient_name",
        "patient_id",
        "patient_birth_date",
        "patient_sex",
        "accession_number",
        "requested_procedure_id",
        "requested_procedure_description",
        "modality",
        "station_ae_title",
        "station_name",
        "scheduled_date",
        "scheduled_time",
        "scheduled_physician",
        "study_instance_uid",
        "scheduled_procedure_step_id",
    )
    @classmethod
    def _strip(cls, value: str) -> str:
        return (value or "").strip()

    @field_validator("station_ae_title")
    @classmethod
    def _station(cls, value: str) -> str:
        if not value:
            return ""
        return normalize_ae_title(value)


class WorklistQueryResult(BaseModel):
    ok: bool
    summary: str
    source: str = ""
    duration_ms: float = 0
    entries: list[WorklistEntry] = Field(default_factory=list)
    log: str = ""
    contexts: list[dict[str, Any]] = Field(default_factory=list)
    calling_ae: str = ""


DATE_PRESETS = ("today", "yesterday", "7", "30", "month")


class SavedQuery(BaseModel):
    """A Dicomtag Analytics query saved after it ran, to fill the form again.

    Holds the form as it was submitted: node, identity, level, the checked
    return keys and the typed match values. ``date_preset`` names the Study
    Date preset that produced ``values["StudyDate"]`` ("today", "7"...), so
    opening the query recomputes the range instead of reusing stale dates.
    """

    id: str = Field(default_factory=new_record_id)
    name: str
    remote_id: str = ""
    identity_id: str = ""
    level: Literal["STUDY", "SERIES", "IMAGE"] = "STUDY"
    include: list[str] = Field(default_factory=list)
    values: dict[str, str] = Field(default_factory=dict)
    date_preset: str = ""
    sr_include_findings: bool = True
    sr_include_impression: bool = True
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    @field_validator("name")
    @classmethod
    def _required_name(cls, value: str) -> str:
        value = " ".join((value or "").split())
        if not value:
            raise ValueError("Give the query a name")
        if len(value) > 80:
            raise ValueError("Keep the name under 80 characters")
        return value

    @field_validator("date_preset")
    @classmethod
    def _known_preset(cls, value: str) -> str:
        return value if value in DATE_PRESETS else ""


class Hl7Destination(BaseModel):
    """A saved place to send HL7 to: host, port, framing and the MSH-3 to MSH-6 names it expects."""

    id: str = Field(default_factory=new_record_id)
    name: str
    host: str
    port: int = 2575
    mllp: bool = True
    sending_app: str = ""
    sending_facility: str = ""
    receiving_app: str = ""
    receiving_facility: str = ""
    created_at: datetime = Field(default_factory=utc_now)

    @field_validator("name", "host")
    @classmethod
    def _required_text(cls, value: str) -> str:
        value = (value or "").strip()
        if not value:
            raise ValueError("This field is required")
        return value

    @field_validator("port")
    @classmethod
    def _port_range(cls, value: int) -> int:
        if value < 1 or value > 65535:
            raise ValueError("Port must be between 1 and 65535")
        return value

    @field_validator("sending_app", "sending_facility", "receiving_app", "receiving_facility")
    @classmethod
    def _clean_name(cls, value: str) -> str:
        return " ".join((value or "").translate(str.maketrans({c: " " for c in "|^~\\&"})).split())

    @property
    def has_names(self) -> bool:
        return any((self.sending_app, self.sending_facility, self.receiving_app, self.receiving_facility))


class Hl7Message(BaseModel):
    """A saved HL7 v2 draft. Stored as text; not parsed."""

    id: str = Field(default_factory=new_record_id)
    name: str
    body: str
    created_at: datetime = Field(default_factory=utc_now)

    @field_validator("name")
    @classmethod
    def _required_name(cls, value: str) -> str:
        value = (value or "").strip()
        if not value:
            raise ValueError("This field is required")
        return value

    @field_validator("body")
    @classmethod
    def _required_body(cls, value: str) -> str:
        value = (value or "").strip()
        if not value:
            raise ValueError("Paste an HL7 v2 message first")
        return value

    @property
    def preview(self) -> str:
        text = self.body.replace("\r\n", " ").replace("\r", " ").replace("\n", " ").strip()
        return text[:48]
