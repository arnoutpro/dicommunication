"""HL7 v2 sender: MLLP framing over TCP. This is not a message parser."""

from __future__ import annotations

import socket
import uuid
from datetime import datetime, timezone

MLLP_START = b"\x0b"
MLLP_END = b"\x1c\x0d"
DEFAULT_PORT = 2575
MAX_MESSAGE_CHARS = 512_000


def sample_adt_a01(*, sending_app: str = "DICOMM", timestamp: str | None = None) -> str:
    """A tiny test ADT^A01 the user can edit. Not a production mapping."""
    stamp = timestamp or datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    return (
        f"MSH|^~\\&|{sending_app}|ARNPRO|RECVAPP|RECVFAC|{stamp}||ADT^A01|MSG00001|P|2.5\r"
        f"EVN|A01|{stamp}\r"
        "PID|||ARNPRO-TEST||TEST^DICOMMUNICATE||19800101|U"
    )


def _obr(fields: dict[int, str]) -> str:
    """An OBR line with the given field numbers filled in and the rest empty."""
    last = max(fields)
    return "|".join(["OBR"] + [fields.get(n, "") for n in range(1, last + 1)])


def sample_orm_o01(*, sending_app: str = "DICOMM", timestamp: str | None = None) -> str:
    """A tiny test ORM^O01 (new order) the user can edit. Made-up values."""
    stamp = timestamp or datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    return (
        f"MSH|^~\\&|{sending_app}|ARNPRO|RECVAPP|RECVFAC|{stamp}||ORM^O01|MSG00001|P|2.4\r"
        "PID|||PT1^^^HOSP^MR||TEST^DICOMMUNICATE||19800101|U\r"
        f"ORC|NW|ACC1234||||||||{stamp}\r"
        + _obr({1: "1", 2: "ACC1234", 4: "CT^CT chest", 7: stamp})
    )


def sample_oru_r01(*, sending_app: str = "DICOMM", timestamp: str | None = None) -> str:
    """A tiny test ORU^R01 (a final radiology report as several OBX lines). Made-up names, shaped like a result
    message sent to a hospital information system: structure ORU_R01, processing T, accept/application acks AL/NE,
    country NLD, character set Windows-1252, language NL."""
    stamp = timestamp or datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    return (
        f"MSH|^~\\&|{sending_app}|SITE|RECVAPP|RECVFAC|{stamp}||ORU^R01^ORU_R01|MSG00001|T|2.4|||AL|NE|NLD|Windows-1252|NL\r"
        "PID|||PT1^^^HOSP^MR||TEST^DICOMMUNICATE||19800101|U\r"
        "ORC|RE|ACC1234|ACC1234\r"
        + _obr({1: "1", 2: "ACC1234", 3: "ACC1234", 4: "CT^CT chest", 7: stamp, 22: stamp, 25: "F"})
        + "\r"
        "OBX|1|TX|REPORT^Report||Findings: no abnormality.||||||F\r"
        "OBX|2|TX|REPORT^Report||Conclusion: normal CT of the chest.||||||F"
    )


def normalize_hl7(text: str) -> str:
    """HL7 v2 segments are CR-separated. Accept pasted LF / CRLF in the textarea."""
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in text.split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    while lines and not lines[0]:
        lines.pop(0)
    return "\r".join(lines)


def display_hl7(text: str) -> str:
    """Show one segment per line in the UI."""
    return (text or "").replace("\r\n", "\n").replace("\r", "\n")


def wrap_mllp(payload: bytes) -> bytes:
    return MLLP_START + payload + MLLP_END


def unwrap_mllp(data: bytes) -> bytes:
    if data.startswith(MLLP_START):
        data = data[1:]
    end = data.find(MLLP_END)
    if end >= 0:
        data = data[:end]
    return data


def msa_ack_code(ack: str) -> str | None:
    """MSA-1 only (AA / AE / AR). Not a general HL7 parser."""
    for segment in (ack or "").replace("\n", "\r").split("\r"):
        if segment.startswith("MSA|") or segment.startswith("MSA^"):
            fields = segment.split("|")
            if len(fields) > 1 and fields[1].strip():
                return fields[1].strip()
        elif segment.startswith("MSA") and "|" in segment:
            fields = segment.split("|")
            if len(fields) > 1 and fields[1].strip():
                return fields[1].strip()
    return None


