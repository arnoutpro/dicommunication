from __future__ import annotations

import socket
import threading
import time
from datetime import datetime, timedelta, timezone

from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import ImplicitVRLittleEndian, generate_uid
from pynetdicom import AE, evt
from pynetdicom.presentation import build_context
from pynetdicom.sop_class import (
    CTImageStorage,
    StudyRootQueryRetrieveInformationModelFind,
    StudyRootQueryRetrieveInformationModelMove,
)

from app.models import LocalAE, RemoteNode, RouteRule, RouteRun
from app.mwl_scp import WorklistSCP
from app.router_scheduler import RouterScheduler, compute_next_run
from app.store import ConfigStore


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _study_ds(study_uid: str) -> Dataset:
    ds = Dataset()
    ds.QueryRetrieveLevel = "STUDY"
    ds.StudyInstanceUID = study_uid
    ds.PatientName = "DOE^JANE"
    ds.PatientID = "1001"
    ds.StudyDate = "20260101"
    ds.AccessionNumber = "ACC1"
    ds.ModalitiesInStudy = "CT"
    ds.StudyDescription = "CT CHEST"
    return ds


def _instance(study_uid: str) -> Dataset:
    now = datetime.now(timezone.utc)
    sop_uid = generate_uid()
    ds = Dataset()
    ds.file_meta = FileMetaDataset()
    ds.file_meta.MediaStorageSOPClassUID = CTImageStorage
    ds.file_meta.MediaStorageSOPInstanceUID = sop_uid
    ds.file_meta.TransferSyntaxUID = ImplicitVRLittleEndian
    ds.SOPClassUID = CTImageStorage
    ds.SOPInstanceUID = sop_uid
    ds.StudyInstanceUID = study_uid
    ds.SeriesInstanceUID = generate_uid()
    ds.PatientName = "DOE^JANE"
    ds.PatientID = "1001"
    ds.StudyDate = now.strftime("%Y%m%d")
    ds.Modality = "CT"
    ds.SeriesNumber = 1
    ds.InstanceNumber = 1
    ds.Rows = 2
    ds.Columns = 2
    ds.SamplesPerPixel = 1
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.BitsAllocated = 8
    ds.BitsStored = 8
    ds.HighBit = 7
    ds.PixelRepresentation = 0
    ds.PixelData = b"\x00\x00\x00\x00"
    return ds


def test_compute_next_run_interval() -> None:
    rule = RouteRule(name="X", source_remote_id="pacs1", interval_minutes=30)
    after = datetime(2026, 1, 1, 10, 0, tzinfo=timezone.utc)
    assert compute_next_run(rule, after) == after + timedelta(minutes=30)


def test_compute_next_run_daily_same_day() -> None:
    rule = RouteRule(
        name="X",
        source_remote_id="pacs1",
        schedule_mode="daily",
        daily_times=["08:00", "20:00"],
    )
    after = datetime(2026, 1, 1, 9, 0, tzinfo=timezone.utc).astimezone().replace(
        hour=9, minute=0, second=0, microsecond=0
    )
    next_run = compute_next_run(rule, after.astimezone(timezone.utc))
    local_next = next_run.astimezone()
    assert local_next.hour == 20
    assert local_next.date() == after.date()


def test_compute_next_run_daily_respects_days_of_week() -> None:
    # 2026-01-01 is a Thursday (weekday 3); only allow Monday (0).
    rule = RouteRule(
        name="X",
        source_remote_id="pacs1",
        schedule_mode="daily",
        daily_times=["08:00"],
        days_of_week=[0],
    )
    after = datetime(2026, 1, 1, 6, 0, tzinfo=timezone.utc).astimezone()
    next_run = compute_next_run(rule, after.astimezone(timezone.utc)).astimezone()
    assert next_run.weekday() == 0
    assert next_run > after


