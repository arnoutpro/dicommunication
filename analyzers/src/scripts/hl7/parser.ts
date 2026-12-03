import { fieldLabel, segmentName } from './dictionary';

export interface Hl7Component {
  raw: string;
  subcomponents: string[];
}

export interface Hl7Field {
  index: number;
  raw: string;
  label: string;
  repeats: Hl7Component[][];
}

export interface Hl7Segment {
  index: number;
  id: string;
  name: string;
  raw: string;
  fields: Hl7Field[];
}

export interface Hl7ParseIssue {
  severity: 'error' | 'warning' | 'info';
  message: string;
}

export interface Hl7ParsedMessage {
  raw: string;
  segments: Hl7Segment[];
  fieldSeparator: string;
  encoding: {
    component: string;
    repeat: string;
    escape: string;
    subcomponent: string;
  };
  meta: {
    messageType: string;
    triggerEvent: string;
    structure: string;
    controlId: string;
    version: string;
    /** MSH-11: P (production), T (training/test) or D (debugging). */
    processingId: string;
    sendingApp: string;
    sendingFacility: string;
    receivingApp: string;
    receivingFacility: string;
    timestamp: string;
    summary: string;
  };
  issues: Hl7ParseIssue[];
}

function splitRepeats(value: string, repeatSep: string): string[] {
  if (!value) return [''];
  if (!repeatSep) return [value];
  return value.split(repeatSep);
}

function splitComponents(value: string, componentSep: string, subSep: string): Hl7Component[] {
  if (!value) return [{ raw: '', subcomponents: [''] }];
  const parts = componentSep ? value.split(componentSep) : [value];
  return parts.map((part) => ({
    raw: part,
    subcomponents: subSep ? part.split(subSep) : [part],
  }));
}

function normalizeNewlines(input: string): string {
  return input.replace(/\r\n/g, '\r').replace(/\n/g, '\r').trim();
}

/**
 * Split an MLLP wire log into its frames (0x0B … 0x1C 0x0D). Text without framing
 * comes back as a single frame.
 */
export function splitMllpFrames(input: string): string[] {
  const VT = String.fromCharCode(0x0b);
  const FS = String.fromCharCode(0x1c);
  if (!input.includes(FS) && !input.includes(VT)) return [input];
  return input
    .split(FS)
    .map((frame) => frame.replace(new RegExp(`^[\\s${VT}]+`), '').replace(/\r+$/, '').trim())
    .filter((frame) => frame.length > 0);
}

/**
 * Escape HL7 delimiters in free text so it can't split a field (\F\ \S\ \R\ \E\ \T\).
 * Works character by character, so an inserted sequence is never escaped twice.
 */
export function escapeHl7Text(
  text: string,
  enc: { component: string; repeat: string; escape: string; subcomponent: string },
  fieldSeparator: string,
): string {
  const e = enc.escape || '\\';
  const map: [string, string][] = [
    [e, `${e}E${e}`],
    [fieldSeparator, `${e}F${e}`],
    [enc.component, `${e}S${e}`],
    [enc.repeat, `${e}R${e}`],
    [enc.subcomponent, `${e}T${e}`],
  ];
  let out = '';
  for (const ch of text.replace(/[\r\n]+/g, ' ')) {
    const hit = map.find(([c]) => c === ch);
    out += hit ? hit[1] : ch;
  }
  return out;
}

/** Bytes from an \X..\ escape as text: UTF-8 when valid, else Latin-1. */
function hexToText(hex: string): string | null {
  if (!hex || hex.length % 2 !== 0 || !/^[0-9a-f]+$/i.test(hex)) return null;
  const bytes = new Uint8Array(hex.length / 2);
  for (let i = 0; i < bytes.length; i++) bytes[i] = parseInt(hex.slice(i * 2, i * 2 + 2), 16);
  let text: string;
  try {
    text = new TextDecoder('utf-8', { fatal: true }).decode(bytes);
  } catch {
    text = String.fromCharCode(...bytes);
  }
  // Two-byte senders pad with 00 (\X00FC\); a NUL has no place in readable text.
  return text.replace(/\u0000/g, '');
}

/**
 * Turn HL7 escape sequences back into readable text: delimiters (\F\ \S\ \R\ \T\ \E\),
 * hex data (\X0D0A\), and formatting (\.br\ and \.sp n\ become line breaks,
 * \.sk n\ spaces). Highlighting (\H\ \N\), character-set switches (\C..\ \M..\)
 * and the other formatting commands carry no text, so they are dropped. Local
 * escapes (\Z..\) and anything unrecognised or unterminated stay as written.
 * Returns null when the value contains no escape sequence.
 */
