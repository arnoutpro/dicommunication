import { fieldLabel } from './dictionary';
import { findAccession, parseHl7, type Hl7ParsedMessage } from './parser';

export type DiffKind = 'same' | 'changed' | 'only-a' | 'only-b';

export interface DiffRow {
  key: string;
  kind: DiffKind;
  a: string;
  b: string;
  /** Plain-language field description from the dictionary. */
  label: string;
}

function describeKey(key: string): string {
  const m = /^([A-Z0-9]{2,3})-(\d+)$/.exec(key);
  if (!m) return key;
  return fieldLabel(m[1]!, Number(m[2]));
}

export interface DiffResult {
  rows: DiffRow[];
  summary: {
    changed: number;
    onlyA: number;
    onlyB: number;
    same: number;
  };
  metaHints: string[];
  /** When one side is an ACK for the other: the checks that decide whether it answers it. */
  replyChecks?: ReplyCheck[];
}

export interface ReplyCheck {
  label: string;
  ok: boolean;
  detail: string;
}

function fieldMap(parsed: Hl7ParsedMessage): Map<string, string> {
  const map = new Map<string, string>();
  // Distinct non-empty values seen so far per field key, for repeated segment
  // types (e.g. multiple OBX segments sharing the same OBX-5 field index).
  const seenValues = new Map<string, Set<string>>();

  for (const seg of parsed.segments) {
    for (const field of seg.fields) {
      const key = `${seg.id}-${field.index}`;
      const value = field.raw;
      if (!value.trim()) {
        // Only use an empty value to seed the key — never let it hide a real
        // value recorded by an earlier occurrence of a repeated segment.
        if (!map.has(key)) map.set(key, value);
        continue;
      }
      const bucket = seenValues.get(key) ?? new Set<string>();
      if (!bucket.has(value)) {
        bucket.add(value);
        seenValues.set(key, bucket);
        // Combine distinct values from every occurrence so a later repeat's
        // value is never silently dropped from the diff.
        map.set(key, [...bucket].join('; '));
      }
    }
    map.set(`${seg.id}@${seg.index}`, seg.raw);
  }
  return map;
}

function interestingKeys(a: Hl7ParsedMessage, b: Hl7ParsedMessage): string[] {
  const keys = new Set<string>();
  const watch = [
    'MSH-3',
    'MSH-4',
    'MSH-5',
    'MSH-6',
    'MSH-7',
    'MSH-9',
    'MSH-10',
    'MSH-12',
    'PID-3',
    'PID-5',
    'ORC-1',
    'ORC-2',
    'ORC-3',
    'OBR-2',
    'OBR-3',
    'OBR-4',
    'OBR-18',
    'OBR-25',
    'MSA-1',
    'MSA-2',
    'MSA-3',
    'OBX-5',
    'OBX-11',
    'MRG-1',
  ];
  for (const k of watch) keys.add(k);

  // Also include any field that differs across full segment dumps
  const ma = fieldMap(a);
  const mb = fieldMap(b);
  for (const k of ma.keys()) {
    if (/^[A-Z0-9]{2,3}-\d+$/.test(k)) keys.add(k);
  }
  for (const k of mb.keys()) {
    if (/^[A-Z0-9]{2,3}-\d+$/.test(k)) keys.add(k);
  }
  return [...keys].sort((x, y) => x.localeCompare(y, undefined, { numeric: true }));
}

/** MSA-2 of a response message (ACK, ORR, …), or null when there is no MSA segment. */
function msaControlId(parsed: Hl7ParsedMessage): string | null {
  const msa = parsed.segments.find((s) => s.id === 'MSA');
  if (!msa) return null;
  return msa.fields.find((f) => f.index === 2)?.raw.trim() ?? '';
}

interface AckPairing {
  ackSide: 'A' | 'B';
  echoed: string;
  original: string;
}

/**
 * When exactly one side is a response (has MSA), its MSH-10 is its own control ID
 * and is expected to differ; what must match is its MSA-2 against the other side's MSH-10.
 */
function ackPairing(a: Hl7ParsedMessage, b: Hl7ParsedMessage): AckPairing | null {
  const aMsa = msaControlId(a);
  const bMsa = msaControlId(b);
  if (aMsa !== null && bMsa === null) return { ackSide: 'A', echoed: aMsa, original: b.meta.controlId || '' };
  if (bMsa !== null && aMsa === null) return { ackSide: 'B', echoed: bMsa, original: a.meta.controlId || '' };
  return null;
}

