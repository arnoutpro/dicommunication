"""What the dashboard draws: node status, the response-time chart, uptime strips and the status donut.

Everything is computed here as plain numbers and the template turns them into inline SVG, so there is no chart library
and nothing to load. The history comes from Node health (``health.json``); without it the dashboard falls back to the
last C-ECHO of the C-ECHO board.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

from app.health_monitor import NodeHealth
from app.models import RemoteNode

WINDOW = timedelta(hours=24)
MIN_SPAN = timedelta(hours=1)
CHART_W, CHART_H = 760, 230
PAD_L, PAD_R, PAD_T, PAD_B = 48, 12, 12, 28
STRIP_CELLS = 48
PALETTE = 6  # the CSS has --chart-1 to --chart-6
NICE = (10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 30000, 60000)
DONUT_R = 52


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def nice_ceiling(value: float) -> float:
    """The next round number above ``value``, so the chart's top line reads cleanly."""
    for step in NICE:
        if value <= step:
            return float(step)
    return float(math.ceil(value / 10000.0) * 10000)


@dataclass
class NodeRow:
    remote: RemoteNode
    state: str  # up | down | unknown | off
    source: str  # health | echo | none
    failing: bool = False  # still up, but the latest checks failed
    uptime: float | None = None
    average_ms: float | None = None
    last_ms: float | None = None
    last_checked: datetime | None = None
    since: datetime | None = None
    message: str = ""
    strip: list[str] = field(default_factory=list)
    color: int = 1


def _strip(health: NodeHealth | None) -> list[str]:
    cells = ["ok" if check.ok else "fail" for check in (health.history if health else [])][-STRIP_CELLS:]
    return ["none"] * (STRIP_CELLS - len(cells)) + cells


def node_rows(pairs: list[tuple[RemoteNode, NodeHealth | None]], echo_rows: list[Any], monitoring_on: bool, now: datetime) -> list[NodeRow]:
    echo_by_id = {row.remote.id: row for row in echo_rows}
    rows: list[NodeRow] = []
    for index, (remote, health) in enumerate(pairs):
        echo = echo_by_id.get(remote.id)
        known = health is not None and health.status in ("up", "down")
        if known:
            state, source = health.status, "health"
        elif monitoring_on and not remote.health_check:
            state, source = "off", "none"
        elif echo is not None and echo.status in ("pass", "fail"):
            state, source = ("up" if echo.status == "pass" else "down"), "echo"
        else:
            state, source = "unknown", "none"
        window = [c for c in (health.history if health else []) if _aware(c.t) >= now - WINDOW]
        answered = [c.ms for c in window if c.ok]
        row = NodeRow(
            remote=remote, state=state, source=source, strip=_strip(health), color=index % PALETTE + 1,
            failing=bool(health and state == "up" and health.consecutive_failures > 0),
            uptime=round(100.0 * sum(1 for c in window if c.ok) / len(window), 1) if window else None,
            average_ms=round(sum(answered) / len(answered), 1) if answered else None,
        )
        if health is not None:
            row.last_checked, row.since, row.message = health.last_checked, health.last_change, health.last_message
            if health.history and health.history[-1].ok:
                row.last_ms = health.history[-1].ms
        if source == "echo" and echo is not None and echo.result is not None:
            row.last_checked = echo.result.started_at
        rows.append(row)
    return rows


def donut(rows: list[NodeRow]) -> dict[str, Any]:
    """The status ring: one arc per state, longest first drawn from the top."""
    order = (("up", "Up"), ("down", "Down"), ("unknown", "Not checked"), ("off", "Left out"))
    counts = {key: sum(1 for row in rows if row.state == key) for key, _ in order}
    total = len(rows)
    circumference = 2 * math.pi * DONUT_R
    segments, offset = [], 0.0
    for key, label in order:
        length = circumference * counts[key] / total if total else 0.0
        if counts[key]:
            segments.append({
                "state": key, "label": label, "count": counts[key], "dash": round(length, 2),
                "gap": round(circumference - length, 2), "offset": round(-offset, 2),
            })
        offset += length
    legend = [{"state": key, "label": label, "count": counts[key]} for key, label in order if counts[key] or key in ("up", "down")]
    return {"total": total, "segments": segments, "legend": legend, "radius": DONUT_R, "counts": counts}