export function decodeHl7Escapes(
  value: string,
  enc: { component: string; repeat: string; escape: string; subcomponent: string },
  fieldSeparator: string,
): string | null {
  const e = enc.escape || '\\';
  if (!value.includes(e)) return null;
  const delimiters: Record<string, string> = {
    F: fieldSeparator,
    S: enc.component,
    R: enc.repeat,
    T: enc.subcomponent,
    E: e,
  };
  let out = '';
  let decoded = false;
  let i = 0;
  while (i < value.length) {
    const start = value.indexOf(e, i);
    if (start < 0) break;
    const end = value.indexOf(e, start + 1);
    if (end < 0) break;
    const seq = value.slice(start + 1, end);
    let text: string | null = null;
    if (seq.length === 1 && delimiters[seq] !== undefined) {
      text = delimiters[seq];
    } else if (seq === 'H' || seq === 'N' || /^[CM][0-9A-F]+$/i.test(seq)) {
      text = '';
    } else if (/^X/i.test(seq)) {
      text = hexToText(seq.slice(1));
    } else if (seq.startsWith('.')) {
      const m = /^\.(br|sp|sk|in|ti|fi|nf|ce)(?:\s*([+-]?\d+))?$/i.exec(seq);
      if (m) {
        const cmd = m[1].toLowerCase();
        const n = Math.max(0, Number(m[2] ?? 1));
        text = cmd === 'br' ? '\n' : cmd === 'sp' ? '\n'.repeat(n) : cmd === 'sk' ? ' '.repeat(n) : '';
      }
    }
    if (text === null) {
      // Not a sequence we know: keep the escape character and look again after it.
      out += value.slice(i, start + 1);
      i = start + 1;
      continue;
    }
    out += value.slice(i, start) + text;
    decoded = true;
    i = end + 1;
  }
  return decoded ? out + value.slice(i) : null;
}

/** Strip common MLLP framing if pasted from a wire log. */
export function stripMllp(input: string): string {
  let s = input;
  if (s.charCodeAt(0) === 0x0b) s = s.slice(1);
  if (s.includes(String.fromCharCode(0x1c))) {
    s = s.split(String.fromCharCode(0x1c))[0] ?? s;
  }
  return s.replace(/\u000d$/, '');
}

export function parseHl7(input: string): Hl7ParsedMessage | null {
  const issues: Hl7ParseIssue[] = [];
  const cleaned = stripMllp(normalizeNewlines(input));
  if (!cleaned) return null;

  const lines = cleaned.split('\r').map((l) => l.trim()).filter(Boolean);
  if (!lines.length) return null;

  const mshLine = lines.find((l) => l.startsWith('MSH')) ?? lines[0];
  const hasValidMsh = mshLine.startsWith('MSH') && mshLine.length >= 4;
  if (!hasValidMsh) {
    issues.push({ severity: 'error', message: 'Message must start with an MSH segment.' });
  }

  // Only trust charAt(3) as the field separator once we know this is really an MSH
  // segment — otherwise a malformed paste can derive a bogus separator from unrelated
  // text and corrupt every downstream field split. Fall back to the HL7 default.
  const fieldSeparator = hasValidMsh ? mshLine.charAt(3) : '|';
  const encodingRaw = mshLine.split(fieldSeparator)[1] ?? '^~\\&';
  const encoding = {
    component: encodingRaw.charAt(0) || '^',
    repeat: encodingRaw.charAt(1) || '~',
    escape: encodingRaw.charAt(2) || '\\',
    subcomponent: encodingRaw.charAt(3) || '&',
  };

  const segments: Hl7Segment[] = lines.map((raw, index) => {
    const id = raw.slice(0, 3);
    let fieldValues: string[];

    if (id === 'MSH') {
      // MSH-1 is the separator itself; remaining fields follow.
      const rest = raw.slice(4).split(fieldSeparator);
      fieldValues = [fieldSeparator, ...rest];
    } else {
      fieldValues = raw.split(fieldSeparator);
      // fieldValues[0] is segment id; real fields start at index 1 in HL7 numbering
    }

    const fields: Hl7Field[] = [];
    if (id === 'MSH') {
      fieldValues.forEach((value, i) => {
        const fieldIndex = i + 1;
        const repeats = splitRepeats(value, encoding.repeat).map((rep) =>
          splitComponents(rep, encoding.component, encoding.subcomponent),
        );
        fields.push({
          index: fieldIndex,
          raw: value,
          label: fieldLabel('MSH', fieldIndex),
          repeats,
        });
      });
    } else {
      fieldValues.slice(1).forEach((value, i) => {
        const fieldIndex = i + 1;
        const repeats = splitRepeats(value, encoding.repeat).map((rep) =>
          splitComponents(rep, encoding.component, encoding.subcomponent),
        );
        fields.push({
          index: fieldIndex,
          raw: value,
          label: fieldLabel(id, fieldIndex),
          repeats,
        });
      });
    }

    return {
      index,
      id,
      name: segmentName(id),
      raw,
      fields,
    };
  });

  const msh = segments.find((s) => s.id === 'MSH');
  const get = (n: number) => msh?.fields.find((f) => f.index === n)?.raw ?? '';
  const messageTypeField = get(9);
  const [messageType = '', triggerEvent = '', structure = ''] = messageTypeField.split(encoding.component);
  const controlId = get(10);
  const version = get(12);

  const typeKey = [messageType, triggerEvent].filter(Boolean).join('^');
  const summary = buildSummary(typeKey, segments, encoding.component);

  return {
    raw: cleaned,
    segments,
    fieldSeparator,
    encoding,
    meta: {
      messageType,
      triggerEvent,
      structure,
      controlId,
      version,
      processingId: get(11).split(encoding.component)[0] ?? '',
      sendingApp: get(3),
      sendingFacility: get(4),
      receivingApp: get(5),
      receivingFacility: get(6),
      timestamp: get(7),
      summary,
    },
    issues,
  };
}

