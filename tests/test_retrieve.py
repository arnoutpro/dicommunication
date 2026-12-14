"""C-GET / C-MOVE retrieve with auto-detect and fallback (app/retrieve.py)."""

from __future__ import annotations

import socket
import time
from contextlib import contextmanager

import pytest
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, generate_uid
from pynetdicom import AE, evt
from pynetdicom.presentation import build_context
from pynetdicom.sop_class import (
    CTImageStorage,
    StudyRootQueryRetrieveInformationModelFind,
    StudyRootQueryRetrieveInformationModelGet,
    StudyRootQueryRetrieveInformationModelMove,
    Verification,
)

from app import retrieve
from app.dicom_client import MAX_GET_STORAGE_CONTEXTS
from app.models import LocalAE, RemoteNode
from app.mwl_scp import STORAGE_INBOX, WorklistSCP
from app.retrieve import AUTO, C_GET, C_MOVE, Retriever, method_plan, retrieve_gate
from app.storage_sop_classes import ALL_STORAGE_SOP_CLASSES
from app.tools.anonymize import _move_identifier, _retrieve_selections

STUDY = "1.2.826.0.1.3680043.8.498.1"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _instance() -> Dataset:
    sop_uid = generate_uid()
    ds = Dataset()
    ds.file_meta = FileMetaDataset()
    ds.file_meta.MediaStorageSOPClassUID = CTImageStorage
    ds.file_meta.MediaStorageSOPInstanceUID = sop_uid
    ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    ds.SOPClassUID = CTImageStorage
    ds.SOPInstanceUID = sop_uid
    ds.StudyInstanceUID = STUDY
    ds.SeriesInstanceUID = generate_uid()
    ds.PatientName = "DOE^JANE"
    ds.PatientID = "1001"
    ds.Modality = "CT"
    ds.Rows = ds.Columns = 2
    ds.SamplesPerPixel = 1
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.BitsAllocated = ds.BitsStored = 8
    ds.HighBit = 7
    ds.PixelRepresentation = 0
    ds.PixelData = b"\x00\x01\x02\x03"
    return ds


@contextmanager
def pacs(*, get: bool, move_to: int | None = None, instances: int = 2):
    """A PACS that answers C-GET and/or C-MOVE (to ``move_to``) with ``instances`` CT images."""
    items = [_instance() for _ in range(instances)]
    calls = {"get": 0, "move": 0}

    def handle_get(event):
        calls["get"] += 1
        yield len(items)
        for item in items:
            yield 0xFF00, item

    def handle_move(event):
        calls["move"] += 1
        yield "127.0.0.1", move_to, {"contexts": [build_context(str(CTImageStorage))]}
        yield len(items)
        for item in items:
            yield 0xFF00, item

    ae = AE(ae_title="QR_SCP")
    ae.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
    handlers = []
    if get:
        ae.add_supported_context(StudyRootQueryRetrieveInformationModelGet)
        ae.add_supported_context(CTImageStorage, scu_role=True, scp_role=True)
        handlers.append((evt.EVT_C_GET, handle_get))
    if move_to is not None:
        ae.add_supported_context(StudyRootQueryRetrieveInformationModelMove)
        handlers.append((evt.EVT_C_MOVE, handle_move))
    port = _free_port()
    server = ae.start_server(("127.0.0.1", port), block=False, evt_handlers=handlers)
    time.sleep(0.05)
    try:
        yield port, calls
    finally:
        server.shutdown()


def _remote(port: int, method: str = AUTO) -> RemoteNode:
    return RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port, retrieve_method=method)


LOCAL = LocalAE(ae_title="DICOMM", timeout_seconds=5)
ENTITY = {"study_uid": STUDY}


@pytest.fixture(autouse=True)
def _forget():
    retrieve.forget_detected()
    yield
    retrieve.forget_detected()


@pytest.fixture
def storage_scp(store):
    port = _free_port()
    store.save_local(LocalAE(ae_title="DICOMM", host="127.0.0.1", port=port, timeout_seconds=5, storage_scp_enabled=True))
    scp = WorklistSCP(store)
    scp.start()
    assert scp.running, scp.last_error
    yield port
    scp.stop()


# -- planning ---------------------------------------------------------------------------


