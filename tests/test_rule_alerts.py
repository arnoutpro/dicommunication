import json
from datetime import datetime, timedelta, timezone

from app.health_monitor import HealthFiles, HealthSettings, is_teams_webhook, webhook_payload
from app.models import RouteRule
from app.rule_alerts import check_rule

T0 = datetime(2026, 12, 21, 8, 0, tzinfo=timezone.utc)


def _rule(**kw):
    return RouteRule(name="Pending final", source_remote_id="x", status_key="TamarStudyStatus", alert_status="PENDING FINAL", alert_after_minutes=60, **kw)


def _study(uid, status="PENDING FINAL"):
    return {"study_instance_uid": uid, "status": status}


class _Sink:
    def __init__(self):
        self.sent = []


def test_teams_gets_an_adaptive_card_and_others_get_text():
    teams = "https://prod-12.westeurope.logic.azure.com:443/workflows/abc/triggers/manual/paths/invoke?sig=x"
    assert is_teams_webhook(teams)
    assert is_teams_webhook("https://contoso.webhook.office.com/webhookb2/abc")
    assert not is_teams_webhook("https://hooks.slack.com/services/T/B/x")
    card = webhook_payload(teams, "hello")
    assert card["type"] == "message" and card["attachments"][0]["content"]["body"][0]["text"] == "hello"
    assert webhook_payload("https://hooks.slack.com/x", "hello", rule="r")["text"] == "hello"


def test_exam_is_reported_once_after_the_set_time(tmp_path, monkeypatch):
    sent = []
    monkeypatch.setattr("app.rule_alerts.send_webhook", lambda settings, text, **f: sent.append(text) or "")
    HealthFiles(tmp_path).save_settings(HealthSettings(webhook_url="http://127.0.0.1:1/hook"))
    rule = _rule()
    studies = [_study("1.2.3"), _study("1.2.4", "FINAL")]
    check_rule(rule, studies, T0, tmp_path)
    check_rule(rule, studies, T0 + timedelta(minutes=30), tmp_path)
    assert sent == []  # not stuck long enough
    check_rule(rule, studies, T0 + timedelta(minutes=65), tmp_path)
    assert len(sent) == 1 and "1 exam is stuck in PENDING FINAL" in sent[0] and "1.2.3" not in sent[0]
    check_rule(rule, studies, T0 + timedelta(minutes=80), tmp_path)
    assert len(sent) == 1  # once per exam
    check_rule(rule, studies + [_study("1.2.5")], T0 + timedelta(minutes=85), tmp_path)
    assert len(sent) == 1  # the new one is not stuck yet
    check_rule(rule, studies + [_study("1.2.5")], T0 + timedelta(minutes=150), tmp_path)
    assert len(sent) == 2 and "2 exams are stuck" in sent[1]


def test_an_exam_that_leaves_the_status_starts_again_and_state_holds_no_uid(tmp_path, monkeypatch):
    sent = []
    monkeypatch.setattr("app.rule_alerts.send_webhook", lambda settings, text, **f: sent.append(text) or "")
    HealthFiles(tmp_path).save_settings(HealthSettings(webhook_url="http://127.0.0.1:1/hook"))
    rule = _rule()
    check_rule(rule, [_study("1.2.3")], T0, tmp_path)
    check_rule(rule, [_study("1.2.3", "FINAL")], T0 + timedelta(minutes=50), tmp_path)
    check_rule(rule, [_study("1.2.3")], T0 + timedelta(minutes=70), tmp_path)
    check_rule(rule, [_study("1.2.3")], T0 + timedelta(minutes=100), tmp_path)
    assert sent == []
    assert "1.2.3" not in (tmp_path / "route_alerts.json").read_text()


def test_a_failed_webhook_is_retried_at_the_next_check(tmp_path, monkeypatch):
    results = iter(["HTTP 400", ""])
    sent = []
    monkeypatch.setattr("app.rule_alerts.send_webhook", lambda settings, text, **f: sent.append(text) or next(results))
    HealthFiles(tmp_path).save_settings(HealthSettings(webhook_url="http://127.0.0.1:1/hook"))
    rule = _rule()
    check_rule(rule, [_study("1.2.3")], T0, tmp_path)
    assert check_rule(rule, [_study("1.2.3")], T0 + timedelta(minutes=61), tmp_path) == "HTTP 400"
    assert check_rule(rule, [_study("1.2.3")], T0 + timedelta(minutes=76), tmp_path) == ""
    assert len(sent) == 2


def test_no_alert_without_a_status_key_or_alert_status(tmp_path):
    assert check_rule(RouteRule(name="r", source_remote_id="x"), [_study("1")], T0, tmp_path) == ""