function fieldValue(segment: Hl7Segment | undefined, index: number): string {
  return segment?.fields.find((f) => f.index === index)?.raw ?? '';
}

export interface Hl7Accession {
  value: string;
  /** Where it was found, e.g. "IPC-1", "OBR-18" or "OBR-3". */
  source: string;
  /** True for the IHE locations (IPC-1, OBR-18); false for the older filler-order fallback. */
  ihe: boolean;
}

const isEmptyField = (raw: string) => /^[\^~&\s]*$/.test(raw);

/**
 * The accession number as IHE Radiology places it: IPC-1 (HL7 v2.5.1 option),
 * else OBR-18 (v2.3.1). Many sites still send it as the filler order number, so
 * ORC-3 / OBR-3 stay as a last resort, labelled as such.
 */
export function findAccession(segments: Hl7Segment[], componentSep = '^'): Hl7Accession | null {
  const get = (id: string, index: number) => {
    const raw = segments.find((s) => s.id === id)?.fields.find((f) => f.index === index)?.raw?.trim() ?? '';
    return isEmptyField(raw) ? '' : raw;
  };
  const candidates: Array<[string, string, number, boolean, boolean]> = [
    ['IPC', 'IPC-1', 1, true, true],
    ['OBR', 'OBR-18', 18, true, false],
    ['OBR', 'OBR-3', 3, false, true],
    ['ORC', 'ORC-3', 3, false, true],
  ];
  for (const [seg, source, index, ihe, isEi] of candidates) {
    const raw = get(seg, index);
    if (!raw) continue;
    const value = (isEi ? raw.split(componentSep)[0] : raw).trim();
    if (value) return { value, source, ihe };
  }
  return null;
}

const ORDER_CONTROL_LABELS: Record<string, string> = {
  NW: 'new order',
  XO: 'change order',
  CA: 'cancel order',
  OC: 'order canceled',
  SC: 'status change',
  RE: 'observations to follow',
  RU: 'replaced unsolicited',
};

const ACK_LABELS: Record<string, string> = {
  AA: 'application accept',
  AE: 'application error',
  AR: 'application reject',
  CA: 'commit accept',
  CE: 'commit error',
  CR: 'commit reject',
};

function formatPersonName(raw: string): string {
  if (!raw) return '';
  const [family = '', given = '', middle = ''] = raw.split('^');
  return [given, middle, family].filter(Boolean).join(' ').replace(/\s+/g, ' ').trim();
}

