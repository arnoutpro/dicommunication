import { fhirXmlToJson, isLikelyFhirXml } from './xml';

export interface FhirTreeNode {
  path: string;
  key: string;
  value: string;
  type: 'object' | 'array' | 'value' | 'null';
  children?: FhirTreeNode[];
}

export interface FhirResourceSummary {
  resourceType: string;
  id: string;
  versionId: string;
  lastUpdated: string;
  profile: string;
  /** Bundle.type when resource is a Bundle */
  bundleType: string;
  /** Number of Bundle.entry items */
  entryCount: number;
}

export interface FhirParseIssue {
  severity: 'error' | 'warning' | 'info';
  message: string;
  path?: string;
}

export interface FhirBundleEntryMeta {
  index: number;
  resourceType: string;
  id: string;
  fullUrl: string;
  method: string;
  requestUrl: string;
  searchMode: string;
  resource: Record<string, unknown>;
}

export interface FhirParsedMessage {
  raw: string;
  json: unknown;
  summary: FhirResourceSummary;
  tree: FhirTreeNode[];
  /** Flattened resources when Bundle (including root); otherwise [root] */
  resources: Record<string, unknown>[];
  /** Bundle entry metadata (empty when not a Bundle) */
  bundleEntries: FhirBundleEntryMeta[];
  parseIssues: FhirParseIssue[];
  /** True when input was converted from FHIR XML */
  fromXml: boolean;
}