function metaHints(a: Hl7ParsedMessage, b: Hl7ParsedMessage, pairing: AckPairing | null): string[] {
  const hints: string[] = [];
  if (pairing) {
    const orig = pairing.ackSide === 'A' ? 'B' : 'A';
    if (!pairing.echoed) {
      hints.push(`${pairing.ackSide} MSA-2 is empty — it should echo ${orig} MSH-10 (${pairing.original || '—'})`);
    } else if (pairing.echoed !== pairing.original) {
      hints.push(
        `ACK control ID mismatch: ${pairing.ackSide} MSA-2=${pairing.echoed} · ${orig} MSH-10=${pairing.original || '—'}`,
      );
    }
  } else if (a.meta.controlId && b.meta.controlId && a.meta.controlId !== b.meta.controlId) {
    hints.push(`Control ID mismatch: A=${a.meta.controlId} · B=${b.meta.controlId}`);
  }
  const aPid = a.segments.find((s) => s.id === 'PID')?.fields.find((f) => f.index === 3)?.raw || '';
  const bPid = b.segments.find((s) => s.id === 'PID')?.fields.find((f) => f.index === 3)?.raw || '';
  if (aPid && bPid && aPid !== bPid) {
    hints.push(`PID-3 mismatch: A=${aPid} · B=${bPid}`);
  }
  const aAcc = findAccession(a.segments, a.encoding.component)?.value ?? '';
  const bAcc = findAccession(b.segments, b.encoding.component)?.value ?? '';
  if (aAcc && bAcc && aAcc !== bAcc) {
    hints.push(`Accession mismatch: A=${aAcc} · B=${bAcc}`);
  }
  const aType = [a.meta.messageType, a.meta.triggerEvent].filter(Boolean).join('^');
  const bType = [b.meta.messageType, b.meta.triggerEvent].filter(Boolean).join('^');
  if (!pairing && aType && bType && aType !== bType) {
    hints.push(`Message type differs: A=${aType} · B=${bType}`);
  }
  return hints;
}

/**
 * Field-level educational diff between two HL7 messages.
 */
export function diffHl7(rawA: string, rawB: string): DiffResult | null {
  const a = parseHl7(rawA);
  const b = parseHl7(rawB);
  if (!a || !b) return null;

  const ma = fieldMap(a);
  const mb = fieldMap(b);
  const keys = interestingKeys(a, b);
  const pairing = ackPairing(a, b);
  const rows: DiffRow[] = [];

  if (pairing) {
    // An ACK carries its own MSH-10; compare its MSA-2 echo against the original's MSH-10 instead.
    const ackVal = pairing.echoed || '—';
    const origVal = pairing.original || '—';
    rows.push({
      key: pairing.ackSide === 'A' ? 'MSA-2 ↔ MSH-10' : 'MSH-10 ↔ MSA-2',
      kind: pairing.echoed && pairing.echoed === pairing.original ? 'same' : 'changed',
      a: pairing.ackSide === 'A' ? ackVal : origVal,
      b: pairing.ackSide === 'A' ? origVal : ackVal,
      label: 'ACK echo of the original Message Control ID',
    });
  }

  for (const key of keys) {
    if (pairing && key === 'MSH-10') continue;
    const av = ma.get(key) ?? '';
    const bv = mb.get(key) ?? '';
    if (!av && !bv) continue;
    let kind: DiffKind = 'same';
    if (av && !bv) kind = 'only-a';
    else if (!av && bv) kind = 'only-b';
    else if (av !== bv) kind = 'changed';
    // Skip identical empty-ish noise for non-watch keys unless changed
    if (kind === 'same' && !['MSH-9', 'MSH-10', 'PID-3', 'ORC-3', 'OBR-3', 'OBR-18', 'MSA-2'].includes(key)) {
      continue;
    }
    rows.push({
      key,
      kind,
      a: av || '—',
      b: bv || '—',
      label: describeKey(key),
    });
  }

  // Prefer showing differences first
  rows.sort((x, y) => {
    const rank = { changed: 0, 'only-a': 1, 'only-b': 2, same: 3 } as const;
    return rank[x.kind] - rank[y.kind] || x.key.localeCompare(y.key, undefined, { numeric: true });
  });

  const summary = {
    changed: rows.filter((r) => r.kind === 'changed').length,
    onlyA: rows.filter((r) => r.kind === 'only-a').length,
    onlyB: rows.filter((r) => r.kind === 'only-b').length,
    same: rows.filter((r) => r.kind === 'same').length,
  };

  return { rows, summary, metaHints: metaHints(a, b, pairing), replyChecks: pairing ? replyChecks(a, b, pairing) : undefined };
}

/** Does the ACK actually answer the original? The four things a receiver checks. */
function replyChecks(a: Hl7ParsedMessage, b: Hl7ParsedMessage, pairing: AckPairing): ReplyCheck[] {
  const ack = pairing.ackSide === 'A' ? a.meta : b.meta;
  const orig = pairing.ackSide === 'A' ? b.meta : a.meta;
  const same = (x: string, y: string) => (x || '') === (y || '');
  return [
    {
      label: 'MSA-2 echoes MSH-10',
      ok: Boolean(pairing.echoed) && pairing.echoed === pairing.original,
      detail: `ACK MSA-2 ${pairing.echoed || '—'} · original MSH-10 ${pairing.original || '—'}`,
    },
    {
      label: 'MSH-11 processing ID matches',
      ok: same(ack.processingId, orig.processingId),
      detail: `ACK ${ack.processingId || '—'} · original ${orig.processingId || '—'}`,
    },
    {
      label: 'MSH-12 version matches',
      ok: same(ack.version, orig.version),
      detail: `ACK ${ack.version || '—'} · original ${orig.version || '—'}`,
    },
    {
      label: 'Sender and receiver swapped',
      ok: same(ack.sendingApp, orig.receivingApp) && same(ack.receivingApp, orig.sendingApp),
      detail: `ACK ${ack.sendingApp || '—'} → ${ack.receivingApp || '—'} · original ${orig.sendingApp || '—'} → ${orig.receivingApp || '—'}`,
    },
  ];
}