function buildSummary(typeKey: string, segments: Hl7Segment[], componentSep: string): string {
  const pid = segments.find((s) => s.id === 'PID');
  const obr = segments.find((s) => s.id === 'OBR');
  const orc = segments.find((s) => s.id === 'ORC');
  const msa = segments.find((s) => s.id === 'MSA');
  const mrg = segments.find((s) => s.id === 'MRG');
  const sch = segments.find((s) => s.id === 'SCH');
  const ft1 = segments.find((s) => s.id === 'FT1');

  const patientId = fieldValue(pid, 3).split(componentSep)[0] || '';
  const patientName = formatPersonName(fieldValue(pid, 5));
  const accession = findAccession(segments, componentSep)?.value ?? '';
  const orderControl = fieldValue(orc, 1);
  const procedure = fieldValue(obr, 4).split(componentSep).slice(0, 2).filter(Boolean).join(' — ');
  const ackCode = fieldValue(msa, 1);
  const resultStatus = fieldValue(obr, 25);
  const victim = fieldValue(mrg, 1).split(componentSep)[0] || '';

  const who = [patientName, patientId ? `MRN ${patientId}` : ''].filter(Boolean).join(' · ');
  const bits: string[] = [];

  const push = (s: string | false | undefined) => {
    if (s) bits.push(s);
  };

  if (typeKey.startsWith('ORM')) {
    push(`Radiology / clinical order ${typeKey}`);
    push(orderControl ? `${orderControl}${ORDER_CONTROL_LABELS[orderControl] ? ` (${ORDER_CONTROL_LABELS[orderControl]})` : ''}` : '');
    push(accession ? `accession ${accession}` : '');
    push(procedure || '');
    push(who || '');
    return bits.join(' · ') || `Order message ${typeKey}`;
  }

  if (typeKey.startsWith('ORU')) {
    push(`Observation result ${typeKey}`);
    push(resultStatus ? `status ${resultStatus}` : '');
    push(accession ? `accession ${accession}` : '');
    push(procedure || '');
    push(who || '');
    return bits.join(' · ') || `Result message ${typeKey}`;
  }

  if (typeKey.startsWith('ADT')) {
    const adtLabels: Record<string, string> = {
      'ADT^A01': 'Admit / visit notification',
      'ADT^A04': 'Register a patient',
      'ADT^A08': 'Update patient information',
      'ADT^A28': 'Add person information',
      'ADT^A31': 'Update person information',
      'ADT^A40': 'Merge patient — patient identifier list',
    };
    push(adtLabels[typeKey] || `Patient admin event ${typeKey}`);
    if (typeKey === 'ADT^A40') {
      push(who ? `survivor ${who}` : '');
      push(victim ? `victim ${victim}` : '');
    } else {
      push(who || '');
    }
    return bits.join(' · ');
  }

  if (typeKey.startsWith('ACK') || typeKey === 'ACK') {
    const meaning = ackCode ? ACK_LABELS[ackCode] || ackCode : 'acknowledgment';
    push(`Acknowledgment ${ackCode || ''}`.trim());
    push(meaning);
    push(fieldValue(msa, 2) ? `echoes control ID ${fieldValue(msa, 2)}` : '');
    push(fieldValue(msa, 3) || '');
    return bits.join(' · ') || 'Acknowledgment';
  }

  if (typeKey.startsWith('SIU')) {
    push(`Schedule message ${typeKey}`);
    push(fieldValue(sch, 1) ? `placer ${fieldValue(sch, 1)}` : '');
    push(fieldValue(sch, 2) ? `filler ${fieldValue(sch, 2)}` : '');
    push(who || '');
    return bits.join(' · ');
  }

  if (typeKey.startsWith('DFT')) {
    push(`Financial transaction ${typeKey}`);
    push(fieldValue(ft1, 7) || '');
    push(who || '');
    return bits.join(' · ');
  }

  return typeKey
    ? `HL7 v2 ${typeKey}${who ? ` · ${who}` : ''}`
    : 'HL7 v2 message';
}

export function getPidAccession(parsed: Hl7ParsedMessage): { patientId: string; accession: string; patientName: string } {
  const pid = parsed.segments.find((s) => s.id === 'PID');
  const obr = parsed.segments.find((s) => s.id === 'OBR');
  const orc = parsed.segments.find((s) => s.id === 'ORC');
  const sep = parsed.encoding.component;
  return {
    patientId: (fieldValue(pid, 3).split(sep)[0] || '').trim(),
    accession: findAccession(parsed.segments, sep)?.value ?? '',
    patientName: fieldValue(pid, 5),
  };
}
