#!/usr/bin/env python3
"""Send a fixed series of HL7 order messages to a Philips IS Link listener, and write a test report.

Run it from the repository root with the project's virtual environment, against an IS Link
**test or acceptance** instance (never production):

    .venv/bin/python docs/test-reports/islink_check.py --host islink-test.example --port 10010 \\
        --sending-app DICOMM --sending-facility ARNPRO --receiving-app ISLINK --receiving-facility VUE

What it does: it sends one synthetic order (patient ``ZZ^ISLINKTEST``, a fresh accession number) and then
changes it step by step, using the app's own sender (``app.hl7.send_hl7``) and the same field helpers as the
HL7 send page. After every message it shows the ACK and asks what you saw in IS Link (Queues & Notifications)
and in Vue. The answers and the ACKs go into a Markdown report, which turns the five open items of the README's
"To verify" list into confirmed, different or still open. The last step cancels the test order again (ORC-1 CA).

It never sends anything but these synthetic orders. Use --dry-run to see the messages without sending.

Exit code 0 when every message was ACKed with AA (or --dry-run), 1 otherwise. What IS Link did with the
messages is your observation; the script only records it.
"""

from __future__ import annotations

import argparse
import re
import socket
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import __version__  # noqa: E402
from app.hl7 import (  # noqa: E402
    _set_field,
    msa_ack_code,
    msh_field,
    new_message_control_id,
    send_hl7,
    stamp_new_control_id,
)

PATIENT_NAME = "ZZ^ISLINKTEST"
PATIENT_ID = "ZZISLTEST"

# The message every step starts from. ``{...}`` are filled in by the script. OBR-4 and the other site mapping
# (HL7-PACS Field Mapping in Vue) may differ per site: give your own file with --base (same placeholders) if so.
DEFAULT_BASE = (
    "MSH|^~\\&|{sending_app}|{sending_facility}|{receiving_app}|{receiving_facility}|{timestamp}||ORM^O01|{control_id}|P|2.3\r"
    "PID|1||{patient_id}||ZZ^ISLINKTEST||19800101|M\r"
    "ORC|NW|{accession}|{accession}\r"
    "OBR|1|{accession}|{accession}|ISLT01^IS Link test CT head||||||||||||||||||||CT"
)

CHOICES = {
    "a": "applied: IS Link / Vue did what the step expects",
    "i": "ignored: ACKed, but nothing changed",
    "e": "error: IS Link put it in an error queue or rejected it",
    "n": "cannot tell / not looked at",
}


@dataclass
class Context:
    host: str
    port: int
    mllp: bool
    sending_app: str
    sending_facility: str
    receiving_app: str
    receiving_facility: str
    accession: str
    base: str
    timeout: float = 10.0


@dataclass
class Step:
    id: str
    title: str
    check: str  # which "To verify" item this answers
    order_control: str
    reason: str = ""
    status: str = ""  # OBR-25
    expect: str = ""  # what the specification (or the README) says should happen
    question: str = "What did you see?"
    expected_answer: str | None = None  # a key of CHOICES, or None for a free-text step
    why: str = ""


