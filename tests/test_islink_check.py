"""The IS Link test kit (docs/test-reports/islink_check.py): the messages it builds, and the report it writes.

It is run against a small MLLP listener here; what a real IS Link does with the messages is for a person to observe.
"""

from __future__ import annotations

import importlib.util
import socket
import sys
import threading
from pathlib import Path

import pytest

from app.hl7 import MLLP_END, msa_ack_code, msh_control_id, msh_field, obr_reason, obr_status, orc_order_control, unwrap_mllp

SCRIPT = Path(__file__).resolve().parents[1] / "docs" / "test-reports" / "islink_check.py"
spec = importlib.util.spec_from_file_location("islink_check", SCRIPT)
kit = importlib.util.module_from_spec(spec)
sys.modules["islink_check"] = kit  # dataclasses look their module up here
spec.loader.exec_module(kit)


def _ctx(**kw) -> "kit.Context":
    values = dict(host="127.0.0.1", port=1, mllp=True, sending_app="DICOMM", sending_facility="ARNPRO",
                  receiving_app="ISLINK", receiving_facility="VUE", accession="ISLT261215120000", base=kit.DEFAULT_BASE)
    values.update(kw)
    return kit.Context(**values)


def _step(step_id: str) -> "kit.Step":
    return next(s for s in kit.STEPS if s.id == step_id)


def _ack(message: str, code: str = "AA") -> str:
    return f"MSH|^~\\&|ISLINK|VUE|DICOMM|ARNPRO|20261215120001||ACK^O01|A1|P|2.3\rMSA|{code}|{msh_control_id(message)}"


class Listener:
    """An MLLP listener that records every message and answers AA (or the given code) as ISLINK."""

    def __init__(self, code: str = "AA") -> None:
        self.code = code
        self.messages: list[str] = []
        self.server = socket.socket()
        self.server.bind(("127.0.0.1", 0))
        self.server.listen(20)
        self.port = self.server.getsockname()[1]
        self.thread = threading.Thread(target=self._serve, daemon=True)
        self.thread.start()

    def _serve(self) -> None:
        while True:
            try:
                conn, _ = self.server.accept()
            except OSError:
                return
            with conn:
                data = bytearray()
                while MLLP_END not in data:
                    chunk = conn.recv(4096)
                    if not chunk:
                        break
                    data.extend(chunk)
                text = unwrap_mllp(bytes(data)).decode("latin-1")
                self.messages.append(text)
                conn.sendall(b"\x0b" + _ack(text, self.code).encode("latin-1") + MLLP_END)

    def close(self) -> None:
        self.server.close()


def test_control_ids_fit_the_hl7_limit_with_room_for_a_random_part() -> None:
    from app.hl7 import new_message_control_id

    one = new_message_control_id(timestamp="20260101120000")
    # 20 characters is the HL7 limit for MSH-10; 5 random hex digits keep two messages of one second apart
    assert len(one) == 20 and one.startswith("D20260101120000")


def test_every_step_sends_one_complete_order_with_its_own_control_id() -> None:
    ctx = _ctx()
    messages = [kit.build_message(ctx, step) for step in kit.STEPS]
    assert len({msh_control_id(m) for m in messages}) == len(messages)  # a resend is never taken for a duplicate
    for message in messages:
        assert msh_field(message, 3) == "DICOMM" and msh_field(message, 5) == "ISLINK" and msh_field(message, 6) == "VUE"
        assert msh_field(message, 9) == "ORM^O01"
        assert "ZZ^ISLINKTEST" in message and "ISLT261215120000" in message
        obr = next(seg for seg in message.split("\r") if seg.startswith("OBR")).split("|")
        assert obr[2] == obr[3] == "ISLT261215120000"
        assert obr[24] == "CT"  # the base message keeps its modality where OBR-24 is
        assert len(obr) == 32  # OBR-25 and OBR-31 exist, so an update carries the whole segment


def test_steps_change_only_what_they_test() -> None:
    ctx = _ctx()
    new = kit.build_message(ctx, _step("new-order"))
    assert orc_order_control(new) == "NW" and obr_reason(new)[1] == "Initial reason" and obr_status(new) == ""
    assert orc_order_control(kit.build_message(ctx, _step("sc-update"))) == "SC"
    assert orc_order_control(kit.build_message(ctx, _step("xo-change"))) == "XO"
    empty = kit.build_message(ctx, _step("sc-empty"))
    assert orc_order_control(empty) == "SC" and obr_reason(empty)[1] == ""
    assert obr_reason(kit.build_message(ctx, _step("reason-coded")))[1] == "ISLCODE^Coded reason"
    assert obr_reason(kit.build_message(ctx, _step("reason-text-only")))[1] == "^Text only reason"
    assert [obr_status(kit.build_message(ctx, _step(i))) for i in ("status-sc", "status-p", "status-f")] == ["SC", "P", "F"]
    assert orc_order_control(kit.build_message(ctx, _step("cancel"))) == "CA"
    assert kit.STEPS[-1].id == "cancel"  # the test order is always cancelled last