def test_plan_follows_the_chosen_method() -> None:
    assert method_plan(_remote(1, C_GET)) == [C_GET]
    assert method_plan(_remote(1, C_MOVE)) == [C_MOVE]
    assert method_plan(_remote(1, AUTO)) == [C_GET, C_MOVE]


def test_auto_does_not_plan_c_move_when_the_storage_scp_is_down() -> None:
    assert method_plan(_remote(1, AUTO), move_ready=False) == [C_GET]


def test_gate_only_blocks_a_remote_that_must_use_c_move() -> None:
    message = "Accept C-STORE is off."
    assert retrieve_gate(_remote(1, C_MOVE), message) == (message, False)
    assert retrieve_gate(_remote(1, C_GET), message) == (None, False)
    assert retrieve_gate(_remote(1, AUTO), message) == (None, False)
    assert retrieve_gate(_remote(1, AUTO), None) == (None, True)
    assert retrieve_gate(_remote(1, C_MOVE), None) == (None, True)


def test_a_get_association_stays_within_the_128_context_limit() -> None:
    assert len(ALL_STORAGE_SOP_CLASSES) > MAX_GET_STORAGE_CONTEXTS
    assert MAX_GET_STORAGE_CONTEXTS + 1 <= 128


# -- C-GET ------------------------------------------------------------------------------


def test_c_get_retrieves_without_a_storage_scp() -> None:
    with pacs(get=True) as (port, calls):
        datasets, error, _contexts, outcomes = _retrieve_selections(
            LOCAL, _remote(port, C_GET), [ENTITY], "DICOMM", move_ready=False
        )
    assert error is None, error
    assert len(datasets) == 2
    assert calls == {"get": 1, "move": 0}
    assert outcomes[0]["method"] == "C-GET"
    assert outcomes[0]["count"] == 2
    assert all(getattr(ds, "file_meta", None) is not None for ds in datasets)


def test_c_get_only_reports_a_pacs_without_c_get_and_does_not_fall_back(storage_scp) -> None:
    with pacs(get=False, move_to=storage_scp) as (port, calls):
        datasets, error, _contexts, _outcomes = _retrieve_selections(LOCAL, _remote(port, C_GET), [ENTITY], "DICOMM")
    assert datasets == []
    assert error
    assert calls["move"] == 0


# -- auto -------------------------------------------------------------------------------


def test_auto_uses_c_get_when_the_pacs_supports_it(storage_scp) -> None:
    with pacs(get=True, move_to=storage_scp) as (port, calls):
        datasets, error, _contexts, outcomes = _retrieve_selections(LOCAL, _remote(port), [ENTITY], "DICOMM")
    assert error is None, error
    assert len(datasets) == 2
    assert calls == {"get": 1, "move": 0}
    assert outcomes[0]["method"] == "C-GET"
    assert retrieve.detected_method(_remote(port)) == C_GET


def test_auto_falls_back_to_c_move_and_remembers_it(storage_scp) -> None:
    with pacs(get=False, move_to=storage_scp) as (port, calls):
        remote = _remote(port)
        datasets, error, _contexts, outcomes = _retrieve_selections(LOCAL, remote, [ENTITY, ENTITY], "DICOMM")
        assert error is None, error
        assert len(datasets) == 4
        assert calls["move"] == 2
        assert [item["method"] for item in outcomes] == ["C-MOVE", "C-MOVE"]
        assert "C-GET did not work" in outcomes[0]["notes"][0]
        assert outcomes[1]["notes"] == []  # the second selection did not probe C-GET again
        assert retrieve.detected_method(remote) == C_MOVE
        assert method_plan(remote)[0] == C_MOVE  # the next run starts with what worked


def test_auto_without_a_storage_scp_stays_on_c_get() -> None:
    with pacs(get=False) as (port, _calls):
        datasets, error, _contexts, _outcomes = _retrieve_selections(
            LOCAL, _remote(port), [ENTITY], "DICOMM", move_ready=False
        )
    assert datasets == []
    assert error


# -- C-MOVE -----------------------------------------------------------------------------


def test_c_move_only_never_tries_c_get(storage_scp) -> None:
    with pacs(get=True, move_to=storage_scp) as (port, calls):
        datasets, error, _contexts, outcomes = _retrieve_selections(LOCAL, _remote(port, C_MOVE), [ENTITY], "DICOMM")
    assert error is None, error
    assert len(datasets) == 2
    assert calls == {"get": 0, "move": 1}
    assert outcomes[0]["method"] == "C-MOVE"


