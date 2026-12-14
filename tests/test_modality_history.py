from __future__ import annotations

import threading
from datetime import date, datetime, timezone

from pydicom.dataset import Dataset

from app.dashboard import exam_chart
from app.models import LocalAE, RemoteNode, SavedQuery
from app.modality_history import (
    ModalityHistory,
    ModalityHistorySettings,
    ModalityHistoryState,
    date_filter,
    iso_day,
    modalities_of,
    practice_code,
    run_once,
    study_identifier,
)

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)


def _study(uid: str, modalities: str, day: str = "20261214") -> Dataset:
    ds = Dataset()
    ds.StudyInstanceUID = uid
    ds.StudyDate = day
    ds.ModalitiesInStudy = modalities.split("\\") if "\\" in modalities else modalities
    return ds


def _query(**kw) -> SavedQuery:
    base = dict(name="Daily modality count", remote_id="r", level="STUDY", date_preset="today",
                include=["StudyDate", "AccessionNumber", "ModalitiesInStudy", "StudyInstanceUID"], values={"StudyDate": "20200101"})
    base.update(kw)
    return SavedQuery(**base)


def _run(studies, codes, settings=None, state=None, **kw):
    settings = settings or ModalityHistorySettings(enabled=True, query_id="q")
    state = state or ModalityHistoryState()
    fetched: list[str] = []

    def find(_local, _remote, _identifier):
        return True, studies, ""

    def fetch(_local, _remote, uid, _skip, _ready):
        fetched.append(uid)
        value = codes[uid]
        return (None, "boom") if value is None else (value, "")

    message = run_once(
        settings, state, _query(), LocalAE(), RemoteNode(name="x", ae_title="X", host="h", port=1),
        find=find, fetch=fetch, move_ready=True, now=NOW, pause=lambda _s: None, **kw,
    )
    return state, fetched, message


def test_practice_code_is_read_from_the_private_block_and_trimmed() -> None:
    ds = Dataset()
    ds.add_new((0x07A3, 0x0010), "LO", "ELSCINT1")
    ds.add_new((0x07A3, 0x105C), "ST", "24_03 ")
    assert practice_code(ds) == "24_03"
    assert practice_code(Dataset()) == ""


def test_modalities_drop_reports_and_split_on_backslash() -> None:
    assert modalities_of("CT\\SR", ["SR", "PR", "KO"]) == ["CT"]
    assert modalities_of("DX", ["SR"]) == ["DX"]
    assert modalities_of("SR\\PR", ["SR", "PR"]) == []
    assert modalities_of("CT\\MR", []) == ["CT", "MR"]


def test_the_date_preset_is_recomputed_for_today() -> None:
    today = date(2026, 12, 14)
    assert date_filter(_query(date_preset="today"), today) == "20261214"
    assert date_filter(_query(date_preset="yesterday"), today) == "20261213"
    assert date_filter(_query(date_preset="7"), today) == "20261208-20261214"
    assert date_filter(_query(date_preset=""), today) == "20200101"
    assert iso_day("20261214") == "2026-12-14" and iso_day("") == ""


def test_the_study_query_always_asks_for_uid_date_and_modalities() -> None:
    identifier = study_identifier(_query(include=["AccessionNumber"]), date(2026, 12, 14))
    assert identifier.QueryRetrieveLevel == "STUDY"
    assert identifier.StudyDate == "20261214"
    for keyword in ("StudyInstanceUID", "ModalitiesInStudy", "AccessionNumber"):
        assert keyword in identifier


def test_only_the_wanted_code_is_counted_once_per_modality() -> None:
    studies = [_study("1", "CT\\SR"), _study("2", "DX"), _study("3", "MR\\CT"), _study("4", "DX")]
    state, fetched, message = _run(studies, {"1": "24_01", "2": "24_01", "3": "24_01", "4": "24_03"})
    assert state.days == {"2026-12-14": {"CT": 2, "DX": 1, "MR": 1}}
    assert fetched == ["1", "2", "3", "4"]
    assert "3 with code 24_01" in message


def test_a_study_is_looked_up_only_once() -> None:
    studies = [_study("1", "CT")]
    state, fetched, _ = _run(studies, {"1": "24_01"})
    state, fetched, _ = _run(studies, {"1": "24_01"}, state=state)
    assert fetched == []
    assert state.days["2026-12-14"] == {"CT": 1}


def test_the_code_comparison_ignores_case_and_a_study_of_only_reports_is_not_an_exam() -> None:
    state, _, _ = _run([_study("1", "SR"), _study("2", "CT")], {"1": "24_01", "2": "24_01 "}, ModalityHistorySettings(practice_code="24_01"))
    assert state.days == {"2026-12-14": {"CT": 1}}


