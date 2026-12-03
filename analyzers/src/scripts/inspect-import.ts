/** Client-side Inspect CSV/JSON import. Nothing is uploaded. */

import { flattenFhirPaths } from './fhir/flatten';

export type AnalyzerTarget = 'hl7' | 'fhir';

export type ImportKind = 'csv' | 'json' | 'raw';

export type ImportErrorCode =
  | 'empty'
  | 'unrecognized'
  | 'wrong-tool-fhir'
  | 'wrong-tool-hl7'
  | 'rebuild-failed';

export type ImportOutcome =
  | { ok: true; message: string; kind: ImportKind }
  | { ok: false; code: ImportErrorCode };

const HL7_HEADERS = new Set(['segmentindex', 'segment', 'hl7tag', 'value']);
const FHIR_HEADERS = new Set(['path', 'value']);

function stripBom(text: string): string {
  return text.replace(/^\uFEFF/, '');
}

function normHeader(value: string): string {
  return value.trim().toLowerCase().replace(/[\s_-]+/g, '');
}

function looksLikeHl7Raw(text: string): boolean {
  const t = text.trimStart();
  return t.startsWith('MSH') || t.startsWith('\u000bMSH');
}

function isObj(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

/** RFC 4180-ish CSV parser. */
export function parseCsvTable(text: string, delimiter: string): string[][] {
  const rows: string[][] = [];
  let row: string[] = [];
  let cell = '';
  let i = 0;
  let inQuotes = false;
  const src = stripBom(text).replace(/\r\n/g, '\n').replace(/\r/g, '\n');

  while (i < src.length) {
    const ch = src[i];
    if (inQuotes) {
      if (ch === '"') {
        if (src[i + 1] === '"') {
          cell += '"';
          i += 2;
          continue;
        }
        inQuotes = false;
        i += 1;
        continue;
      }
      cell += ch;
      i += 1;
      continue;
    }
    if (ch === '"') {
      inQuotes = true;
      i += 1;
      continue;
    }
    if (ch === delimiter) {
      row.push(cell);
      cell = '';
      i += 1;
      continue;
    }
    if (ch === '\n') {
      row.push(cell);
      cell = '';
      if (row.some((c) => c.trim() !== '')) rows.push(row);
      row = [];
      i += 1;
      continue;
    }
    cell += ch;
    i += 1;
  }
  row.push(cell);
  if (row.some((c) => c.trim() !== '')) rows.push(row);
  return rows;
}

function delimiterScore(header: string[]): number {
  const names = new Set(header.map(normHeader).filter(Boolean));
  let score = names.size;
  if (names.has('hl7tag') && names.has('segmentindex')) score += 8;
  if (names.has('path') && names.has('value')) score += 6;
  return score;
}

export function parseCsvRecords(text: string): Record<string, string>[] | null {
  const candidates: Array<{ delimiter: string; rows: string[][] }> = [',', ';', '\t'].map((delimiter) => ({
    delimiter,
    rows: parseCsvTable(text, delimiter),
  }));
  candidates.sort((a, b) => {
    const ha = a.rows[0] ? delimiterScore(a.rows[0]) : 0;
    const hb = b.rows[0] ? delimiterScore(b.rows[0]) : 0;
    if (hb !== ha) return hb - ha;
    return (b.rows[0]?.length ?? 0) - (a.rows[0]?.length ?? 0);
  });
  const best = candidates[0];
  if (!best?.rows.length || (best.rows[0]?.length ?? 0) < 2) return null;
  const headers = best.rows[0].map(normHeader);
  if (!headers.some(Boolean)) return null;
  const records: Record<string, string>[] = [];
  for (const row of best.rows.slice(1)) {
    if (!row.some((c) => c.trim() !== '')) continue;
    const rec: Record<string, string> = {};
    headers.forEach((key, i) => {
      if (key) rec[key] = row[i] ?? '';
    });
    records.push(rec);
  }
  return records.length ? records : null;
}

function csvKind(records: Record<string, string>[]): 'hl7' | 'fhir' | null {
  const keys = new Set(Object.keys(records[0] ?? {}));
  const hl7Hits = [...HL7_HEADERS].filter((k) => keys.has(k)).length;
  const fhirHits = [...FHIR_HEADERS].filter((k) => keys.has(k)).length;
  if (keys.has('hl7tag') || keys.has('segmentindex')) return 'hl7';
  if (keys.has('path') && keys.has('value') && !keys.has('hl7tag')) return 'fhir';
  if (hl7Hits >= 3) return 'hl7';
  if (fhirHits >= 2) return 'fhir';
  return null;
}

function parseHl7Tag(tag: string): { id: string; field: number } | null {
  const m = tag.trim().match(/^([A-Z][A-Z0-9]{2})-(\d+)$/i);
  if (!m) return null;
  return { id: m[1].toUpperCase(), field: Number(m[2]) };
}

export function er7FromInspectRecords(records: Record<string, string>[]): string | null {
  type Group = { id: string; fields: Map<number, string> };
  const groups = new Map<number, Group>();
  const order: number[] = [];

  for (const rec of records) {
    const tag = parseHl7Tag(rec.hl7tag || rec.tag || '');
    const idx = Number(rec.segmentindex || rec.index);
    if (!tag || !Number.isFinite(idx) || idx < 1) continue;
    if (!groups.has(idx)) {
      const id = (rec.segment || tag.id).trim().toUpperCase().slice(0, 3) || tag.id;
      groups.set(idx, { id, fields: new Map() });
      order.push(idx);
    }
    groups.get(idx)!.fields.set(tag.field, rec.value ?? '');
  }

  if (!groups.size) return null;
  order.sort((a, b) => a - b);

  const msh = [...groups.values()].find((g) => g.id === 'MSH');
  const sepRaw = msh?.fields.get(1) || '|';
  const sep = sepRaw.length === 1 ? sepRaw : '|';

  const lines = order.map((idx) => {
    const g = groups.get(idx)!;
    if (g.id === 'MSH') {
      const max = Math.max(2, ...g.fields.keys());
      const rest: string[] = [];
      for (let i = 2; i <= max; i += 1) rest.push(g.fields.get(i) ?? '');
      return `MSH${sep}${rest.join(sep)}`;
    }
    const max = Math.max(0, ...g.fields.keys());
    const rest: string[] = [];
    for (let i = 1; i <= max; i += 1) rest.push(g.fields.get(i) ?? '');
    return rest.length ? `${g.id}${sep}${rest.join(sep)}` : g.id;
  });

  return lines.some((line) => line.startsWith('MSH')) ? lines.join('\r') : null;
}

function tokenizePath(path: string): Array<string | number> {
  const tokens: Array<string | number> = [];
  const re = /([^[.\]]+)|\[(\d+)\]/g;
  let m: RegExpExecArray | null;
  while ((m = re.exec(path))) {
    if (m[1]) tokens.push(m[1]);
    else if (m[2] !== undefined) tokens.push(Number(m[2]));
  }
  return tokens;
}

function coerceFhirValue(path: string, raw: string): unknown {
  const value = raw ?? '';
  const trimmed = value.trim();
  if (path === 'resourceType' || path === 'id' || /(^|\.)id$/.test(path)) return value;
  if (trimmed === '' || trimmed === '—' || trimmed === '-') return null;
  if (trimmed === '[]') return [];
  if (trimmed === '{}') return {};
  if (trimmed === 'true') return true;
  if (trimmed === 'false') return false;
  if (trimmed === 'null') return null;
  if (trimmed.startsWith('(narrative')) return undefined;
  const labeledRef = trimmed.match(/^(.*) \(([A-Za-z][A-Za-z0-9]+\/[^)]+)\)$/);
  if (labeledRef) return { display: labeledRef[1], reference: labeledRef[2] };
  const refOnly = trimmed.match(/^([A-Za-z][A-Za-z0-9]+\/[A-Za-z0-9._-]+)$/);
  if (refOnly && (path.includes('subject') || path.includes('reference') || path.endsWith('.actor'))) {
    return { reference: refOnly[1] };
  }
  if (/^-?(0|[1-9]\d*)(\.\d+)?$/.test(trimmed) && !/^0\d/.test(trimmed) && trimmed.length < 16) {
    return Number(trimmed);
  }
  return value;
}

