"""The PowerShell twin of the IS Link test kit (docs/test-reports/islink_check.ps1) must stay in step with the
Python kit: same steps, same order controls, reasons and statuses, same base message. PowerShell is not run here;
this only guards against the two files drifting apart."""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

DIR = Path(__file__).resolve().parents[1] / "docs" / "test-reports"
PS1 = DIR / "islink_check.ps1"

spec = importlib.util.spec_from_file_location("islink_check_for_ps1", DIR / "islink_check.py")
kit = importlib.util.module_from_spec(spec)
sys.modules["islink_check_for_ps1"] = kit
spec.loader.exec_module(kit)

TEXT = PS1.read_text(encoding="utf-8")
STEP_BLOCKS = re.findall(r"\(New-Step (.*?)\)(?:,|\s*\n\))", TEXT, flags=re.S)


def test_script_is_pure_ascii():
    # Windows PowerShell 5.1 reads a BOM-less file as ANSI; non-ASCII characters would be corrupted.
    TEXT.encode("ascii")


def test_same_steps_in_the_same_order():
    heads = re.findall(r"\(New-Step '([^']+)' '([^']*)' '([^']*)' '([^']+)'", TEXT)
    assert [(h[0], h[1], h[2], h[3]) for h in heads] == [(s.id, s.title, s.check, s.order_control) for s in kit.STEPS]


def test_same_reasons_statuses_and_expected_answers():
    assert len(STEP_BLOCKS) == len(kit.STEPS)
    for block, step in zip(STEP_BLOCKS, kit.STEPS):
        reason = re.search(r"-Reason (?:'([^']*)'|\$AccentText)", block)
        assert reason, step.id
        if "$AccentText" in reason.group(0):
            assert step.reason == "Café ÉÈ ü ñ"
        else:
            assert reason.group(1) == step.reason, step.id
        status = re.search(r"-Status '([^']*)'", block)
        assert (status.group(1) if status else "") == step.status, step.id
        answer = re.search(r"-ExpectedAnswer '([^']*)'", block)
        assert (answer.group(1) if answer else None) == step.expected_answer, step.id


def test_accent_text_uses_the_same_code_points():
    assert "[char]0xE9" in TEXT and "[char]0xC9" in TEXT and "[char]0xC8" in TEXT
    assert "[char]0xFC" in TEXT and "[char]0xF1" in TEXT


def test_same_base_message():
    block = re.search(r"\$DefaultBase = \((.*?)\) -join", TEXT, flags=re.S).group(1)
    lines = re.findall(r"'([^']*)'", block)
    assert "\r".join(lines) == kit.DEFAULT_BASE.replace("\\\\", "\\")


def test_framing_and_encoding_match_the_app():
    assert "0x0B" in TEXT and "0x1C" in TEXT and "0x0D" in TEXT
    assert "GetEncoding(28591)" in TEXT  # ISO-8859-1, as app.hl7.encode_hl7


# --- islink_dicom_check.ps1: the imaging variant sends a subset of the same steps ---------------------------------

DICOM_PS1 = DIR / "islink_dicom_check.ps1"
DICOM_TEXT = DICOM_PS1.read_text(encoding="utf-8")
DICOM_BLOCKS = re.findall(r"\(New-Step (.*?)\)(?:,|\s*\n\))", DICOM_TEXT, flags=re.S)


def test_dicom_script_is_pure_ascii():
    DICOM_TEXT.encode("ascii")


def test_dicom_steps_are_the_same_as_the_python_steps_they_name():
    by_id = {s.id: s for s in kit.STEPS}
    heads = re.findall(r"\(New-Step '([^']+)' '([^']*)' '([^']*)' '([^']+)'", DICOM_TEXT)
    assert [h[0] for h in heads] == [
        "new-order", "reason-coded", "reason-plain", "reason-text-only",
        "status-sc", "status-p", "status-f", "cancel",
    ]
    assert len(DICOM_BLOCKS) == len(heads)
    for (step_id, title, check, control), block in zip(heads, DICOM_BLOCKS):
        step = by_id[step_id]
        assert (title, check, control) == (step.title, step.check, step.order_control), step_id
        assert re.search(r"-Reason '([^']*)'", block).group(1) == step.reason, step_id
        status = re.search(r"-Status '([^']*)'", block)
        assert (status.group(1) if status else "") == step.status, step_id


def test_dicom_script_tells_the_observer_when_to_send_images():
    assert "YOU SEND THE IMAGES TO THE PACS NOW" in DICOM_TEXT
    assert "(4008,0212)" in DICOM_TEXT and "(0040,1002)" in DICOM_TEXT


def test_dicom_script_uses_the_same_base_message_and_framing():
    block = re.search(r"\$DefaultBase = \((.*?)\) -join", DICOM_TEXT, flags=re.S).group(1)
    base = re.search(r"\$DefaultBase = \((.*?)\) -join", TEXT, flags=re.S).group(1)
    assert block.replace("{patient_id}||ZZ^ISLINKTEST", "") .count("ORC|NW") == 1
    assert "GetEncoding(28591)" in DICOM_TEXT and "0x0B" in DICOM_TEXT and "0x1C" in DICOM_TEXT
    assert "MSH|^~\\&|{sending_app}" in block and "MSH|^~\\&|{sending_app}" in base