def encode_hl7(text: str) -> bytes:
    return normalize_hl7(text).encode("latin-1", errors="replace")


def decode_hl7(data: bytes) -> str:
    return data.decode("latin-1", errors="replace")


def latin1_replaced(text: str) -> bool:
    raw = normalize_hl7(text)
    try:
        raw.encode("latin-1")
    except UnicodeEncodeError:
        return True
    return False


def _segments(message: str) -> list[str]:
    return [seg for seg in normalize_hl7(message).split("\r") if seg]


def msh_field(message: str, number: int) -> str:
    """HL7 MSH-n. MSH-3 is sending application. Split index 0 is ``MSH``, so MSH-n is fields[n-1]."""
    if number < 2:
        return ""
    parts = _segments(message)
    if not parts or not parts[0].startswith("MSH"):
        return ""
    msh = parts[0]
    sep = msh[3] if len(msh) > 3 else "|"
    fields = msh.split(sep)
    index = number - 1
    return fields[index].strip() if len(fields) > index else ""


def msh_control_id(message: str) -> str:
    return msh_field(message, 10)


def new_message_control_id(*, timestamp: str | None = None) -> str:
    stamp = timestamp or datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    return f"D{stamp}{uuid.uuid4().hex[:3]}"


def stamp_new_control_id(
    message: str,
    *,
    control_id: str | None = None,
    timestamp: str | None = None,
) -> str:
    """Replace MSH-10 (and MSH-7) so a resend is not treated as a duplicate."""
    segments = _segments(message)
    if not segments or not segments[0].startswith("MSH"):
        return normalize_hl7(message)
    msh = segments[0]
    sep = msh[3] if len(msh) > 3 else "|"
    fields = msh.split(sep)
    while len(fields) < 10:
        fields.append("")
    stamp = timestamp or datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    while len(fields) < 7:
        fields.append("")
    fields[6] = stamp
    fields[9] = control_id or new_message_control_id(timestamp=stamp)
    segments[0] = sep.join(fields)
    return "\r".join(segments)


PLACEHOLDER_NAMES = ("accession", "patient_id", "timestamp", "control_id")


def message_placeholders(message: str) -> list[str]:
    """Which of {accession}, {patient_id}, {timestamp} and {control_id} the message uses."""
    return [name for name in PLACEHOLDER_NAMES if "{" + name + "}" in message]


def _clean_value(value: str) -> str:
    return " ".join((value or "").translate(_HL7_DELIMITERS).split())


def fill_placeholders(
    message: str,
    *,
    accession: str = "",
    patient_id: str = "",
    timestamp: str | None = None,
    control_id: str | None = None,
) -> tuple[str, dict[str, str]]:
    """Replace {accession}, {patient_id}, {timestamp} and {control_id}.

    An empty accession gets a number made from the clock, so every send is a
    new order. A patient ID is never invented: if the message asks for one and
    none is given, this raises ValueError. Other braces are left alone.
    Returns the message and the values that were used.
    """
    used = message_placeholders(message)
    if not used:
        return message, {}
    now = datetime.now(timezone.utc)
    stamp = timestamp or now.strftime("%Y%m%d%H%M%S")
    values = {
        "accession": _clean_value(accession) or now.strftime("%y%m%d%H%M%S"),
        "patient_id": _clean_value(patient_id),
        "timestamp": stamp,
        "control_id": control_id or new_message_control_id(timestamp=stamp),
    }
    if "patient_id" in used and not values["patient_id"]:
        raise ValueError("The message has {patient_id}. Enter a patient ID under Placeholders.")
    out = message
    for name in used:
        out = out.replace("{" + name + "}", values[name])
    return out, {name: values[name] for name in used}