def test_run_rule_reports_new_studies_without_destination(store: ConfigStore) -> None:
    port = _free_port()

    def handle_find(event):
        yield 0xFF00, _study_ds("1.2.3")
        yield 0x0000, None

    scp = AE(ae_title="QR_SCP")
    scp.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
    server = scp.start_server(("127.0.0.1", port), block=False, evt_handlers=[(evt.EVT_C_FIND, handle_find)])
    try:
        time.sleep(0.05)
        remote = store.add_remote(
            RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        ).remotes[-1]
        rule = store.add_route_rule(
            RouteRule(name="Nightly CT", source_remote_id=remote.id, modality="CT", date_scope="all")
        )
        storage_scp = WorklistSCP(store)
        scheduler = RouterScheduler(store, storage_scp)

        run = scheduler.run_rule(rule)
        assert run.ok, run.error
        assert run.matched_count == 1
        assert run.new_count == 1
        assert run.matches[0].status == "found"

        reloaded_rule = store.get_route_rule(rule.id)
        assert reloaded_rule.has_seen("1.2.3")
        assert reloaded_rule.last_run_ok is True
        assert reloaded_rule.next_run_at is not None

        # A second run sees the same study again but it is no longer new.
        second = scheduler.run_rule(store.get_route_rule(rule.id))
        assert second.matched_count == 1
        assert second.new_count == 0

        runs = store.list_route_runs(rule_id=rule.id)
        assert len(runs) == 2
    finally:
        server.shutdown()


def test_run_rule_exports_matches_without_patient_fields(store: ConfigStore, tmp_path) -> None:
    import json

    port = _free_port()

    def handle_find(event):
        yield 0xFF00, _study_ds("1.2.3")
        yield 0x0000, None

    scp = AE(ae_title="QR_SCP")
    scp.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
    server = scp.start_server(("127.0.0.1", port), block=False, evt_handlers=[(evt.EVT_C_FIND, handle_find)])
    try:
        time.sleep(0.05)
        remote = store.add_remote(
            RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        ).remotes[-1]
        export_dir = tmp_path / "exports"
        rule = store.add_route_rule(
            RouteRule(
                name="Daily Report",
                source_remote_id=remote.id,
                date_scope="all",
                export_dir=str(export_dir),
            )
        )
        storage_scp = WorklistSCP(store)
        scheduler = RouterScheduler(store, storage_scp)

        now = datetime(2026, 3, 15, 12, 0, tzinfo=timezone.utc)
        run = scheduler.run_rule(rule, now=now)
        assert run.ok, run.error

        files = list(export_dir.glob("*.json"))
        assert len(files) == 1
        assert files[0].name == "daily-report-2026-03-15.json"
        payload = json.loads(files[0].read_text())
        assert payload["rule_name"] == "Daily Report"
        assert payload["count"] == 1
        study = payload["studies"][0]
        assert study["study_instance_uid"] == "1.2.3"
        assert study["modality"] == "CT"
        assert study["accession_number"] == "ACC1"
        assert "patient_name" not in study
        assert "patient_id" not in study
    finally:
        server.shutdown()


def test_run_rule_without_export_dir_writes_nothing(store: ConfigStore, tmp_path) -> None:
    port = _free_port()

    def handle_find(event):
        yield 0xFF00, _study_ds("1.2.4")
        yield 0x0000, None

    scp = AE(ae_title="QR_SCP")
    scp.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
    server = scp.start_server(("127.0.0.1", port), block=False, evt_handlers=[(evt.EVT_C_FIND, handle_find)])
    try:
        time.sleep(0.05)
        remote = store.add_remote(
            RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)
        ).remotes[-1]
        rule = store.add_route_rule(
            RouteRule(name="No Export", source_remote_id=remote.id, date_scope="all")
        )
        storage_scp = WorklistSCP(store)
        scheduler = RouterScheduler(store, storage_scp)

        run = scheduler.run_rule(rule)
        assert run.ok, run.error
        assert not (tmp_path / "exports").exists()
    finally:
        server.shutdown()


