"""The dashboard: node rows, the answer-time chart, the status ring and the page itself."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.dashboard import STRIP_CELLS, donut, nice_ceiling, node_rows, response_chart
from app.health_monitor import Check, HealthSettings, NodeHealth
from app.models import RemoteNode

NOW = datetime(2026, 6, 1, 12, 0, tzinfo=timezone.utc)


def _node(name: str, ae: str = "NODE") -> RemoteNode:
    return RemoteNode(name=name, ae_title=ae, host="127.0.0.1", port=11112)


def _health(oks: list[bool], status: str = "up", ms: float = 20.0) -> NodeHealth:
    history = [Check(t=NOW - timedelta(minutes=5 * (len(oks) - i)), ok=ok, ms=ms) for i, ok in enumerate(oks)]
    return NodeHealth(status=status, consecutive_failures=0 if oks and oks[-1] else 2, last_checked=history[-1].t, history=history)


def test_nice_ceiling_rounds_up_to_a_readable_number() -> None:
    assert nice_ceiling(7) == 10 and nice_ceiling(26) == 50 and nice_ceiling(101) == 200
    assert nice_ceiling(75000) == 80000


def test_rows_prefer_node_health_then_fall_back_to_the_echo_board() -> None:
    a, b, c = _node("A"), _node("B"), _node("C")
    rows = node_rows(
        [(a, _health([True, True])), (b, None), (c, _health([True, False], status="down"))],
        [type("R", (), {"remote": b, "status": "pass", "result": None})()],
        True,
        NOW,
    )
    assert [r.state for r in rows] == ["up", "up", "down"]
    assert [r.source for r in rows] == ["health", "echo", "health"]
    assert rows[0].uptime == 100.0 and rows[2].uptime == 50.0
    assert len(rows[0].strip) == STRIP_CELLS and rows[0].strip[-1] == "ok" and rows[0].strip[0] == "none"


def test_a_node_left_out_of_the_checks_is_not_called_unchecked() -> None:
    node = RemoteNode(name="Quiet", ae_title="Q", host="127.0.0.1", port=1, health_check=False)
    rows = node_rows([(node, None)], [], True, NOW)
    assert rows[0].state == "off"
    assert node_rows([(node, None)], [], False, NOW)[0].state == "unknown"


def test_donut_arcs_add_up_to_the_whole_ring() -> None:
    nodes = [_node(str(i)) for i in range(4)]
    rows = node_rows(
        [(nodes[0], _health([True])), (nodes[1], _health([True])), (nodes[2], _health([False], status="down")), (nodes[3], None)],
        [], True, NOW,
    )
    ring = donut(rows)
    assert ring["total"] == 4 and ring["counts"] == {"up": 2, "down": 1, "unknown": 1, "off": 0}
    assert round(sum(s["dash"] for s in ring["segments"]), 1) == round(2 * 3.141592653589793 * ring["radius"], 1)
    assert donut([])["segments"] == []


def test_chart_is_none_without_history_and_marks_failed_checks() -> None:
    a, b = _node("A"), _node("B")
    pairs = [(a, _health([True] * 20, ms=30)), (b, _health([True] * 10 + [False] * 4, status="down"))]
    rows = node_rows(pairs, [], True, NOW)
    chart = response_chart(rows, pairs, NOW)
    assert chart and len(chart["series"]) == 2 and chart["fails"]
    assert chart["y_ticks"][-1]["label"] == "50 ms"  # top line is a round number above the slowest answer
    assert all(0 <= f["x"] <= chart["right"] for f in chart["fails"])
    assert response_chart(rows, [(a, None), (b, NodeHealth())], NOW) is None


def test_old_checks_fall_out_of_the_day_window() -> None:
    node = _node("A")
    old = NodeHealth(status="up", history=[Check(t=NOW - timedelta(hours=30), ok=True, ms=5)])
    rows = node_rows([(node, old)], [], True, NOW)
    assert rows[0].uptime is None
    assert response_chart(rows, [(node, old)], NOW) is None


def test_dashboard_page_with_no_nodes_invites_adding_one(client) -> None:
    html = client.get("/", headers={"host": "localhost"}).text
    assert "No remote nodes yet" in html and "Node health is off" in html and "Answer time" in html


def test_dashboard_page_draws_chart_ring_and_node_table(app, store, remote) -> None:
    from fastapi.testclient import TestClient

    monitor = app.state.health_monitor
    monitor.files.save_settings(HealthSettings(enabled=True))
    now = datetime.now(timezone.utc)
    history = [Check(t=now - timedelta(minutes=5 * (40 - i)), ok=i < 36, ms=12.0 + i) for i in range(40)]
    monitor.files.save_state({remote.id: NodeHealth(status="down", consecutive_failures=4, last_checked=history[-1].t, last_message="No answer", history=history)})
    with TestClient(app, base_url="http://localhost") as client:
        html = client.get("/").text
    assert 'class="dash-chart"' in html and 'class="dash-donut"' in html
    assert "<strong>Local test SCP</strong>" in html and "No answer" in html
    assert "1 not answering" in html and "Network PING Local test SCP" in html