BUCKETS = 96  # points per line: a day in quarter-hours


def _buckets(checks: list[Any], start: datetime, seconds: float) -> list[tuple[datetime, float | None]]:
    """Checks averaged into equal time slots: (middle of the slot, mean answer time), or None when every check in
    the slot got no answer. A day of five-minute checks would be a comb of spikes; this shows the trend."""
    slots: dict[int, list[Any]] = {}
    for check in checks:
        slots.setdefault(int((_aware(check.t) - start).total_seconds() // seconds), []).append(check)
    points = []
    for index in sorted(slots):
        answered = [c.ms for c in slots[index] if c.ok]
        points.append((start + timedelta(seconds=(index + 0.5) * seconds), sum(answered) / len(answered) if answered else None))
    return points


def response_chart(rows: list[NodeRow], pairs: list[tuple[RemoteNode, NodeHealth | None]], now: datetime) -> dict[str, Any] | None:
    """Lines of answer time per node over the last 24 hours, or None when there is no history yet."""
    history = {remote.id: [c for c in (health.history if health else []) if _aware(c.t) >= now - WINDOW] for remote, health in pairs}
    if not any(history.values()):
        return None
    first = min(_aware(c.t) for checks in history.values() for c in checks)
    start = min(first, now - MIN_SPAN)
    span = (now - start).total_seconds() or 1.0
    plot_w, plot_h = CHART_W - PAD_L - PAD_R, CHART_H - PAD_T - PAD_B
    bucket = max(span / BUCKETS, 300.0)
    drawn = {rid: _buckets(checks, start, bucket) for rid, checks in history.items()}
    means = [ms for points in drawn.values() for _t, ms in points if ms is not None]
    top = nice_ceiling(max(means) if means else 10.0)

    def x_of(moment: datetime) -> float:
        return PAD_L + plot_w * (_aware(moment) - start).total_seconds() / span

    def y_of(ms: float) -> float:
        return PAD_T + plot_h * (1 - min(ms, top) / top)

    series, fails = [], []
    for row in rows:
        points = drawn.get(row.remote.id, [])
        if not points:
            continue
        parts, drawing, last = [], False, None
        for moment, ms in points:
            x = round(x_of(moment), 1)
            if ms is not None:
                parts.append(f"{'L' if drawing else 'M'}{x},{round(y_of(ms), 1)}")
                drawing, last = True, (x, round(y_of(ms), 1))
            else:
                drawing = False
                fails.append({"x": x, "y": round(PAD_T + plot_h, 1), "name": row.remote.name})
        series.append({
            "name": row.remote.name, "color": row.color, "path": " ".join(parts), "single": len(parts) == 1,
            "x": last[0] if last else 0, "y": last[1] if last else 0,
        })
    y_ticks = [{"y": round(PAD_T + plot_h * (1 - fraction), 1), "label": f"{round(top * fraction):g} ms"} for fraction in (0, 0.5, 1)]
    x_ticks = []
    for step in range(5):
        moment = start + (now - start) * step / 4
        x_ticks.append({"x": round(x_of(moment), 1), "label": "now" if step == 4 else moment.strftime("%H:%M")})
    return {
        "width": CHART_W, "height": CHART_H, "left": PAD_L, "right": CHART_W - PAD_R, "bottom": round(PAD_T + plot_h, 1),
        "series": series, "fails": fails, "y_ticks": y_ticks, "x_ticks": x_ticks,
        "hours": round(span / 3600, 1),
    }


COUNT_NICE = (5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000)


def exam_chart(days: list[tuple[str, dict[str, int]]]) -> dict[str, Any] | None:
    """Stacked bars of exams per day, one colour per modality (the five busiest, the rest as "Other").

    ``days`` is (ISO day, {modality: count}) oldest first. None when nothing has been counted in the whole range."""
    totals: dict[str, int] = {}
    for _day, counts in days:
        for modality, number in counts.items():
            totals[modality] = totals.get(modality, 0) + number
    if not totals:
        return None
    ranked = sorted(totals, key=lambda name: (-totals[name], name))
    shown = ranked[: PALETTE - 1] if len(ranked) > PALETTE else ranked
    names = shown + (["Other"] if len(ranked) > len(shown) else [])
    color = {name: index + 1 for index, name in enumerate(names)}
    plot_w, plot_h = CHART_W - PAD_L - PAD_R, CHART_H - PAD_T - PAD_B
    day_totals = [sum(counts.values()) for _day, counts in days]
    top = next((float(step) for step in COUNT_NICE if max(day_totals) <= step), float(math.ceil(max(day_totals) / 10000) * 10000))
    slot = plot_w / len(days)
    width = max(slot * 0.72, 1.0)
    bars = []
    for index, (day, counts) in enumerate(days):
        merged = {name: counts.get(name, 0) for name in shown}
        if "Other" in names:
            merged["Other"] = sum(number for name, number in counts.items() if name not in shown)
        floor, segments = PAD_T + plot_h, []
        for name in names:
            number = merged.get(name, 0)
            if not number:
                continue
            height = plot_h * number / top
            floor -= height
            segments.append({"y": round(floor, 1), "h": round(height, 1), "color": color[name], "title": f"{day} · {name}: {number}"})
        bars.append({"x": round(PAD_L + slot * index + (slot - width) / 2, 1), "w": round(width, 1), "segments": segments, "day": day, "total": sum(merged.values())})
    y_ticks = [{"y": round(PAD_T + plot_h * (1 - fraction), 1), "label": f"{round(top * fraction):g}"} for fraction in (0, 0.5, 1)]
    last = len(days) - 1
    x_ticks = []
    for index in sorted({0, last // 2, last}):
        day = days[index][0]
        x_ticks.append({"x": round(PAD_L + slot * (index + 0.5), 1), "label": day[5:], "anchor": "start" if index == 0 and last else ("end" if index == last and last else "middle")})
    return {
        "width": CHART_W, "height": CHART_H, "left": PAD_L, "right": CHART_W - PAD_R, "bottom": round(PAD_T + plot_h, 1),
        "bars": bars, "y_ticks": y_ticks, "x_ticks": x_ticks, "days": len(days),
        "legend": [{"name": name, "color": color[name], "total": (totals.get(name) if name != "Other" else sum(totals[n] for n in ranked if n not in shown))} for name in names],
        "total": sum(totals.values()),
    }


def build_dashboard(request: Any, echo_board: Any, now: datetime | None = None) -> dict[str, Any]:
    """Everything the dashboard template needs, from the running app."""
    now = now or datetime.now(timezone.utc)
    monitor = request.app.state.health_monitor
    settings = monitor.files.load_settings()
    pairs = monitor.snapshot()
    rows = node_rows(pairs, echo_board.rows, settings.enabled, now)
    ring = donut(rows)
    counts = ring["counts"]
    scheduler = getattr(request.app.state, "router_scheduler", None)
    rules = request.app.state.store.list_route_rules()
    running = sum(1 for rule in rules if scheduler is not None and scheduler.is_running(rule.id))
    if counts["down"]:
        tone = "fail"
    elif counts["unknown"] or not rows:
        tone = "neutral"
    else:
        tone = "ok"
    history = getattr(request.app.state, "modality_history", None)
    exam_settings = history.files.load_settings() if history is not None else None
    exams = exam_chart(history.counts(exam_settings.days_shown, now.astimezone().date())) if exam_settings and exam_settings.enabled else None
    return {
        "exam_settings": exam_settings,
        "exams": exams,
        "rows": rows,
        "donut": ring,
        "chart": response_chart(rows, pairs, now),
        "monitoring": settings,
        "monitor_running": monitor.running,
        "next_due": monitor.next_due,
        "nodes_tone": tone,
        "failing": [row for row in rows if row.state == "down"],
        "router": {
            "total": len(rules), "running": running,
            "paused": sum(1 for rule in rules if rule.status == "paused"),
            "stopped": sum(1 for rule in rules if rule.status == "stopped"),
        },
    }