def stamp_msh_names(
    message: str,
    *,
    sending_app: str = "",
    sending_facility: str = "",
    receiving_app: str = "",
    receiving_facility: str = "",
) -> str:
    """Set MSH-3 to MSH-6. An empty value leaves that field as it is."""
    segments = _segments(message)
    if not segments or not segments[0].startswith("MSH"):
        return normalize_hl7(message)
    msh = segments[0]
    sep = msh[3] if len(msh) > 3 else "|"
    fields = msh.split(sep)
    while len(fields) < 6:
        fields.append("")
    for index, value in ((2, sending_app), (3, sending_facility), (4, receiving_app), (5, receiving_facility)):
        value = _clean_value(value)
        if value:
            fields[index] = value
    segments[0] = sep.join(fields)
    return "\r".join(segments)


def orc_order_control(message: str) -> str:
    for seg in _segments(message):
        if seg.startswith("ORC|"):
            fields = seg.split("|")
            return fields[1].strip() if len(fields) > 1 else ""
    return ""


def stamp_order_control(message: str, code: str = "XO") -> str:
    """Set ORC-1 (order control). XO is change; NW is new. Does not invent an ORC."""
    return _set_field(message, "ORC|", 1, (code or "XO").strip() or "XO")


def orc_status(message: str) -> str:
    """ORC-5 (order status), if present."""
    return _get_field(message, "ORC|", 5)


def stamp_orc_status(message: str, status: str = "IP") -> str:
    """Set ORC-5. IP is in progress. Does not invent an ORC."""
    return _set_field(message, "ORC|", 5, (status or "IP").strip() or "IP")


def orc_transaction_time(message: str) -> str:
    """ORC-9 (date/time of transaction), if present."""
    return _get_field(message, "ORC|", 9)


def stamp_orc_transaction_time(message: str, *, timestamp: str | None = None) -> str:
    """Set ORC-9. Some engines ignore XO without a transaction time."""
    stamp = timestamp or datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    return _set_field(message, "ORC|", 9, stamp)


def obr_reason(message: str) -> tuple[int, str | None]:
    """OBR field count and OBR-31 (Reason for Study), if that field exists."""
    for seg in _segments(message):
        if seg.startswith("OBR|"):
            fields = seg.split("|")
            count = max(0, len(fields) - 1)
            value = fields[31] if len(fields) > 31 else None
            return count, value
    return 0, None


def obr_status(message: str) -> str:
    """OBR-25 (Result Status), if present."""
    return _get_field(message, "OBR|", 25)


def stamp_obr_status(message: str, status: str = "SC") -> str:
    """Set OBR-25. SC is in progress. Does not invent an OBR."""
    return _set_field(message, "OBR|", 25, (status or "SC").strip() or "SC")


def _ce_with_text(value: str) -> str:
    raw = (value or "").strip()
    if not raw:
        return raw
    if "^" not in raw:
        ident = raw.split()[0]
        return f"{ident}^{raw}"
    parts = raw.split("^")
    ident = parts[0].strip()
    text = parts[1].strip() if len(parts) > 1 else ""
    if not ident and text:
        parts[0] = text.split()[0]
        return "^".join(parts)
    return raw


def stamp_obr_reason_ce_text(message: str) -> str:
    """Make OBR-31 a CE: identifier^text. Fills an empty identifier from the text."""
    segments = _segments(message)
    for index, seg in enumerate(segments):
        if not seg.startswith("OBR|"):
            continue
        fields = seg.split("|")
        if len(fields) <= 31:
            continue
        encoded = _ce_with_text(fields[31])
        if encoded != fields[31]:
            fields[31] = encoded
            segments[index] = "|".join(fields)
    return "\r".join(segments)


# Choices offered for "Set exam status".
# OBR-25 uses HL7 table 0123 (Result Status), single letters. "SC" is not in
# that table (it is an order status, table 0038); it stays first because it is
# the Vue test this tool started with. Vue maps OBR-25 to DICOM Interpretation
# Status ID (4008,0212), the same as OBX-11 (Philips HA1669).
OBR_STATUS_CODES = ("SC", "O", "I", "S", "A", "P", "R", "F", "C", "M", "N", "X")
# ORC-5 uses table 0038 (Order Status). IS Link documents SC and CA only.
ORC_STATUS_CODES = ("SC", "CA", "IP", "CM", "HD", "DC")
# ORC-1, table 0119. IS Link documents NW (add), SC (update), CA (cancel).
ORC_CONTROL_CODES = ("SC", "NW", "CA", "XO", "XX")
_HL7_DELIMITERS = str.maketrans({char: " " for char in "|^~\\&"})