function setAtPath(root: Record<string, unknown>, path: string, value: unknown): void {
  const tokens = tokenizePath(path);
  if (!tokens.length) return;
  let cursor: unknown = root;
  for (let i = 0; i < tokens.length - 1; i += 1) {
    const token = tokens[i];
    const next = tokens[i + 1];
    const nextIsIndex = typeof next === 'number';
    if (typeof token === 'number') {
      if (!Array.isArray(cursor)) return;
      if (cursor[token] == null) cursor[token] = nextIsIndex ? [] : {};
      cursor = cursor[token];
      continue;
    }
    if (!isObj(cursor) && !Array.isArray(cursor)) return;
    const holder = cursor as Record<string, unknown>;
    if (nextIsIndex) {
      if (!Array.isArray(holder[token])) holder[token] = [];
    } else if (!isObj(holder[token])) {
      holder[token] = {};
    }
    cursor = holder[token];
  }
  const last = tokens[tokens.length - 1];
  if (typeof last === 'number') {
    if (!Array.isArray(cursor)) return;
    cursor[last] = value;
    return;
  }
  if (!isObj(cursor)) return;
  cursor[last] = value;
}

export function fhirJsonFromInspectRecords(records: Record<string, string>[]): string | null {
  const root: Record<string, unknown> = {};
  const rows = records
    .map((rec) => ({ path: (rec.path || '').trim(), value: rec.value ?? '' }))
    .filter((r) => r.path && r.path !== '$');
  rows.sort((a, b) => tokenizePath(a.path).length - tokenizePath(b.path).length);
  for (const row of rows) {
    const coerced = coerceFhirValue(row.path, row.value);
    if (coerced === undefined) continue;
    setAtPath(root, row.path, coerced);
  }
  if (typeof root.resourceType !== 'string' || !root.resourceType) return null;
  try {
    return `${JSON.stringify(root, null, 2)}\n`;
  } catch {
    return null;
  }
}