def test_a_run_against_a_listener_records_the_acks_and_the_observations() -> None:
    listener = Listener()
    try:
        def ask(prompt: str) -> str:
            if "Note" in prompt:
                return ""
            if "[a/i/e/n]" in prompt:
                return "i" if "Changed by XO" in prompt else "a"
            return "(0040,1002)"
        results = kit.run_steps(_ctx(port=listener.port), kit.STEPS, ask=ask, say=lambda _t: None)
    finally:
        listener.close()
    assert len(listener.messages) == len(kit.STEPS)
    assert all(r.sent and r.ack_code == "AA" and r.ack_from == "ISLINK" for r in results)
    assert [orc_order_control(m) for m in listener.messages][:5] == ["NW", "NW", "SC", "XO", "SC"]
    labels = {number: kit.verdict(results, ids)[0] for number, _t, ids in kit.ITEMS}
    assert labels == {"1": "Confirmed", "2": "Confirmed", "3": "Recorded", "4": "Recorded", "5": "Recorded"}


def test_an_answer_that_differs_from_the_specification_is_reported_as_different() -> None:
    listener = Listener()
    try:
        ask = lambda prompt: "a" if "[a/i/e/n]" in prompt else ""  # XO applied too: not what the spec says
        results = kit.run_steps(_ctx(port=listener.port), [_step("sc-update"), _step("xo-change")], ask=ask, say=lambda _t: None)
    finally:
        listener.close()
    label, detail = kit.verdict(results, ["sc-update", "xo-change"])
    assert label == "Different" and "xo-change" in detail


def test_no_prompt_run_leaves_everything_open_and_the_report_says_so(tmp_path) -> None:
    listener = Listener()
    out = tmp_path / "report.md"
    try:
        code = kit.main(["--host", "127.0.0.1", "--port", str(listener.port), "--no-prompt", "--yes-test-system",
                         "--accession", "ISLT1234", "--out", str(out)])
    finally:
        listener.close()
    assert code == 0  # every message was ACKed with AA
    report = out.read_text(encoding="utf-8")
    assert "<host>" in report and "127.0.0.1" not in report  # the host is masked unless asked for
    assert report.count("| **Open** |") == 5 and "ZZ^ISLINKTEST" in report and "ISLT1234" in report
    assert "```" in report and "ORC|CA|" in report


def test_a_rejecting_listener_gives_a_failing_exit_code(tmp_path) -> None:
    listener = Listener(code="AR")
    try:
        code = kit.main(["--host", "127.0.0.1", "--port", str(listener.port), "--no-prompt", "--yes-test-system",
                         "--only", "new-order", "--out", str(tmp_path / "r.md")])
    finally:
        listener.close()
    assert code == 1


def test_dry_run_sends_nothing_and_the_test_system_question_must_be_answered(tmp_path, capsys) -> None:
    out = tmp_path / "dry.md"
    assert kit.main(["--host", "192.0.2.1", "--dry-run", "--out", str(out)]) == 0
    assert out.is_file() and "ORC|NW|" in capsys.readouterr().out
    unconfirmed = kit.main(["--host", "192.0.2.1", "--out", str(tmp_path / "x.md")], ask=lambda _p: "yes")
    assert unconfirmed == 2 and not (tmp_path / "x.md").exists()


def test_unknown_step_and_bad_accession_are_refused(tmp_path) -> None:
    assert kit.main(["--host", "x", "--dry-run", "--only", "nope", "--out", str(tmp_path / "a.md")]) == 2
    assert kit.main(["--host", "x", "--dry-run", "--accession", "no spaces!", "--out", str(tmp_path / "b.md")]) == 2


def test_the_unreachable_listener_is_reported_not_raised(tmp_path) -> None:
    free = socket.socket()
    free.bind(("127.0.0.1", 0))
    port = free.getsockname()[1]
    free.close()  # nothing listens here now
    code = kit.main(["--host", "127.0.0.1", "--port", str(port), "--no-prompt", "--yes-test-system", "--only", "new-order",
                     "--timeout", "1", "--out", str(tmp_path / "r.md")])
    assert code == 1
    assert "not sent" in (tmp_path / "r.md").read_text(encoding="utf-8")