def stamp_obr_reason(message: str, code: str = "", text: str = "") -> str:
    """Set OBR-31 to code^text. With neither given, keep the existing reason
    and only make it a proper CE (stamp_obr_reason_ce_text). A missing code is
    the text's first word. Does not invent an OBR."""
    code = " ".join((code or "").translate(_HL7_DELIMITERS).split())
    text = " ".join((text or "").translate(_HL7_DELIMITERS).split())
    if not code and not text:
        return stamp_obr_reason_ce_text(message)
    if not code:
        code = text.split()[0]
    return _set_field(message, "OBR|", 31, f"{code}^{text}" if text else code)


def _get_field(message: str, prefix: str, index: int) -> str:
    for seg in _segments(message):
        if not seg.startswith(prefix):
            continue
        fields = seg.split("|")
        return fields[index].strip() if len(fields) > index else ""
    return ""


def _set_field(message: str, prefix: str, index: int, value: str) -> str:
    segments = _segments(message)
    for i, seg in enumerate(segments):
        if not seg.startswith(prefix):
            continue
        fields = seg.split("|")
        while len(fields) <= index:
            fields.append("")
        fields[index] = value
        segments[i] = "|".join(fields)
    return "\r".join(segments)


# Philips Vue HL7_VIP (load-balancer front door). Not IS Link's process bind port.
VUE_HL7_VIP_PORTS = frozenset({10010, 4001, 4003, 4005})


def _ack_peer_kind(ack: str) -> str:
    """Best-effort label for who sent the ACK. Empty if unknown."""
    app_id = msh_field(ack, 3).split("^", 1)[0].strip().upper().replace(" ", "")
    fac_id = msh_field(ack, 4).split("^", 1)[0].strip().upper().replace(" ", "")
    blob = f"{app_id} {fac_id}"
    if "MIRTH" in blob or "NEXTGENCONNECT" in blob.replace(" ", ""):
        return "mirth"
    if app_id in {"ISLINK", "CSISLINK"} or "ISLINK" in app_id or fac_id in {"CARESTREAM"}:
        return "islink"
    if app_id == "IBE":
        return "ibe"
    return ""


def _routing_hint(message: str, ack: str = "", port: int | None = None) -> str | None:
    """Empty IS Link after ACK is routing, not OBR-31. None if this is not an order."""
    if not any(seg.startswith("OBR|") for seg in _segments(message)):
        return None
    ack_app = msh_field(ack, 3)
    peer_kind = _ack_peer_kind(ack) if ack.strip() else ""
    vip = port in VUE_HL7_VIP_PORTS if port is not None else False
    vip_note = (
        f" Port {port} is a common Vue HL7 port (HL7 VIP and/or IS Link Listener bind). "
        "Match Host to this IS Link server's Listener Host IP. Messages show under Queues & Notifications, not the Listeners settings page."
        if vip
        else ""
    )
    if peer_kind == "mirth":
        return (
            f"ACK MSH-3 is {ack_app}. That is Mirth, not Vue.{vip_note} "
            "IS Link stays empty because this never reached the IS Link listener. "
            "In IS Link Configuration, match Host to the Listener Host IP. Confirm the Listener process is started. You do not need Mirth for that test."
        )
    if peer_kind == "ibe":
        return (
            f"ACK MSH-3 is {ack_app}. That looks like Vue IBE, not IS Link.{vip_note} "
            "IS Link stays empty until the ORM reaches the IS Link Listener process. "
            "In IS Link Configuration, match Host to the Listener Host IP and confirm the Listener process is started."
        )
    if peer_kind == "islink":
        return (
            f"ACK MSH-3 is {ack_app}. That looks like IS Link. If Incoming and Error are still empty, "
            "this is the wrong IS Link instance, a date/filter miss, or MSH-5/MSH-6 do not match what that listener accepts."
        )
    who = f" ACK MSH-3 is {ack_app}." if ack_app else ""
    if vip:
        return (
            f"Port {port} is a common Vue HL7 port (HL7 VIP and/or IS Link Listener bind).{who} "
            "The Listeners page is settings, not the inbound queue. Send to that listener's Host IP on this port, "
            "confirm the Listener process is started, then look at Queues & Notifications. "
            "Control Port (often 2112) is not MLLP."
        )
    return (
        f"The ACK is from the TCP peer (often Mirth Connect), not Vue.{who} "
        "If IS Link's incoming queue is empty, put IS Link's Listener bind host and port in Host/Port and send again. "
        "You do not need Mirth for that test."
    )