def test_run_rule_retrieves_and_forwards_new_studies(store: ConfigStore) -> None:
    storage_port = _free_port()
    pacs_port = _free_port()
    dest_port = _free_port()
    instance = _instance("1.2.3")

    def handle_find(event):
        yield 0xFF00, _study_ds("1.2.3")
        yield 0x0000, None

    def handle_move(event):
        yield "127.0.0.1", storage_port, {"contexts": [build_context(str(instance.SOPClassUID))]}
        yield 1
        yield 0xFF00, instance

    pacs_ae = AE(ae_title="QR_SCP")
    pacs_ae.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
    pacs_ae.add_supported_context(StudyRootQueryRetrieveInformationModelMove)
    pacs_server = pacs_ae.start_server(
        ("127.0.0.1", pacs_port),
        block=False,
        evt_handlers=[(evt.EVT_C_FIND, handle_find), (evt.EVT_C_MOVE, handle_move)],
    )

    received: list[Dataset] = []

    def handle_store(event):
        received.append(event.dataset)
        return 0x0000

    dest_ae = AE(ae_title="DEST_SCP")
    dest_ae.add_supported_context(CTImageStorage)
    dest_server = dest_ae.start_server(
        ("127.0.0.1", dest_port), block=False, evt_handlers=[(evt.EVT_C_STORE, handle_store)]
    )

    try:
        time.sleep(0.05)
        store.save_local(
            LocalAE(
                ae_title="DICOMM",
                host="127.0.0.1",
                port=storage_port,
                timeout_seconds=5,
                storage_scp_enabled=True,
            )
        )
        pacs = store.add_remote(RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=pacs_port))
        pacs_node = pacs.remotes[-1]
        dest = store.add_remote(RemoteNode(name="dest", ae_title="DEST_SCP", host="127.0.0.1", port=dest_port))
        dest_node = dest.remotes[-1]

        rule = store.add_route_rule(
            RouteRule(
                name="Forward CT",
                source_remote_id=pacs_node.id,
                modality="CT",
                date_scope="all",
                destination_remote_ids=[dest_node.id],
            )
        )

        storage_scp = WorklistSCP(store)
        storage_scp.start()
        assert storage_scp.running, storage_scp.last_error
        scheduler = RouterScheduler(store, storage_scp)
        run = scheduler.run_rule(rule)

        assert run.ok, run.error
        assert run.new_count == 1
        assert run.matches[0].status == "forwarded", run.matches[0].error
        assert len(received) == 1
        assert str(received[0].SOPInstanceUID) == str(instance.SOPInstanceUID)

        reloaded_rule = store.get_route_rule(rule.id)
        assert reloaded_rule.has_seen("1.2.3")
    finally:
        storage_scp.stop()
        pacs_server.shutdown()
        dest_server.shutdown()


def test_run_rule_without_storage_scp_running_marks_failed(store: ConfigStore) -> None:
    port = _free_port()

    def handle_find(event):
        yield 0xFF00, _study_ds("1.2.3")
        yield 0x0000, None

    scp = AE(ae_title="QR_SCP")
    scp.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
    server = scp.start_server(("127.0.0.1", port), block=False, evt_handlers=[(evt.EVT_C_FIND, handle_find)])
    try:
        time.sleep(0.05)
        remote = store.add_remote(
            RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port, retrieve_method="c-move")
        )
        pacs_node = remote.remotes[-1]
        dest = store.add_remote(RemoteNode(name="dest", ae_title="DEST_SCP", host="127.0.0.1", port=104))
        dest_node = dest.remotes[-1]
        rule = store.add_route_rule(
            RouteRule(
                name="Forward CT",
                source_remote_id=pacs_node.id,
                modality="CT",
                date_scope="all",
                destination_remote_ids=[dest_node.id],
            )
        )
        storage_scp = WorklistSCP(store)  # never started: storage_scp_enabled defaults False
        scheduler = RouterScheduler(store, storage_scp)
        run = scheduler.run_rule(rule)

        assert run.ok
        assert run.matches[0].status == "failed"
        assert "Storage SCP" in run.matches[0].error
        assert not store.get_route_rule(rule.id).has_seen("1.2.3")
    finally:
        server.shutdown()


def test_tick_skips_stopped_paused_and_not_due_rules(store: ConfigStore) -> None:
    remote = store.add_remote(RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=1)).remotes[-1]
    stopped = store.add_route_rule(
        RouteRule(name="Stopped", source_remote_id=remote.id, status="stopped")
    )
    paused = store.add_route_rule(
        RouteRule(name="Paused", source_remote_id=remote.id, status="paused")
    )
    not_due = store.add_route_rule(RouteRule(name="Not due", source_remote_id=remote.id))
    store.save_route_rule_run_state(
        store.get_route_rule(not_due.id).model_copy(
            update={"next_run_at": datetime.now(timezone.utc) + timedelta(hours=1)}
        )
    )

    storage_scp = WorklistSCP(store)
    scheduler = RouterScheduler(store, storage_scp)
    scheduler._tick()

    assert store.get_route_rule(stopped.id).last_run_at is None
    assert store.get_route_rule(paused.id).last_run_at is None
    assert store.get_route_rule(not_due.id).last_run_at is None
    assert store.list_route_runs() == []


