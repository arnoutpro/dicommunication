"""Optional local MWL SCP and Structured Report C-STORE on the listen port."""

from __future__ import annotations

import threading

from pynetdicom import AE, evt
from pynetdicom.sop_class import ModalityWorklistInformationFind, Verification

from app import dicom_tls
from app.applog import log
from app.mwl import entry_to_dataset, matches_entry, query_from_identifier
from app.dicom_client import storage_transfer_syntaxes
from app.storage_sop_classes import ALL_STORAGE_SOP_CLASSES, is_philips_private, register_philips_storage_class, sop_class_label
from app.store import ConfigStore


class StorageInbox:
    """Collect C-STORE datasets for one in-flight C-MOVE retrieve."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._capturing = False
        self._datasets: list = []
        self._associations: list[dict] = []

    def begin(self) -> None:
        with self._lock:
            self._datasets = []
            self._associations = []
            self._capturing = True

    def note_association(self, info: dict) -> None:
        """Remember an incoming association (who, which SOP Classes were accepted or turned
        away) while a retrieve is in flight, so a failed C-MOVE can be explained. No patient data."""
        with self._lock:
            if self._capturing and len(self._associations) < 50:
                self._associations.append(info)

    def associations(self) -> list[dict]:
        with self._lock:
            return list(self._associations)

    def add(self, dataset) -> None:
        with self._lock:
            if not self._capturing:
                return
            try:
                self._datasets.append(dataset.copy())
            except Exception:  # noqa: BLE001
                self._datasets.append(dataset)

    def count(self) -> int:
        with self._lock:
            return len(self._datasets)

    def finish(self) -> list:
        with self._lock:
            self._capturing = False
            items = list(self._datasets)
            self._datasets = []
            return items


STORAGE_INBOX = StorageInbox()


class WorklistSCP:
    def __init__(self, store: ConfigStore) -> None:
        self.store = store
        self.server = None
        self.last_error: str | None = None

    def start(self) -> None:
        self.stop()
        config = self.store.load()
        mwl = config.local.mwl_scp_enabled
        storage_enabled = config.local.storage_scp_enabled
        if not mwl and not storage_enabled:
            return
        if config.local.listener_paused:
            self.last_error = None
            log.info("Local DICOM SCP is paused (Stop listening): port %s is free", config.local.port)
            return
        bind_host = "0.0.0.0" if config.local.host in {"0.0.0.0", ""} else config.local.host
        try:
            ae = AE(ae_title=config.local.ae_title)
            ae.add_supported_context(Verification)
            handlers = [(evt.EVT_C_ECHO, lambda event: 0x0000)]
            if mwl:
                ae.add_supported_context(ModalityWorklistInformationFind)
                handlers.append((evt.EVT_C_FIND, self._on_find))
            if storage_enabled:
                syntaxes = storage_transfer_syntaxes(config.local)
                for sop in ALL_STORAGE_SOP_CLASSES:
                    ae.add_supported_context(sop, syntaxes)
                handlers.append((evt.EVT_C_STORE, self._on_store))
                handlers.append((evt.EVT_REQUESTED, self._on_requested))
                handlers.append((evt.EVT_ESTABLISHED, self._on_association))
            context = dicom_tls.server_context(config.local, self.store.data_dir) if config.local.tls else None
            self.server = ae.start_server(
                (bind_host, config.local.port),
                block=False,
                ssl_context=context,
                evt_handlers=handlers,
            )
            self.last_error = None
            log.info(
                "Local DICOM SCP listening on %s:%s as %s (MWL %s, C-STORE %s, TLS %s)",
                bind_host,
                config.local.port,
                config.local.ae_title,
                "on" if mwl else "off",
                "on" if storage_enabled else "off",
                "on" if config.local.tls else "off",
            )
        except dicom_tls.TlsConfigError as exc:
            self.server = None
            self.last_error = f"Could not start the local DICOM SCP with TLS: {exc}"
            log.warning("%s", self.last_error)
        except OSError as exc:
            self.server = None
            self.last_error = f"Could not start local DICOM SCP on {bind_host}:{config.local.port}: {exc}"
            log.warning("%s", self.last_error)

    def stop(self) -> None:
        if self.server is not None:
            try:
                self.server.shutdown()
            except Exception:  # noqa: BLE001
                pass
            self.server = None
            log.info("Local DICOM SCP stopped")

    def restart(self) -> None:
        self.start()

    @property
    def running(self) -> bool:
        return self.server is not None

    def _on_find(self, event):
        query = query_from_identifier(event.identifier)
        for entry in self.store.list_worklist():
            if matches_entry(entry, query):
                yield 0xFF00, entry_to_dataset(entry)
        yield 0x0000, None

    def _on_requested(self, event) -> None:
        """Accept the Philips private SOP Classes a PACS offers.

        pynetdicom only accepts the classes it was given up front, and Philips defines many private ones under its own
        UID root (1.3.46.670589). They are accepted for this one association, with the transfer syntaxes it proposes, so
        a Philips PACS can move any of its own objects here. Classes from any other private root stay refused.
        """
        try:
            from pynetdicom.presentation import build_context

            assoc = event.assoc
            known = {str(context.abstract_syntax) for context in assoc.acceptor.supported_contexts}
            for context in assoc.requestor.requested_contexts:
                uid = str(context.abstract_syntax)
                if is_philips_private(uid) and uid not in known:
                    known.add(uid)
                    register_philips_storage_class(uid)
                    assoc.acceptor.supported_contexts.append(build_context(uid, [str(ts) for ts in context.transfer_syntax]))
        except Exception as exc:  # noqa: BLE001 — a failure here must only mean the class is refused, as before
            log.debug("Could not accept a Philips private SOP Class: %s", exc)

    def _on_association(self, event) -> None:
        """Note an association made to this listener (see StorageInbox.note_association)."""
        try:
            assoc = event.assoc

            def describe(context) -> dict:
                syntax = context.transfer_syntax[0].name if getattr(context, "transfer_syntax", None) else ""
                uid = str(context.abstract_syntax)
                return {"sop_class": sop_class_label(uid, str(context.abstract_syntax.name)), "uid": uid, "transfer_syntax": syntax}

            STORAGE_INBOX.note_association(
                {
                    "calling_ae": str(getattr(assoc.requestor, "ae_title", "") or ""),
                    "address": str(getattr(assoc.requestor, "address", "") or ""),
                    "accepted": [describe(context) for context in assoc.accepted_contexts],
                    "rejected": [describe(context) for context in assoc.rejected_contexts],
                }
            )
        except Exception as exc:  # noqa: BLE001 — a diagnostic must never break a retrieve
            log.debug("Could not note an incoming association: %s", exc)

    def _on_store(self, event):
        try:
            dataset = event.dataset
            dataset.file_meta = event.file_meta
            STORAGE_INBOX.add(dataset)
            return 0x0000
        except Exception as exc:  # noqa: BLE001
            log.warning("C-STORE failed: %s", exc)
            return 0xC211