function isPlainObject(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

function stringifyValue(v: unknown): string {
  if (v === null) return 'null';
  if (typeof v === 'string') return v;
  if (typeof v === 'number' || typeof v === 'boolean') return String(v);
  return JSON.stringify(v);
}

function buildTree(value: unknown, path: string, key: string, depth = 0): FhirTreeNode {
  if (value === null || value === undefined) {
    return { path, key, value: 'null', type: 'null' };
  }
  if (Array.isArray(value)) {
    const children =
      depth < 8
        ? value.map((item, i) => buildTree(item, `${path}[${i}]`, String(i), depth + 1))
        : undefined;
    return {
      path,
      key,
      value: `Array(${value.length})`,
      type: 'array',
      children,
    };
  }
  if (isPlainObject(value)) {
    const keys = Object.keys(value);
    // Prefer showing resourceType first when present
    const ordered = keys.includes('resourceType')
      ? ['resourceType', ...keys.filter((k) => k !== 'resourceType')]
      : keys;
    const children =
      depth < 8
        ? ordered.map((k) => buildTree(value[k], path ? `${path}.${k}` : k, k, depth + 1))
        : undefined;
    const rt = typeof value.resourceType === 'string' ? value.resourceType : '';
    return {
      path: path || key,
      key: rt && depth === 0 ? rt : key,
      value: rt && depth > 0 ? rt : `{${keys.length}}`,
      type: 'object',
      children,
    };
  }
  return { path, key, value: stringifyValue(value), type: 'value' };
}

function collectBundleEntries(json: unknown): FhirBundleEntryMeta[] {
  if (!isPlainObject(json) || json.resourceType !== 'Bundle' || !Array.isArray(json.entry)) {
    return [];
  }
  const out: FhirBundleEntryMeta[] = [];
  json.entry.forEach((e, index) => {
    if (!isPlainObject(e) || !isPlainObject(e.resource)) return;
    const resource = e.resource;
    const request = isPlainObject(e.request) ? e.request : {};
    const search = isPlainObject(e.search) ? e.search : {};
    out.push({
      index,
      resourceType: typeof resource.resourceType === 'string' ? resource.resourceType : '?',
      id: typeof resource.id === 'string' ? resource.id : '—',
      fullUrl: typeof e.fullUrl === 'string' ? e.fullUrl : '',
      method: typeof request.method === 'string' ? request.method : '',
      requestUrl: typeof request.url === 'string' ? request.url : '',
      searchMode: typeof search.mode === 'string' ? search.mode : '',
      resource,
    });
  });
  return out;
}

function collectResources(json: unknown): Record<string, unknown>[] {
  if (!isPlainObject(json)) return [];
  const root = json;
  if (root.resourceType === 'Bundle') {
    return [root, ...collectBundleEntries(root).map((e) => e.resource)];
  }
  return [root];
}

function summarize(json: unknown): FhirResourceSummary {
  const empty: FhirResourceSummary = {
    resourceType: '—',
    id: '—',
    versionId: '—',
    lastUpdated: '—',
    profile: '—',
    bundleType: '—',
    entryCount: 0,
  };
  if (!isPlainObject(json)) return empty;

  const meta = isPlainObject(json.meta) ? json.meta : {};
  const profiles = Array.isArray(meta.profile)
    ? meta.profile.filter((p): p is string => typeof p === 'string')
    : [];
  const entryCount =
    json.resourceType === 'Bundle' && Array.isArray(json.entry) ? json.entry.length : 0;

  return {
    resourceType: typeof json.resourceType === 'string' ? json.resourceType : '—',
    id: typeof json.id === 'string' ? json.id : '—',
    versionId: typeof meta.versionId === 'string' ? meta.versionId : '—',
    lastUpdated: typeof meta.lastUpdated === 'string' ? meta.lastUpdated : '—',
    profile: profiles[0] || '—',
    bundleType:
      json.resourceType === 'Bundle' && typeof json.type === 'string' ? json.type : '—',
    entryCount,
  };
}

/** Strip BOM / leading junk often seen in copied payloads */
function normalizeInput(raw: string): string {
  return raw.replace(/^\uFEFF/, '').trim();
}

export function prettyPrintFhir(json: unknown): string {
  try {
    return JSON.stringify(json, null, 2);
  } catch {
    return String(json);
  }
}

export interface ParseFhirOptions {
  /** When true and JSON parses, return pretty-printed form in .raw via caller */
  pretty?: boolean;
}

export function parseFhir(rawInput: string, _opts?: ParseFhirOptions): FhirParsedMessage {
  const raw = normalizeInput(rawInput);
  const parseIssues: FhirParseIssue[] = [];
  let fromXml = false;

  if (!raw) {
    return {
      raw,
      json: null,
      summary: summarize(null),
      tree: [],
      resources: [],
      bundleEntries: [],
      parseIssues: [{ severity: 'error', message: 'Empty input — paste a FHIR JSON or XML resource / Bundle.' }],
      fromXml: false,
    };
  }

  let json: unknown;

  // JSON first
  try {
    json = JSON.parse(raw);
  } catch (jsonErr) {
    if (isLikelyFhirXml(raw)) {
      try {
        json = fhirXmlToJson(raw);
        fromXml = true;
        parseIssues.push({
          severity: 'info',
          message: 'Converted FHIR XML → JSON for inspection (best-effort; not a full XML FHIR parser).',
        });
      } catch (xmlErr) {
        const jMsg = jsonErr instanceof Error ? jsonErr.message : 'Invalid JSON';
        const xMsg = xmlErr instanceof Error ? xmlErr.message : 'Invalid XML';
        return {
          raw,
          json: null,
          summary: summarize(null),
          tree: [],
          resources: [],
          bundleEntries: [],
          parseIssues: [
            { severity: 'error', message: `JSON parse failed: ${jMsg}` },
            { severity: 'error', message: `XML parse failed: ${xMsg}` },
          ],
          fromXml: false,
        };
      }
    } else {
      const msg = jsonErr instanceof Error ? jsonErr.message : 'Invalid JSON';
      return {
        raw,
        json: null,
        summary: summarize(null),
        tree: [],
        resources: [],
        bundleEntries: [],
        parseIssues: [{ severity: 'error', message: `JSON parse failed: ${msg}` }],
        fromXml: false,
      };
    }
  }

  if (!isPlainObject(json)) {
    parseIssues.push({
      severity: 'error',
      message: 'Root value must be a JSON object (FHIR resource or Bundle).',
    });
  } else if (typeof json.resourceType !== 'string' || !json.resourceType) {
    parseIssues.push({
      severity: 'warning',
      message: 'Missing resourceType — this may not be a FHIR resource.',
      path: 'resourceType',
    });
  }

  const treeRoot = buildTree(json, '', 'root');
  const tree = treeRoot.children ?? [treeRoot];

  return {
    raw,
    json,
    summary: summarize(json),
    tree,
    resources: collectResources(json),
    bundleEntries: collectBundleEntries(json),
    parseIssues,
    fromXml,
  };
}

/** The paste as pretty JSON (FHIR XML converted), or null when it is neither JSON nor FHIR XML. */
export function fhirJsonText(rawInput: string): string | null {
  const normalized = normalizeFhirPaste(rawInput);
  if (normalized) return normalized.text;
  // normalizeFhirPaste also returns null for JSON that is already pretty-printed.
  const raw = normalizeInput(rawInput);
  try {
    JSON.parse(raw);
    return raw;
  } catch {
    return null;
  }
}

/** Normalize paste: XML→JSON or pretty-print JSON. Returns null if unchanged / unparseable. */
export function normalizeFhirPaste(rawInput: string): { text: string; fromXml: boolean } | null {
  const raw = normalizeInput(rawInput);
  if (!raw) return null;

  try {
    const json = JSON.parse(raw);
    const pretty = prettyPrintFhir(json);
    if (pretty === raw) return null;
    return { text: pretty, fromXml: false };
  } catch {
    // continue
  }

  if (isLikelyFhirXml(raw)) {
    try {
      const json = fhirXmlToJson(raw);
      return { text: prettyPrintFhir(json), fromXml: true };
    } catch {
      return null;
    }
  }

  return null;
}