def test_run_rule_stops_between_targets_when_interrupted_and_keeps_completed_work(
    store: ConfigStore,
) -> None:
    """Pausing/stopping mid-run must not redo or lose already-forwarded studies."""
    storage_port = _free_port()
    pacs_port = _free_port()
    dest_port = _free_port()
    instance_1 = _instance("1.2.1")
    instance_2 = _instance("1.2.2")

    def handle_find(event):
        yield 0xFF00, _study_ds("1.2.1")
        yield 0xFF00, _study_ds("1.2.2")
        yield 0x0000, None

    def handle_move(event):
        study_uid = str(event.identifier.StudyInstanceUID)
        instance = instance_1 if study_uid == "1.2.1" else instance_2
        yield "127.0.0.1", storage_port, {"contexts": [build_context(str(instance.SOPClassUID))]}
        yield 1
        yield 0xFF00, instance

    pacs_ae = AE(ae_title="QR_SCP")
    pacs_ae.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
    pacs_ae.add_supported_context(StudyRootQueryRetrieveInformationModelMove)
    pacs_server = pacs_ae.start_server(
        ("127.0.0.1", pacs_port),
        block=False,
        evt_handlers=[(evt.EVT_C_FIND, handle_find), (evt.EVT_C_MOVE, handle_move)],
    )

    interrupt = threading.Event()
    received: list[Dataset] = []

    def handle_store(event):
        received.append(event.dataset)
        interrupt.set()  # simulate Pause/Stop being clicked right after the first forward
        return 0x0000

    dest_ae = AE(ae_title="DEST_SCP")
    dest_ae.add_supported_context(CTImageStorage)
    dest_server = dest_ae.start_server(
        ("127.0.0.1", dest_port), block=False, evt_handlers=[(evt.EVT_C_STORE, handle_store)]
    )

    try:
        time.sleep(0.05)
        store.save_local(
            LocalAE(
                ae_title="DICOMM",
                host="127.0.0.1",
                port=storage_port,
                timeout_seconds=5,
                storage_scp_enabled=True,
            )
        )
        pacs_node = store.add_remote(RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=pacs_port)).remotes[-1]
        dest_node = store.add_remote(RemoteNode(name="dest", ae_title="DEST_SCP", host="127.0.0.1", port=dest_port)).remotes[-1]
        rule = store.add_route_rule(
            RouteRule(
                name="Forward CT",
                source_remote_id=pacs_node.id,
                modality="CT",
                date_scope="all",
                destination_remote_ids=[dest_node.id],
            )
        )

        storage_scp = WorklistSCP(store)
        storage_scp.start()
        assert storage_scp.running, storage_scp.last_error
        scheduler = RouterScheduler(store, storage_scp)
        run = scheduler.run_rule(rule, interrupt=interrupt)

        assert run.status == "interrupted"
        assert run.new_count == 2
        assert len(run.matches) == 1
        assert run.matches[0].status == "forwarded"
        assert len(received) == 1

        reloaded = store.get_route_rule(rule.id)
        assert reloaded.has_seen("1.2.1")
        assert not reloaded.has_seen("1.2.2")
    finally:
        storage_scp.stop()
        pacs_server.shutdown()
        dest_server.shutdown()


def test_request_pause_keeps_next_run_at_for_catch_up(store: ConfigStore) -> None:
    remote = store.add_remote(RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=1)).remotes[-1]
    when = datetime.now(timezone.utc) + timedelta(minutes=5)
    rule = store.add_route_rule(RouteRule(name="X", source_remote_id=remote.id))
    store.save_route_rule_run_state(store.get_route_rule(rule.id).model_copy(update={"next_run_at": when}))

    scheduler = RouterScheduler(store, WorklistSCP(store))
    updated = scheduler.request_pause(rule.id)

    assert updated.status == "paused"
    assert updated.next_run_at == when
    assert store.get_route_rule(rule.id).status == "paused"


def test_request_stop_clears_next_run_at(store: ConfigStore) -> None:
    remote = store.add_remote(RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=1)).remotes[-1]
    when = datetime.now(timezone.utc) + timedelta(minutes=5)
    rule = store.add_route_rule(RouteRule(name="X", source_remote_id=remote.id))
    store.save_route_rule_run_state(store.get_route_rule(rule.id).model_copy(update={"next_run_at": when}))

    scheduler = RouterScheduler(store, WorklistSCP(store))
    updated = scheduler.request_stop(rule.id)

    assert updated.status == "stopped"
    assert updated.next_run_at is None


