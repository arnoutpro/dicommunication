export type FhirDiffKind = 'added' | 'removed' | 'changed' | 'same';

export interface FhirDiffRow {
  path: string;
  kind: FhirDiffKind;
  a: string;
  b: string;
}

export interface FhirDiffResult {
  rows: FhirDiffRow[];
  added: number;
  removed: number;
  changed: number;
  same: number;
}

function isObj(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

function flatten(value: unknown, path: string, out: Map<string, string>): void {
  if (value === null || value === undefined) {
    out.set(path || '$', 'null');
    return;
  }
  if (Array.isArray(value)) {
    if (value.length === 0) {
      out.set(path || '$', '[]');
      return;
    }
    value.forEach((item, i) => flatten(item, `${path}[${i}]`, out));
    return;
  }
  if (isObj(value)) {
    const keys = Object.keys(value);
    if (keys.length === 0) {
      out.set(path || '$', '{}');
      return;
    }
    for (const k of keys) {
      flatten(value[k], path ? `${path}.${k}` : k, out);
    }
    return;
  }
  out.set(path || '$', String(value));
}

function parseOrNull(raw: string): unknown {
  try {
    return JSON.parse(raw.trim());
  } catch {
    return null;
  }
}

/** Path-level JSON compare for FHIR payloads. */
export function diffFhir(rawA: string, rawB: string): FhirDiffResult {
  const aJson = parseOrNull(rawA);
  const bJson = parseOrNull(rawB);
  const mapA = new Map<string, string>();
  const mapB = new Map<string, string>();

  if (aJson === null && rawA.trim()) {
    mapA.set('$', rawA.trim());
  } else {
    flatten(aJson, '', mapA);
  }
  if (bJson === null && rawB.trim()) {
    mapB.set('$', rawB.trim());
  } else {
    flatten(bJson, '', mapB);
  }

  const paths = new Set([...mapA.keys(), ...mapB.keys()]);
  const rows: FhirDiffRow[] = [];
  let added = 0;
  let removed = 0;
  let changed = 0;
  let same = 0;

  for (const path of [...paths].sort()) {
    const a = mapA.has(path) ? mapA.get(path)! : '';
    const b = mapB.has(path) ? mapB.get(path)! : '';
    let kind: FhirDiffRow['kind'];
    if (!mapA.has(path)) {
      kind = 'added';
      added++;
    } else if (!mapB.has(path)) {
      kind = 'removed';
      removed++;
    } else if (a !== b) {
      kind = 'changed';
      changed++;
    } else {
      kind = 'same';
      same++;
    }
    if (kind === 'same') continue;
    rows.push({ path, kind, a: a || '—', b: b || '—' });
  }

  return { rows, added, removed, changed, same };
}