STEPS: list[Step] = [
    Step("new-order", "Create the test order", "Baseline", "NW", reason="Initial reason",
         expect="A new order with this accession number appears under Queues & Notifications and then in Vue.",
         question="Does the order show up?", expected_answer="a"),
    Step("repeat-new", "Send the same order as NW again", "Baseline", "NW", reason="Initial reason",
         expect="ACKed, but not applied twice: still one order (the README says repeating NW is usually ACKed and skipped).",
         question="Is there still only one order, unchanged?", expected_answer="i"),
    Step("sc-update", "Update with ORC-1 SC (new reason)", "1. SC updates an order", "SC", reason="Updated by SC",
         expect="The reason changes to 'Updated by SC'.",
         question="Did the order's reason change to 'Updated by SC'?", expected_answer="a"),
    Step("xo-change", "Change request with ORC-1 XO", "1. XO is ignored", "XO", reason="Changed by XO",
         expect="ACKed but not applied: the reason stays 'Updated by SC' (XO is not in the IS Link order-control table).",
         question="Did the reason change to 'Changed by XO'? Answer i if it stayed 'Updated by SC'.", expected_answer="i"),
    Step("sc-empty", "SC update with the reason left empty", "2. Empty fields are deleted", "SC", reason="",
         expect="IS Link replaces the whole segment, so the empty OBR-31 removes the reason that was there.",
         question="Was the reason removed? Answer a if it is gone, i if 'Updated by SC' is still there.", expected_answer="a"),
    Step("reason-coded", "Reason as code^text", "3. Where OBR-31 lands", "SC", reason="ISLCODE^Coded reason",
         expect="Recorded only: find the text in the DICOM data (see the guide) and note which tag holds it.",
         question="Where did 'Coded reason' end up? Type the DICOM tag(s), for example (0040,1002), or 'nowhere'."),
    Step("reason-plain", "Reason as plain text (no ^)", "3. Where OBR-31 lands", "SC", reason="Plain reason text",
         expect="Recorded only. Compare with the coded form: an id without text, or text without id, may be dropped.",
         question="Where did 'Plain reason text' end up? Type the DICOM tag(s), or 'nowhere'."),
    Step("reason-text-only", "Reason as ^text (empty id)", "3. Where OBR-31 lands", "SC", reason="^Text only reason",
         expect="Recorded only. The README says an empty id is often ignored.",
         question="Where did 'Text only reason' end up? Type the DICOM tag(s), or 'nowhere'."),
    Step("status-sc", "OBR-25 = SC (not an HL7 result status)", "4. OBR-25", "SC", reason="Plain reason text", status="SC",
         expect="Recorded only: what Vue shows, and whether (4008,0212) Interpretation Status ID is set.",
         question="What did Vue show, and what is (4008,0212)? Free text."),
    Step("status-p", "OBR-25 = P (preliminary)", "4. OBR-25", "SC", reason="Plain reason text", status="P",
         expect="Recorded only. Compare with SC above.",
         question="What did Vue show, and what is (4008,0212)? Free text."),
    Step("status-f", "OBR-25 = F (final)", "4. OBR-25", "SC", reason="Plain reason text", status="F",
         expect="Recorded only. Compare with SC and P above.",
         question="What did Vue show, and what is (4008,0212)? Free text."),
    Step("encoding", "Accented characters in the reason", "5. Site notes: encoding", "SC", reason="Café ÉÈ ü ñ",
         expect="Latin-1 (Cp1252) characters survive: 'Café ÉÈ ü ñ'.",
         question="How does the reason read in Vue, exactly? Type what you see.", status=""),
    Step("cancel", "Cancel the test order (cleanup)", "Cleanup", "CA", reason="Plain reason text",
         expect="The order is cancelled (ORC-1 CA is in the IS Link table).",
         question="Is the test order cancelled or gone?", expected_answer="a"),
]


@dataclass
class Result:
    step: Step
    message: str = ""
    ack: str = ""
    ack_code: str | None = None
    ack_from: str = ""
    error: str = ""
    answer: str = ""  # a key of CHOICES, or free text
    note: str = ""
    sent: bool = False


def new_accession() -> str:
    return "ISLT" + datetime.now(timezone.utc).strftime("%y%m%d%H%M%S")