def test_request_pause_and_stop_interrupt_a_running_rule(store: ConfigStore) -> None:
    remote = store.add_remote(RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=1)).remotes[-1]
    rule = store.add_route_rule(RouteRule(name="X", source_remote_id=remote.id))
    scheduler = RouterScheduler(store, WorklistSCP(store))

    event = scheduler._register(rule.id)
    assert event is not None
    assert scheduler.is_running(rule.id)

    scheduler.request_pause(rule.id)
    assert event.is_set()

    scheduler._unregister(rule.id)
    assert not scheduler.is_running(rule.id)


def test_start_rule_reactivates_a_paused_rule_and_runs_it(store: ConfigStore) -> None:
    remote = store.add_remote(RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=1)).remotes[-1]
    stale = datetime.now(timezone.utc) - timedelta(minutes=1)
    rule = store.add_route_rule(RouteRule(name="X", source_remote_id=remote.id, status="paused"))
    store.save_route_rule_run_state(store.get_route_rule(rule.id).model_copy(update={"next_run_at": stale}))

    before = datetime.now(timezone.utc)
    scheduler = RouterScheduler(store, WorklistSCP(store))
    outcome = scheduler.start_rule(rule.id)
    assert outcome == "started"

    deadline = time.time() + 5
    while scheduler.is_running(rule.id) and time.time() < deadline:
        time.sleep(0.02)

    reloaded = store.get_route_rule(rule.id)
    assert reloaded.status == "active"
    # The run this triggered computed a fresh schedule, replacing the stale one.
    assert reloaded.next_run_at is not None
    assert reloaded.next_run_at > before
    assert len(store.list_route_runs(rule_id=rule.id)) == 1


def test_start_rule_computes_fresh_schedule_when_stopped(store: ConfigStore) -> None:
    remote = store.add_remote(RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=1)).remotes[-1]
    rule = store.add_route_rule(
        RouteRule(name="X", source_remote_id=remote.id, status="stopped", interval_minutes=30)
    )
    assert rule.next_run_at is None

    before = datetime.now(timezone.utc)
    scheduler = RouterScheduler(store, WorklistSCP(store))
    scheduler.start_rule(rule.id)

    deadline = time.time() + 5
    while scheduler.is_running(rule.id) and time.time() < deadline:
        time.sleep(0.02)

    reloaded = store.get_route_rule(rule.id)
    assert reloaded.status == "active"
    assert reloaded.next_run_at is not None
    assert reloaded.next_run_at >= before + timedelta(minutes=29)


def test_run_rule_sends_extra_query_as_matching_keys(store: ConfigStore) -> None:
    """``extra_query`` (copied in from a loaded Dicomtag Analytics saved query)
    reaches the C-FIND identifier — a plain DICOM keyword via the public
    dictionary, and a private Vue/ELSCINT1 tag via its private block.
    """
    port = _free_port()
    sent: list[Dataset] = []

    def handle_find(event):
        sent.append(event.identifier)
        yield 0x0000, None

    scp = AE(ae_title="QR_SCP")
    scp.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
    server = scp.start_server(("127.0.0.1", port), block=False, evt_handlers=[(evt.EVT_C_FIND, handle_find)])
    try:
        time.sleep(0.05)
        remote = store.add_remote(RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)).remotes[-1]
        rule = store.add_route_rule(
            RouteRule(
                name="From saved query",
                source_remote_id=remote.id,
                date_scope="all",
                extra_query={"AccessionNumber": "ACC*", "TamarStudyStatus": "UNREAD"},
            )
        )
        scheduler = RouterScheduler(store, WorklistSCP(store))
        run = scheduler.run_rule(rule)
        assert run.ok, run.error
        assert len(sent) == 1
        identifier = sent[0]
        assert str(identifier.AccessionNumber) == "ACC*"
        block = identifier.private_block(0x07A1, "ELSCINT1")
        assert str(block[0x2A].value) == "UNREAD"
    finally:
        server.shutdown()


def test_run_now_reports_already_running(store: ConfigStore) -> None:
    remote = store.add_remote(RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=1)).remotes[-1]
    rule = store.add_route_rule(RouteRule(name="X", source_remote_id=remote.id))
    scheduler = RouterScheduler(store, WorklistSCP(store))

    event = scheduler._register(rule.id)
    assert event is not None
    try:
        assert scheduler.run_now(rule.id) == "already_running"
    finally:
        scheduler._unregister(rule.id)