def _oru_hints(message: str) -> list[str]:
    """Things worth a look in an ORU (result) message. Not a validator."""
    if msh_field(message, 9).split("^", 1)[0].strip().upper() != "ORU":
        return []
    hints: list[str] = []
    segments = _segments(message)
    obx = [seg.split("|") for seg in segments if seg.startswith("OBX|")]
    if not any(seg.startswith("OBR|") for seg in segments):
        hints.append("This is an ORU but has no OBR. A result needs an OBR that says which order it belongs to (OBR-2 / OBR-3).")
    if not obx:
        hints.append("This is an ORU but has no OBX. The result text goes in OBX-5, one line per OBX.")
    obr = next((seg.split("|") for seg in segments if seg.startswith("OBR|")), [])
    obr_status_value = obr[25].split("^", 1)[0].strip().upper() if len(obr) > 25 else ""
    obx_status = {(row[11].split("^", 1)[0].strip().upper() if len(row) > 11 else "") for row in obx}
    if obx and obr_status_value in {"F", "P", "C", "X"} and obx_status - {"", obr_status_value}:
        hints.append(
            f"OBR-25 is {obr_status_value} but OBX-11 differs on some lines. A viewer often shows the OBX status, not the OBR one."
        )
    ids = [row[1] if len(row) > 1 else "" for row in obx]
    if ids and ids != [str(i + 1) for i in range(len(ids))]:
        hints.append("The OBX Set IDs (OBX-1) do not count 1, 2, 3 ... Some receivers use them to keep the lines in order.")
    for number, row in enumerate(obx, start=1):
        value_type = row[2].split("^", 1)[0].strip().upper() if len(row) > 2 else ""
        result = row[5] if len(row) > 5 else ""
        if value_type == "NM" and result:
            try:
                float(result)
            except ValueError:
                hints.append(f"OBX {number} has value type NM (numeric) but OBX-5 is not a number. Use ST or TX for text.")
        if result and not value_type:
            hints.append(f"OBX {number} has a result but no value type in OBX-2 (TX for report text, NM for a number).")
    return hints