def build_message(ctx: Context, step: Step) -> str:
    """The base message, filled in, with this step's order control, reason (OBR-31) and status (OBR-25)."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    text = ctx.base.format(
        sending_app=ctx.sending_app, sending_facility=ctx.sending_facility,
        receiving_app=ctx.receiving_app, receiving_facility=ctx.receiving_facility,
        timestamp=stamp, control_id="X", accession=ctx.accession, patient_id=PATIENT_ID,
    )
    text = text.replace("\n", "\r")
    text = stamp_new_control_id(text, control_id=new_message_control_id(timestamp=stamp), timestamp=stamp)
    text = _set_field(text, "ORC", 1, step.order_control)
    text = _pad_obr(text)
    text = _set_field(text, "OBR", 31, step.reason)
    text = _set_field(text, "OBR", 25, step.status)
    return text


def _pad_obr(message: str) -> str:
    """Make sure OBR has 31 fields, so OBR-25 and OBR-31 exist even when the base ends early."""
    return _set_field(message, "OBR", 31, _get_obr(message, 31))


def _get_obr(message: str, index: int) -> str:
    for seg in message.split("\r"):
        if seg.startswith("OBR"):
            fields = seg.split("|")
            return fields[index] if len(fields) > index else ""
    return ""


def show(message: str) -> str:
    return message.replace("\r", "\n")


SendFn = Callable[..., str]
AskFn = Callable[[str], str]


def run_steps(ctx: Context, steps: list[Step], *, send: SendFn = send_hl7, ask: AskFn | None = None,
              dry_run: bool = False, say: Callable[[str], None] = print) -> list[Result]:
    """Send every step and collect the ACK and (when ``ask`` is given) what the tester saw."""
    results: list[Result] = []
    for number, step in enumerate(steps, 1):
        result = Result(step, message=build_message(ctx, step))
        results.append(result)
        say(f"\n[{number}/{len(steps)}] {step.title}  (ORC-1 {step.order_control}"
            f"{', OBR-25 ' + step.status if step.status else ''}, OBR-31 '{step.reason}')")
        say(f"    Expect: {step.expect}")
        if dry_run:
            say(show(result.message))
            continue
        try:
            result.ack = send(ctx.host, ctx.port, result.message, timeout=ctx.timeout, mllp=ctx.mllp)
            result.sent = True
        except (OSError, socket.timeout) as exc:
            result.error = f"{type(exc).__name__}: {exc}"
            result.sent = False
        if result.ack:
            result.ack_code = msa_ack_code(result.ack)
            result.ack_from = msh_field(result.ack, 3)
        if result.error:
            say(f"    NOT SENT: {result.error}")
        else:
            say(f"    ACK: {result.ack_code or 'none'} from '{result.ack_from or '?'}'"
                + ("" if result.ack else " (no ACK text came back)"))
        if ask is not None and result.sent:
            if step.expected_answer:
                keys = "/".join(CHOICES)
                say("    " + "  ".join(f"{key} = {label}" for key, label in CHOICES.items()))
                answer = ask(f"    {step.question} [{keys}] ").strip().lower()
                result.answer = answer if answer in CHOICES else "n"
            else:
                result.answer = ask(f"    {step.question} ").strip() or "(not answered)"
            result.note = ask("    Note (Enter to skip): ").strip()
        if result.error and ask is not None:
            if ask("    Stop here? [y/N] ").strip().lower() in ("y", "yes"):
                break
    return results


def verdict(results: list[Result], ids: list[str]) -> tuple[str, str]:
    """(label, detail) for one README item from the steps that answer it."""
    chosen = [r for r in results if r.step.id in ids]
    if not chosen or any(not r.sent for r in chosen):
        return "Open", "not sent"
    if any(not r.answer or r.answer == "n" or r.answer == "(not answered)" for r in chosen):
        return "Open", "no observation recorded"
    with_expectation = [r for r in chosen if r.step.expected_answer]
    if with_expectation:
        different = [r for r in with_expectation if r.answer != r.step.expected_answer]
        if different:
            names = ", ".join(r.step.id for r in different)
            return "Different", f"differs from what was expected at: {names}"
        return "Confirmed", "as expected"
    return "Recorded", "see the answers below"


ITEMS = [
    ("1", "ORC-1 `SC` updates an existing order, and `XO` is ignored", ["sc-update", "xo-change"]),
    ("2", "Empty fields are deleted on an update", ["sc-empty"]),
    ("3", "Where OBR-31 lands in DICOM", ["reason-coded", "reason-plain", "reason-text-only"]),
    ("4", "What Vue does with OBR-25 `SC` compared with `P` and `F`", ["status-sc", "status-p", "status-f"]),
    ("5", "Site notes: listener port reached (see the ACK source above) and Latin-1 accents", ["encoding"]),
]


def build_report(ctx: Context, results: list[Result], args: argparse.Namespace, *, mask_host: bool = True) -> str:
    host = "<host>" if mask_host else ctx.host
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    first_ack = next((r for r in results if r.ack_from), None)
    answered = first_ack.ack_from if first_ack else "(no ACK)"
    lines = [
        "# Interoperability test report: Dicommunication HL7 Send against Philips IS Link",
        "",
        "| | |",
        "|---|---|",
        f"| **Date** | {today} |",
        f"| **Client** | Dicommunication {__version__} (this repository), `docs/test-reports/islink_check.py` |",
        f"| **Server** | Philips IS Link{', ' + args.islink_version if args.islink_version else ' (version: fill in)'}; "
        f"Vue PACS{' ' + args.vue_version if args.vue_version else ' (version: fill in)'}; {args.site or 'site: fill in'} |",
        f"| **Listener** | `{host}:{ctx.port}`, MLLP {'on' if ctx.mllp else 'off'}; MSH-3/4 `{ctx.sending_app}`/`{ctx.sending_facility}`, "
        f"MSH-5/6 `{ctx.receiving_app}`/`{ctx.receiving_facility}`; ACK came from MSH-3 `{answered}` |",
        f"| **Test data** | Synthetic order only: patient `{PATIENT_NAME}` (ID `{PATIENT_ID}`), accession `{ctx.accession}`. The last step cancels it. |",
        f"| **Observer** | {args.observer or 'fill in'} |",
        "",
        "## Summary",
        "",
        "Before this test the HL7 send options for IS Link had been checked on paper against the HL7 tables and "
        "Philips' *Vue PACS 12.2.8 HL7 Interface Specifications* (HA1669), never against a real listener. "
        "The table is the five open items of the README's *To verify* list. **Confirmed** means every observation "
        "matched what the specification says; **Different** means at least one did not (see the step); "
        "**Recorded** means the answer is free text; **Open** means nothing was recorded.",
        "",
        "| # | Item | Result | Detail |",
        "|---|---|---|---|",
    ]
    for number, title, ids in ITEMS:
        label, detail = verdict(results, ids)
        lines.append(f"| {number} | {title} | **{label}** | {detail} |")
    lines += [
        "",
        "## Findings",
        "",
        "_Fill in after reading the steps below: what is now proven, what behaves differently from the page, "
        "Help and README, and which of those texts must change._",
        "",
        "## What has to change in the app",
        "",
        "- [ ] Tick or correct each item in the README *To verify* list and move proven items out of it.",
        "- [ ] Correct the HL7 send page and its Help wherever IS Link behaved differently.",
        "- [ ] Remove 'Not yet verified on a live IS Link' from the README once every item is Confirmed or explained.",
        "",
        "## Steps",
        "",
    ]
    for number, r in enumerate(results, 1):
        s = r.step
        lines += [
            f"### {number}. {s.title}",
            "",
            f"- **Answers:** {s.check}",
            f"- **Sent:** ORC-1 `{s.order_control}`, OBR-25 `{s.status or '(empty)'}`, OBR-31 `{s.reason or '(empty)'}`",
            f"- **Expected:** {s.expect}",
        ]
        if not r.sent:
            lines.append(f"- **Result:** not sent{(': ' + r.error) if r.error else ''}")
        else:
            lines.append(f"- **ACK:** `{r.ack_code or 'none'}` from `{r.ack_from or '?'}`")
            if s.expected_answer:
                meaning = CHOICES.get(r.answer, "")
                lines.append(f"- **Observed:** `{r.answer or '-'}` ({meaning})" if r.answer else "- **Observed:** not recorded")
            else:
                lines.append(f"- **Observed:** {r.answer or 'not recorded'}")
            if r.note:
                lines.append(f"- **Note:** {r.note}")
        lines += ["", "```", show(r.message), "```", ""]
    lines += [
        "## Method",
        "",
        "Each message was sent with the app's own `send_hl7` (MLLP framing, Latin-1) from `islink_check.py`. "
        "After each ACK the observer looked in IS Link under **Queues & Notifications** and in Vue, and (for the "
        "DICOM tags) at the worklist or study data, then typed what was seen. Every update message carries the "
        "complete ORC and OBR segment, because IS Link replaces the whole segment on an update.",
        "",
    ]
    return "\n".join(lines)


def confirm_test_system(ctx: Context, *, ask: AskFn, assume_yes: bool) -> bool:
    if assume_yes:
        return True
    print(f"This sends synthetic test orders to {ctx.host}:{ctx.port}.")
    return ask("Type TEST if this is a test or acceptance system, not production: ").strip() == "TEST"


def main(argv: list[str] | None = None, *, send: SendFn = send_hl7, ask: AskFn = input) -> int:
    parser = argparse.ArgumentParser(description="Send a test series of HL7 orders to Philips IS Link and write a report.")
    parser.add_argument("--host", required=True, help="IS Link listener Host IP (IS Link Configuration > Listeners)")
    parser.add_argument("--port", type=int, default=10010, help="Listener Port Number (default 10010). Not the Control Port.")
    parser.add_argument("--no-mllp", action="store_true", help="Send without MLLP framing")
    parser.add_argument("--sending-app", default="DICOMM", help="MSH-3")
    parser.add_argument("--sending-facility", default="ARNPRO", help="MSH-4")
    parser.add_argument("--receiving-app", default="ISLINK", help="MSH-5: must match what the listener accepts")
    parser.add_argument("--receiving-facility", default="VUE", help="MSH-6: must match what the listener accepts")
    parser.add_argument("--base", type=Path, help="A file with your site's own ORM message, using the same {placeholders} as DEFAULT_BASE")
    parser.add_argument("--accession", help="Accession number for the test order (default: ISLT + the time)")
    parser.add_argument("--only", help="Comma-separated step ids to run (default: all). See --list.")
    parser.add_argument("--list", action="store_true", help="List the step ids and stop")
    parser.add_argument("--dry-run", action="store_true", help="Print the messages, send nothing, write the empty report")
    parser.add_argument("--no-prompt", action="store_true", help="Send everything without asking what you saw (ACKs only)")
    parser.add_argument("--yes-test-system", action="store_true", help="Skip the question whether this is a test system")
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--islink-version", default="")
    parser.add_argument("--vue-version", default="")
    parser.add_argument("--site", default="")
    parser.add_argument("--observer", default="")
    parser.add_argument("--show-host", action="store_true", help="Put the real host in the report (it is masked by default)")
    parser.add_argument("--out", type=Path, help="Report file (default docs/test-reports/<date>-islink-draft.md)")
    args = parser.parse_args(argv)

    if args.list:
        for step in STEPS:
            print(f"{step.id:18} {step.title}")
        return 0
    steps = STEPS
    if args.only:
        wanted = [part.strip() for part in args.only.split(",") if part.strip()]
        unknown = [w for w in wanted if w not in {s.id for s in STEPS}]
        if unknown:
            print(f"Unknown step id: {', '.join(unknown)} (see --list)")
            return 2
        steps = [s for s in STEPS if s.id in wanted]
    base = args.base.read_text(encoding="utf-8") if args.base else DEFAULT_BASE
    ctx = Context(
        host=args.host, port=args.port, mllp=not args.no_mllp,
        sending_app=args.sending_app, sending_facility=args.sending_facility,
        receiving_app=args.receiving_app, receiving_facility=args.receiving_facility,
        accession=args.accession or new_accession(), base=base, timeout=args.timeout,
    )
    if not re.fullmatch(r"[A-Za-z0-9]{3,16}", ctx.accession):
        print("The accession number must be 3-16 letters or digits.")
        return 2
    if not args.dry_run and not confirm_test_system(ctx, ask=ask, assume_yes=args.yes_test_system):
        print("Not confirmed, nothing sent.")
        return 2

    results = run_steps(ctx, steps, send=send, ask=None if (args.no_prompt or args.dry_run) else ask, dry_run=args.dry_run)
    out = args.out or ROOT / "docs" / "test-reports" / f"{datetime.now(timezone.utc):%Y-%m-%d}-islink-draft.md"
    out.write_text(build_report(ctx, results, args, mask_host=not args.show_host), encoding="utf-8")
    print(f"\nReport written to {out}")
    if args.dry_run:
        return 0
    return 0 if all(r.sent and r.ack_code == "AA" for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