def test_run_rule_writes_status_snapshot_with_counts_only(store: ConfigStore, tmp_path) -> None:
    import json

    port = _free_port()

    def handle_find(event):
        for uid, status in (("1.1", "UNREAD"), ("1.2", "UNREAD"), ("1.3", "INCOMPLETE")):
            ds = _study_ds(uid)
            block = ds.private_block(0x07A1, "ELSCINT1", create=True)
            block.add_new(0x2A, "CS", status)
            yield 0xFF00, ds
        yield 0x0000, None

    scp = AE(ae_title="QR_SCP")
    scp.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
    server = scp.start_server(("127.0.0.1", port), block=False, evt_handlers=[(evt.EVT_C_FIND, handle_find)])
    try:
        time.sleep(0.05)
        remote = store.add_remote(RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)).remotes[-1]
        out = tmp_path / "status"
        rule = store.add_route_rule(
            RouteRule(name="Open Exams", source_remote_id=remote.id, date_scope="all",
                      export_dir=str(out), status_key="TamarStudyStatus")
        )
        scheduler = RouterScheduler(store, WorklistSCP(store))
        now = datetime(2026, 3, 15, 12, 0, tzinfo=timezone.utc)
        first = scheduler.run_rule(rule, now=now)
        assert first.ok
        assert first.modality_counts == {"INCOMPLETE": {"CT": 1}, "UNREAD": {"CT": 2}}
        # Second run: studies are already "seen", the snapshot must still be complete.
        assert scheduler.run_rule(rule, now=now + timedelta(minutes=1)).ok
        raw = (out / "open-exams.status.json").read_text()
        data = json.loads(raw)
        assert data["ok"] is True and data["total"] == 3
        assert data["by_status"] == {"INCOMPLETE": 1, "UNREAD": 2}
        assert "DOE" not in raw and "1001" not in raw and "ACC1" not in raw
    finally:
        server.shutdown()


def test_failed_run_still_writes_status_snapshot(store: ConfigStore, tmp_path) -> None:
    import json

    remote = store.add_remote(RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=_free_port())).remotes[-1]
    out = tmp_path / "status"
    rule = store.add_route_rule(
        RouteRule(name="Down", source_remote_id=remote.id, date_scope="all",
                  export_dir=str(out), status_key="TamarStudyStatus")
    )
    run = RouterScheduler(store, WorklistSCP(store)).run_rule(rule)
    assert not run.ok
    data = json.loads((out / "down.status.json").read_text())
    assert data["ok"] is False and data["error"]


def test_query_summary_reports_applied_and_skipped_keys() -> None:
    from app.router_scheduler import query_summary

    rule = RouteRule(
        name="t", source_remote_id="r", date_scope="all", modality="CT",
        extra_query={"TamarStudyStatus": "UNREAD", "BogusKey": "x"},
    )
    sent, skipped = query_summary(rule)
    assert sent == {"ModalitiesInStudy": "CT", "TamarStudyStatus": "UNREAD"}
    assert skipped == ["BogusKey"]


def test_status_key_does_not_wipe_a_filter_on_the_same_key() -> None:
    from app.router_scheduler import _study_identifier

    rule = RouteRule(
        name="t", source_remote_id="r", date_scope="all",
        extra_query={"TamarStudyStatus": "Pending Final"}, status_key="TamarStudyStatus",
    )
    assert _study_identifier(rule)[0x07A1102A].value == "PENDING FINAL"
    # Without a filter on it, the status is still asked for (empty) so it comes back.
    bare = RouteRule(name="t", source_remote_id="r", date_scope="all", status_key="TamarStudyStatus")
    assert _study_identifier(bare)[0x07A1102A].value is None


def test_multivalued_modality_is_joined_and_no_status_key_means_no_status_counts(store: ConfigStore) -> None:
    port = _free_port()

    def handle_find(event):
        ds = _study_ds("1.9")
        ds.ModalitiesInStudy = ["DX", "SR"]
        yield 0xFF00, ds
        yield 0x0000, None

    scp = AE(ae_title="QR_SCP")
    scp.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
    server = scp.start_server(("127.0.0.1", port), block=False, evt_handlers=[(evt.EVT_C_FIND, handle_find)])
    try:
        time.sleep(0.05)
        remote = store.add_remote(RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)).remotes[-1]
        rule = store.add_route_rule(RouteRule(name="Plain", source_remote_id=remote.id, date_scope="all"))
        run = RouterScheduler(store, WorklistSCP(store)).run_rule(rule)
        assert run.ok and run.matches[0].modality == "DX, SR"
        assert run.status_counts == {}
        assert run.modality_counts == {"": {"DX+SR": 1}}
    finally:
        server.shutdown()