def send_wire_hints(message: str, ack: str = "", port: int | None = None) -> list[str]:
    """Likely reasons an ACK AA still leaves PACS unchanged. Not a validator."""
    hints: list[str] = []
    order = orc_order_control(message)
    order_id = order.split("^", 1)[0].strip().upper()
    is_result = msh_field(message, 9).split("^", 1)[0].strip().upper() == "ORU"
    # The IS Link routing advice is about orders going to Vue; a result goes to the hospital information system.
    routing = None if is_result else _routing_hint(message, ack=ack, port=port)
    if routing:
        hints.append(routing)
    has_obr = any(seg.startswith("OBR|") for seg in _segments(message))
    if has_obr and not order and not is_result:
        hints.append(
            "This message has an OBR but no ORC. Many PACS ignore an order change without ORC-1 XO or SC."
        )
    elif order_id == "NW":
        hints.append(
            "ORC-1 is still NW (new). Philips Vue / IS Link uses SC to update an order. Repeating NW is usually ACKed and skipped."
        )
    elif order_id == "XO":
        hints.append(
            "ORC-1 is XO. Philips Vue / IS Link updates an order with ORC-1 SC (NW = new, SC = update, CA = cancel). XO is not in that table, but on one IS Link system it was applied like SC; an engine such as Mirth in front may still ACK it and drop it."
        )
    _, reason = obr_reason(message)
    if reason and " " in reason.split("^", 1)[0] and "^" not in reason:
        hints.append(
            "OBR-31 has a space and no ^. Reason for Study is a CE (id^text). Turn on Reason for Study (OBR-31) under Adjust before sending."
        )
    elif reason and reason.startswith("^"):
        hints.append(
            "OBR-31 has an empty identifier (^text). Many PACS read only the id; on one IS Link system Vue wrote only the id to DICOM, so a ^text reason never arrived. Turn on Reason for Study (OBR-31) under Adjust before sending so it becomes id^text."
        )
    hints.extend(_oru_hints(message))
    status = obr_status(message)
    status_id = status.split("^", 1)[0].strip().upper()
    if status_id in {"COMPLETED", "COMPLETE", "CM"}:
        hints.append(
            f"OBR-25 is {status}. Vue may still skip a finished exam. Set exam status (OBR-25 to SC) under Adjust before sending as a test — that is not the same as ORC-1 SC."
        )
    if order_id == "CA":
        hints.append(
            "ORC-1 is CA (cancel). On one IS Link system a cancelled order still took later updates, and an exam that was already read stayed read. Check the exam in Vue before relying on a cancel."
        )
    obr_fields, reason_value = obr_reason(message)
    if obr_fields and reason_value == "" and order_id in {"SC", "XO"}:
        hints.append(
            "OBR-31 is empty. On one IS Link system an entirely empty OBR-31 did not delete the old reason. To clear it, send ^text (an empty first component with some text)."
        )
    elif reason_value and "^" in reason_value and not reason_value.startswith("^") and reason_value.split("^", 1)[1].strip():
        hints.append(
            "OBR-31 has id^text. On one IS Link system the id went to IS Link and the DICOM tag (07a3,1018); the text stayed in IS Link only (it was not in DICOM)."
        )
    sender_app = msh_field(message, 3)
    receiver_app = msh_field(message, 5)
    if (
        ack.strip()
        and msa_ack_code(ack) in {"AA", "CA"}
        and any(seg.startswith("OBR|") for seg in _segments(message))
        and (sender_app.upper() in {"DICOMM", "ISLINK", "TEST"} or receiver_app.upper() in {"ISLINK", "VUE", "RECVAPP"})
    ):
        hints.append(
            "ACK AA, but MSH-3 to MSH-6 look like defaults. A receiver often ACKs any well-formed result and only files it for the application and facility names it is configured for. Copy MSH-3 to MSH-6 from a real result your system sends, or set them under Adjust before sending."
            if is_result
            else "ACK AA, but MSH-3 to MSH-6 look like defaults. A listener often ACKs any well-formed message and only creates an order for the application and facility names it is configured for. Copy MSH-3 to MSH-6 from a real order your HIS sends, or set them under Adjust before sending."
        )
    return hints


def use_mllp(value: object, default: bool = True) -> bool:
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"0", "false", "off", "no", "raw"}:
        return False
    if text in {"1", "true", "on", "yes", "mllp"}:
        return True
    return default


def send_hl7(
    host: str,
    port: int,
    message: str,
    *,
    timeout: float = 10.0,
    mllp: bool = True,
) -> str:
    """Send ``message`` to ``host:port``. Return the ACK (possibly empty)."""
    payload = encode_hl7(message)
    framed = wrap_mllp(payload) if mllp else payload
    with socket.create_connection((host, port), timeout=timeout) as sock:
        sock.settimeout(timeout)
        sock.sendall(framed)
        chunks = bytearray()
        while True:
            try:
                chunk = sock.recv(4096)
            except (TimeoutError, socket.timeout):
                break
            if not chunk:
                break
            chunks.extend(chunk)
            if mllp and MLLP_END in chunks:
                break
        raw = bytes(chunks)
        return decode_hl7(unwrap_mllp(raw) if mllp else raw)