function recordsFromUnknown(data: unknown): Record<string, string>[] | null {
  if (Array.isArray(data)) {
    if (!data.length) return null;
    if (Array.isArray(data[0])) {
      const table = data as string[][];
      const headers = (table[0] ?? []).map(normHeader);
      return table.slice(1).map((row) => {
        const rec: Record<string, string> = {};
        headers.forEach((key, i) => {
          if (key) rec[key] = String(row[i] ?? '');
        });
        return rec;
      });
    }
    if (isObj(data[0])) {
      return (data as Record<string, unknown>[]).map((row) => {
        const rec: Record<string, string> = {};
        for (const [k, v] of Object.entries(row)) rec[normHeader(k)] = v == null ? '' : String(v);
        return rec;
      });
    }
  }
  if (isObj(data) && Array.isArray(data.rows)) return recordsFromUnknown(data.rows);
  return null;
}

function jsonLooksLikeFhir(data: unknown): boolean {
  return isObj(data) && typeof data.resourceType === 'string' && data.resourceType.length > 0;
}

function jsonLooksLikeHl7Wrapper(data: unknown): string | null {
  if (!isObj(data)) return null;
  for (const key of ['raw', 'message', 'er7', 'hl7']) {
    const v = data[key];
    if (typeof v === 'string' && looksLikeHl7Raw(v)) return v;
  }
  return null;
}

/** Overlay Overview Value edits onto the exported resource; unchanged paths stay lossless. */
function applyEditedFhirRows(resource: unknown, records: Record<string, string>[]): unknown {
  if (!isObj(resource)) return resource;
  let copy: Record<string, unknown>;
  try {
    copy = JSON.parse(JSON.stringify(resource)) as Record<string, unknown>;
  } catch {
    return resource;
  }
  const current = new Map(flattenFhirPaths(copy).map((row) => [row.path, row.value]));
  for (const rec of records) {
    const path = (rec.path || '').trim();
    if (!path || path === '$') continue;
    const next = rec.value ?? '';
    if (current.get(path) === next) continue;
    const coerced = coerceFhirValue(path, next);
    if (coerced === undefined) continue;
    setAtPath(copy, path, coerced);
  }
  return copy;
}