def test_run_rule_counts_studies_per_study_date_and_keeps_the_days(store: ConfigStore) -> None:
    port = _free_port()

    def handle_find(event):
        for uid, day, status in (("1.1", "20260310", "UNREAD"), ("1.2", "20260310", "UNREAD"), ("1.3", "20260311", "INCOMPLETE")):
            ds = _study_ds(uid)
            ds.StudyDate = day
            block = ds.private_block(0x07A1, "ELSCINT1", create=True)
            block.add_new(0x2A, "CS", status)
            yield 0xFF00, ds
        yield 0x0000, None

    scp = AE(ae_title="QR_SCP")
    scp.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
    server = scp.start_server(("127.0.0.1", port), block=False, evt_handlers=[(evt.EVT_C_FIND, handle_find)])
    try:
        time.sleep(0.05)
        remote = store.add_remote(RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)).remotes[-1]
        rule = store.add_route_rule(
            RouteRule(name="Open Exams", source_remote_id=remote.id, date_scope="all", status_key="TamarStudyStatus")
        )
        scheduler = RouterScheduler(store, WorklistSCP(store))
        run = scheduler.run_rule(rule, now=datetime(2026, 3, 11, 12, 0, tzinfo=timezone.utc))
        assert run.ok
        assert run.day_counts == {"2026-03-10": {"UNREAD": 2}, "2026-03-11": {"INCOMPLETE": 1}}
        assert store.route_daily(rule.id) == run.day_counts
        # Counts only: no patient fields in the daily file.
        raw = store.route_daily_path.read_text()
        assert "DOE" not in raw and "1001" not in raw and "ACC1" not in raw
    finally:
        server.shutdown()


# --- which of the matches were already in an earlier check ---------------------------------------------------


def _find_scp(studies: dict[str, list[str]]):
    """A PACS that answers Study level with these studies and Series level with their series."""

    def handle_find(event):
        if str(event.identifier.QueryRetrieveLevel) == "SERIES":
            for series_uid in studies.get(str(event.identifier.StudyInstanceUID), []):
                ds = Dataset()
                ds.QueryRetrieveLevel = "SERIES"
                ds.SeriesInstanceUID = series_uid
                ds.Modality = "CT"
                ds.SeriesDescription = "Axial"
                yield 0xFF00, ds
        else:
            for study_uid in list(studies):
                yield 0xFF00, _study_ds(study_uid)
        yield 0x0000, None

    port = _free_port()
    scp = AE(ae_title="QR_SCP")
    scp.add_supported_context(StudyRootQueryRetrieveInformationModelFind)
    server = scp.start_server(("127.0.0.1", port), block=False, evt_handlers=[(evt.EVT_C_FIND, handle_find)])
    time.sleep(0.05)
    return server, port


def test_a_study_level_rule_says_how_many_of_the_matches_were_in_an_earlier_check(store: ConfigStore) -> None:
    studies = {"1.2.3": []}
    server, port = _find_scp(studies)
    try:
        remote = store.add_remote(RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)).remotes[-1]
        rule = store.add_route_rule(RouteRule(name="Today", source_remote_id=remote.id, date_scope="all"))
        scheduler = RouterScheduler(store, WorklistSCP(store))
        first = scheduler.run_rule(rule)
        assert (first.matched_count, first.seen_count) == (1, 0)
        studies["1.2.4"] = []  # an exam arrives between two checks
        second = scheduler.run_rule(store.get_route_rule(rule.id))
        assert (second.matched_count, second.seen_count, second.new_count) == (2, 1, 1)
        third = scheduler.run_rule(store.get_route_rule(rule.id))
        assert (third.matched_count, third.seen_count, third.new_count) == (2, 2, 0)
        # The stored history carries the counts, so the dashboard can say it.
        assert [r.seen_count for r in store.list_route_runs(rule_id=rule.id)][:3] in ([2, 1, 0], [0, 1, 2])
    finally:
        server.shutdown()