def test_one_request_per_association_when_asked(storage_scp) -> None:
    with pacs(get=False, move_to=storage_scp) as (port, calls):
        STORAGE_INBOX.begin()
        retriever = Retriever(LOCAL, _remote(port, C_MOVE), "DICOMM", reuse_association=False)
        try:
            first = retriever.fetch(_move_identifier(ENTITY))
            assert first.got == 2 and retriever._assoc is None
        finally:
            retriever.abort()
            STORAGE_INBOX.finish()


# -- config page ------------------------------------------------------------------------


def test_remote_form_explains_and_saves_the_retrieve_method(client, store) -> None:
    page = client.get("/config/remotes").text
    assert "Retrieve images with" in page
    assert "C-GET only" in page and "C-MOVE only" in page
    assert "same</em> connection" in page  # the C-GET vs C-MOVE explanation is on the page
    assert "registered on the PACS" in page

    response = client.post(
        "/config/remotes",
        data={"name": "Main PACS", "ae_title": "PACS", "host": "10.0.0.5", "port": "104", "retrieve_method": "c-get"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    saved = store.load().remotes[-1]
    assert saved.retrieve_method == "c-get"
    assert "C-GET only" in client.get("/config/remotes").text


def test_remote_defaults_to_auto_and_rejects_an_unknown_method(client, store) -> None:
    client.post("/config/remotes", data={"name": "A", "ae_title": "A", "host": "10.0.0.5", "port": "104"})
    assert store.load().remotes[-1].retrieve_method == "auto"
    bad = client.post(
        "/config/remotes",
        data={"name": "B", "ae_title": "B", "host": "10.0.0.6", "port": "104", "retrieve_method": "c-fetch"},
    )
    assert bad.status_code == 400


# -- what the user sees: the summary line and the log -----------------------------------


def test_summary_names_the_method_and_why_auto_fell_back(storage_scp) -> None:
    from app.tools.anonymize import retrieve_summary

    with pacs(get=False, move_to=storage_scp) as (port, _calls):
        *_rest, outcomes = _retrieve_selections(LOCAL, _remote(port), [ENTITY], "DICOMM")
    text = retrieve_summary(outcomes)
    assert text.startswith(" Retrieved with C-MOVE.")
    assert "C-GET did not work" in text and "fell back to C-MOVE" in text

    with pacs(get=True) as (port, _calls):
        *_rest, outcomes = _retrieve_selections(LOCAL, _remote(port, C_GET), [ENTITY], "DICOMM", move_ready=False)
    assert retrieve_summary(outcomes) == " Retrieved with C-GET."
    assert retrieve_summary([{"count": 0, "method": "C-GET"}]) == ""


def test_the_log_says_which_method_was_used_and_why(storage_scp, caplog) -> None:
    import logging

    with caplog.at_level(logging.INFO, logger="dicommunication"):
        with pacs(get=False, move_to=storage_scp) as (port, _calls):
            _retrieve_selections(LOCAL, _remote(port), [ENTITY], "DICOMM")
        with pacs(get=True) as (port, _calls):
            _retrieve_selections(LOCAL, _remote(port, C_GET), [ENTITY], "DICOMM", move_ready=False)
    lines = [record.getMessage() for record in caplog.records]
    assert any("setting Auto, will try C-GET then C-MOVE" in line for line in lines)
    assert any("C-GET did not work" in line and "falling back to C-MOVE" in line for line in lines)
    assert any("2 object(s) received with C-MOVE" in line for line in lines)
    assert any("setting C-GET, will try C-GET" in line for line in lines)
    assert any("2 object(s) received with C-GET" in line for line in lines)


# -- Test connection --------------------------------------------------------------------


def _find_pacs(*, get: bool, move_unknown: bool = False):
    """A PACS with FIND/MOVE (and GET), whose C-MOVE answers 0xA801 when ``move_unknown``."""

    @contextmanager
    def run():
        def handle_move(event):
            if move_unknown:
                yield None
            else:
                yield "127.0.0.1", 9, {"contexts": [build_context(str(CTImageStorage))]}
                yield 0
        ae = AE(ae_title="QR_SCP")
        ae.add_supported_context(Verification)
        ae.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
        ae.add_supported_context(StudyRootQueryRetrieveInformationModelMove)
        handlers = [(evt.EVT_C_MOVE, handle_move), (evt.EVT_C_FIND, lambda event: iter([(0x0000, None)]))]
        if get:
            ae.add_supported_context(StudyRootQueryRetrieveInformationModelGet)
            ae.add_supported_context(CTImageStorage, scu_role=True, scp_role=True)
            handlers.append((evt.EVT_C_GET, lambda event: iter([0])))
        port = _free_port()
        server = ae.start_server(("127.0.0.1", port), block=False, evt_handlers=handlers)
        time.sleep(0.05)
        try:
            yield port
        finally:
            server.shutdown()

    return run()


def _statuses(outcome) -> dict[str, str]:
    return {check.name: check.status for check in outcome.checks}


def test_node_test_reports_what_the_node_supports() -> None:
    from app.node_test import test_remote

    with _find_pacs(get=True) as port:
        outcome = test_remote(LOCAL, _remote(port), dest_ae="DICOMM", storage_ready=False)
    status = _statuses(outcome)
    assert outcome.ok
    assert status["Association"] == "ok" and status["C-ECHO"] == "ok" and status["C-FIND"] == "ok"
    assert status["C-GET"] == "ok"
    assert "Auto will use C-GET" in outcome.conclusion

    with _find_pacs(get=False) as port:
        outcome = test_remote(LOCAL, _remote(port), dest_ae="DICOMM", storage_ready=True)
    assert _statuses(outcome)["C-GET"] == "warn"
    assert "fall back to C-MOVE" in outcome.conclusion

    with _find_pacs(get=False) as port:
        outcome = test_remote(LOCAL, _remote(port, C_GET), dest_ae="DICOMM", storage_ready=True)
    assert "does not support C-GET" in outcome.conclusion


def test_node_test_flags_an_unregistered_move_destination() -> None:
    from app.node_test import test_remote

    with _find_pacs(get=False, move_unknown=True) as port:
        outcome = test_remote(LOCAL, _remote(port), dest_ae="DICOMM", storage_ready=True)
    destination = next(check for check in outcome.checks if check.name == "C-MOVE destination")
    assert destination.status in ("warn", "info")


def test_node_test_reports_an_unreachable_node() -> None:
    from app.node_test import test_remote

    outcome = test_remote(LOCAL.model_copy(update={"timeout_seconds": 2}), _remote(_free_port()), dest_ae="DICOMM", storage_ready=True)
    assert not outcome.ok
    assert _statuses(outcome) == {"Association": "fail"}
    assert "could not be reached" in outcome.conclusion


def test_test_button_works_from_the_form_and_for_a_saved_node(client, store) -> None:
    page = client.get("/config/remotes").text
    assert "Test connection" in page and "/config/remotes/test" in page

    empty = client.post("/config/remotes/test", data={})
    assert "Fill in at least" in empty.text

    with _find_pacs(get=True) as port:
        shown = client.post(
            "/config/remotes/test",
            data={"name": "x", "ae_title": "QR_SCP", "host": "127.0.0.1", "port": str(port)},
        )
        assert "Reachable" in shown.text and "Auto will use C-GET" in shown.text
        store.add_remote(RemoteNode(name="saved", ae_title="QR_SCP", host="127.0.0.1", port=port))
        saved = store.load().remotes[-1]
        again = client.post("/config/remotes/test", data={"remote_id": saved.id})
        assert "Reachable" in again.text and "saved" in again.text
        assert "node-test-result-list" in client.get("/config/remotes").text
    assert len(store.load().remotes) == 1  # testing a form stored nothing


class _SilentAssoc:
    """An association whose C-GET/C-MOVE gets no usable answer, as when a PACS drops an unknown AE."""

    def send_c_get(self, *args, **kwargs):
        yield Dataset(), None

    send_c_move = send_c_get


def test_a_silent_pacs_gets_the_unknown_ae_hint_on_retrieve() -> None:
    retriever = object.__new__(Retriever)
    retriever._assoc = _SilentAssoc()
    retriever.dest_ae = "DICOMM"
    result = retriever._send(C_GET, Dataset())
    assert result.lost
    assert "DicomModalities" in result.error


def test_a_silent_pacs_gets_the_unknown_ae_hint_in_the_node_test() -> None:
    from app.node_test import _check_move_destination

    check = _check_move_destination(_SilentAssoc(), "DICOMM")
    assert "DicomModalities" in check.message