/**
 * Best guess at what a pasted text is, so each analyzer can point people at the
 * other one instead of stacking parse errors. Only says "hl7" or "fhir" when sure.
 */
export function detectPastedFormat(text: string): 'hl7' | 'fhir' | null {
  const src = stripBom(text).trim();
  if (!src) return null;
  if (looksLikeHl7Raw(src) || /(^|[\r\n])MSH\|/.test(src)) return 'hl7';
  if (src.startsWith('{')) {
    try {
      if (jsonLooksLikeFhir(JSON.parse(src))) return 'fhir';
    } catch {
      // Half-pasted JSON still counts when it names a resourceType.
    }
    if (/"resourceType"\s*:/.test(src)) return 'fhir';
  }
  if (src.startsWith('<') && /xmlns\s*=\s*["']http:\/\/hl7\.org\/fhir["']/.test(src)) return 'fhir';
  return null;
}

export function importInspectText(text: string, target: AnalyzerTarget): ImportOutcome {
  const src = stripBom(text).trim();
  if (!src) return { ok: false, code: 'empty' };

  try {
    const data = JSON.parse(src) as unknown;
    const records = recordsFromUnknown(data);
    const tableKind = records ? csvKind(records) : null;

    // Inspect JSON: prefer edited table rows over the original snapshot.
    if (tableKind === 'hl7') {
      if (target !== 'hl7') return { ok: false, code: 'wrong-tool-hl7' };
      const message = er7FromInspectRecords(records!);
      if (message) return { ok: true, kind: 'json', message };
    }

    if (jsonLooksLikeFhir(data)) {
      if (target !== 'fhir') return { ok: false, code: 'wrong-tool-fhir' };
      return { ok: true, kind: 'json', message: `${JSON.stringify(data, null, 2)}\n` };
    }
    if (isObj(data) && jsonLooksLikeFhir(data.resource)) {
      if (target !== 'fhir') return { ok: false, code: 'wrong-tool-fhir' };
      const resource =
        tableKind === 'fhir' ? applyEditedFhirRows(data.resource, records!) : data.resource;
      return { ok: true, kind: 'json', message: `${JSON.stringify(resource, null, 2)}\n` };
    }

    if (tableKind === 'fhir') {
      if (target !== 'fhir') return { ok: false, code: 'wrong-tool-fhir' };
      const message = fhirJsonFromInspectRecords(records!);
      return message ? { ok: true, kind: 'json', message } : { ok: false, code: 'rebuild-failed' };
    }

    const wrapped = jsonLooksLikeHl7Wrapper(data);
    if (wrapped) {
      if (target !== 'hl7') return { ok: false, code: 'wrong-tool-hl7' };
      return { ok: true, kind: 'json', message: wrapped };
    }
    if (isObj(data) && target === 'fhir') {
      return { ok: true, kind: 'json', message: `${JSON.stringify(data, null, 2)}\n` };
    }
    return { ok: false, code: 'unrecognized' };
  } catch {
    // not JSON
  }

  const records = parseCsvRecords(src);
  if (records) {
    const kind = csvKind(records);
    if (kind === 'hl7') {
      if (target !== 'hl7') return { ok: false, code: 'wrong-tool-hl7' };
      const message = er7FromInspectRecords(records);
      return message ? { ok: true, kind: 'csv', message } : { ok: false, code: 'rebuild-failed' };
    }
    if (kind === 'fhir') {
      if (target !== 'fhir') return { ok: false, code: 'wrong-tool-fhir' };
      const message = fhirJsonFromInspectRecords(records);
      return message ? { ok: true, kind: 'csv', message } : { ok: false, code: 'rebuild-failed' };
    }
  }

  if (looksLikeHl7Raw(src)) {
    if (target !== 'hl7') return { ok: false, code: 'wrong-tool-hl7' };
    return { ok: true, kind: 'raw', message: src };
  }

  return { ok: false, code: 'unrecognized' };
}