def test_a_study_that_cannot_be_read_is_retried_and_finally_given_up() -> None:
    studies = [_study("1", "CT")]
    state = ModalityHistoryState()
    for _ in range(7):
        state, fetched, _ = _run(studies, {"1": None}, state=state)
    assert state.days == {} and "1" not in state.seen
    assert state.failed["1"] == 5  # stops being tried after five passes


def test_the_per_pass_limit_leaves_the_rest_for_next_time() -> None:
    studies = [_study(str(n), "CT") for n in range(5)]
    settings = ModalityHistorySettings(max_per_run=2)
    state, fetched, message = _run(studies, {str(n): "24_01" for n in range(5)}, settings)
    assert len(fetched) == 2 and "3 left for the next run" in message
    state, fetched, _ = _run(studies, {str(n): "24_01" for n in range(5)}, settings, state)
    assert len(fetched) == 2 and state.days["2026-12-14"]["CT"] == 4


def test_a_stop_request_ends_the_pass_early() -> None:
    stop = threading.Event()
    stop.set()
    state, fetched, _ = _run([_study("1", "CT")], {"1": "24_01"}, stop=stop)
    assert fetched == []


def test_the_chart_stacks_the_busiest_modalities_and_groups_the_rest() -> None:
    days = [("2026-12-13", {"CT": 4, "DX": 10}), ("2026-12-14", {"CT": 2, "A": 1, "B": 1, "C": 1, "D": 1, "E": 1})]
    chart = exam_chart(days)
    assert [item["name"] for item in chart["legend"]] == ["DX", "CT", "A", "B", "C", "Other"]
    assert chart["total"] == 21 and len(chart["bars"]) == 2
    assert exam_chart([("2026-12-14", {})]) is None


def test_settings_page_saves_and_the_dashboard_shows_the_tile(client, store, remote) -> None:
    assert "Exams per day is off" in client.get("/").text
    query = store.save_query(_query(remote_id=remote.id))
    page = client.get("/config/modality-history")
    assert page.status_code == 200 and "Daily modality count" in page.text
    refused = client.post("/config/modality-history", data={"enabled": "on", "query_id": ""}, follow_redirects=False)
    assert refused.status_code == 400
    saved = client.post(
        "/config/modality-history",
        data={"enabled": "on", "query_id": query.id, "practice_code": "24_01", "interval_minutes": "60",
              "max_per_run": "50", "ignore_modalities": "sr, pr", "days_shown": "14"},
        follow_redirects=False,
    )
    assert saved.status_code == 303
    settings = client.app.state.modality_history.files.load_settings()
    assert settings.enabled and settings.query_id == query.id and settings.ignore_modalities == ["PR", "SR"]
    assert "No exams counted yet" in client.get("/").text


def test_a_pass_with_nothing_picked_records_the_reason(store, remote) -> None:
    history = ModalityHistory(store, storage_scp=None)
    history.files.save_settings(ModalityHistorySettings(enabled=True))
    assert "Pick a saved query" in history.run(NOW)
    state = history.files.load_state()
    assert not state.last_ok and state.last_run == NOW


def test_a_whole_pass_against_a_pacs_reads_the_code_from_one_image(tmp_path) -> None:
    """Study C-FIND, series and image C-FIND, one C-MOVE of one image, then the count (real associations)."""
    from fastapi.testclient import TestClient

    from app.main import create_app
    from app.store import ConfigStore
    from test_pixel_redact import _free_port, _make_instance, _start_browsable_scp

    study, series, sop = "1.2.826.0.1.3680043.8.498.91", "1.2.826.0.1.3680043.8.498.92", "1.2.826.0.1.3680043.8.498.93"
    instance = _make_instance(study, series, sop)
    instance.add_new((0x07A3, 0x0010), "LO", "ELSCINT1")
    instance.add_new((0x07A3, 0x105C), "ST", "24_01 ")
    find_port, local_port = _free_port(), _free_port()
    server, _received = _start_browsable_scp(find_port, local_port, study, instance)
    try:
        store = ConfigStore(tmp_path / "config")
        store.save_local(LocalAE(ae_title="DICOMM", host="127.0.0.1", port=local_port, storage_scp_enabled=True))
        remote = RemoteNode(name="pacs", ae_title="QR_SCP", host="127.0.0.1", port=find_port, retrieve_method="c-move")
        store.add_remote(remote)
        query = store.save_query(_query(remote_id=remote.id, date_preset="", values={"StudyDate": "20260101"}))
        with TestClient(create_app(store)) as client:
            history = client.app.state.modality_history
            history.files.save_settings(ModalityHistorySettings(enabled=True, query_id=query.id, pause_ms=0))
            message = history.run(NOW)
            state = history.files.load_state()
            assert state.last_ok, message
            assert state.days == {"2026-01-01": {"US": 1}}
            history.run(NOW)  # the study is not fetched again
            assert history.files.load_state().days == {"2026-01-01": {"US": 1}}
    finally:
        server.shutdown()