def test_a_series_level_rule_does_not_handle_the_same_series_again(store: ConfigStore) -> None:
    studies = {"1.2.3": ["9.9.1", "9.9.2"]}
    server, port = _find_scp(studies)
    try:
        remote = store.add_remote(RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)).remotes[-1]
        rule = store.add_route_rule(RouteRule(name="Series", source_remote_id=remote.id, level="SERIES", date_scope="all"))
        scheduler = RouterScheduler(store, WorklistSCP(store))
        first = scheduler.run_rule(rule)
        assert (first.matched_count, first.seen_count, first.new_count) == (1, 0, 2)
        again = scheduler.run_rule(store.get_route_rule(rule.id))  # it used to take both series as new on every check
        assert (again.matched_count, again.seen_count, again.new_count) == (1, 1, 0) and not again.matches
        studies["1.2.3"].append("9.9.3")  # a series is added to an exam that was already seen
        grown = scheduler.run_rule(store.get_route_rule(rule.id))
        assert (grown.matched_count, grown.seen_count, grown.new_count) == (1, 0, 1)
        assert [m.series_instance_uid for m in grown.matches] == ["9.9.3"]
    finally:
        server.shutdown()


def test_the_status_counts_say_how_many_of_each_status_are_new(store: ConfigStore) -> None:
    from app.lite_status import tile_for_rule

    studies = {"1.2.3": []}
    server, port = _find_scp(studies)
    try:
        remote = store.add_remote(RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=port)).remotes[-1]
        rule = store.add_route_rule(RouteRule(name="Status", source_remote_id=remote.id, date_scope="all", status_key="StudyDescription"))
        scheduler = RouterScheduler(store, WorklistSCP(store))
        scheduler.run_rule(rule)
        studies["1.2.4"] = []
        run = scheduler.run_rule(store.get_route_rule(rule.id))
        assert run.status_counts == {"CT CHEST": 2} and run.new_status_counts == {"CT CHEST": 1}
        tile = tile_for_rule(store.get_route_rule(rule.id), run)
        assert (tile["total"], tile["seen"], tile["new"], tile["new_by_status"]) == (2, 1, 1, {"CT CHEST": 1})
        # An older history entry has no such counts: the tile says nothing about it instead of calling everything new.
        old = run.model_copy(update={"seen_count": None, "new_status_counts": {}})
        old_tile = tile_for_rule(store.get_route_rule(rule.id), old)
        assert old_tile["seen"] is None and old_tile["new"] is None
    finally:
        server.shutdown()


def test_single_file_export_accumulates_without_duplicates(tmp_path) -> None:
    import json

    from app.models import RouteMatch
    from app.router_scheduler import export_run_matches

    rule = RouteRule(name="Daily Report", source_remote_id="x", export_dir=str(tmp_path), export_mode="single")

    def run_with(*items):
        return RouteRun(rule_id=rule.id, matches=[
            RouteMatch(study_instance_uid=uid, status=status) for uid, status in items
        ])

    t1 = datetime(2026, 3, 15, 12, 0, tzinfo=timezone.utc)
    t2 = datetime(2026, 3, 16, 12, 0, tzinfo=timezone.utc)
    export_run_matches(rule, run_with(("1.1", "found"), ("1.2", "found")), t1)
    export_run_matches(rule, run_with(("1.2", "forwarded"), ("1.3", "found")), t2)

    assert [p.name for p in tmp_path.glob("*")] == ["daily-report.json"]
    payload = json.loads((tmp_path / "daily-report.json").read_text())
    assert payload["count"] == 3
    by_uid = {s["study_instance_uid"]: s for s in payload["studies"]}
    assert set(by_uid) == {"1.1", "1.2", "1.3"}
    assert by_uid["1.2"]["status"] == "forwarded"
    assert by_uid["1.2"]["first_seen"] == t1.isoformat()
    assert by_uid["1.2"]["last_seen"] == t2.isoformat()
    assert by_uid["1.1"]["last_seen"] == t1.isoformat()
    assert "patient_name" not in by_uid["1.1"]


def test_single_file_export_survives_a_damaged_file(tmp_path) -> None:
    import json

    from app.models import RouteMatch
    from app.router_scheduler import export_run_matches

    rule = RouteRule(name="R", source_remote_id="x", export_dir=str(tmp_path), export_mode="single")
    (tmp_path / "r.json").write_text("{not json")
    run = RouteRun(rule_id=rule.id, matches=[RouteMatch(study_instance_uid="1.1")])
    export_run_matches(rule, run, datetime(2026, 3, 15, tzinfo=timezone.utc))
    assert json.loads((tmp_path / "r.json").read_text())["count"] == 1
