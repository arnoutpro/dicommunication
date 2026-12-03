import type { FhirParseIssue } from './parser';

/**
 * Where each Reference in a resource or Bundle points, following the FHIR rules
 * for resolving references in Bundles: absolute URLs and urn:uuid match an
 * entry's fullUrl; Type/id is read against the entry's own server base, or
 * matched on resourceType/id; #id points into the resource's contained[].
 */

export type RefKind = 'entry' | 'contained' | 'outside' | 'missing';

export interface RefResolution {
  kind: RefKind;
  /** Short text for the Overview row: "Patient · entry[1]", "Not in this Bundle". */
  note: string;
}

interface EntryTarget {
  index: number;
  resourceType: string;
  id: string;
}

function isObj(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

const RESTFUL = /^(.*)\/([A-Z][A-Za-z]+)\/([A-Za-z0-9\-.]{1,64})(\/_history\/[A-Za-z0-9\-.]{1,64})?$/;
const RELATIVE = /^([A-Z][A-Za-z]+)\/([A-Za-z0-9\-.]{1,64})(\/_history\/[A-Za-z0-9\-.]{1,64})?$/;

/** Visit every Reference (an object with a string `reference`) under `value`. */
function eachReference(
  value: unknown,
  path: string,
  visit: (path: string, ref: Record<string, unknown>) => void,
): void {
  if (Array.isArray(value)) {
    value.forEach((item, i) => eachReference(item, `${path}[${i}]`, visit));
    return;
  }
  if (!isObj(value)) return;
  if (typeof value.reference === 'string' && !('resourceType' in value)) {
    visit(path, value);
    return;
  }
  for (const [key, child] of Object.entries(value)) {
    eachReference(child, path ? `${path}.${key}` : key, visit);
  }
}

function containedTypes(resource: Record<string, unknown>): Map<string, string> {
  const map = new Map<string, string>();
  if (!Array.isArray(resource.contained)) return map;
  for (const c of resource.contained) {
    if (isObj(c) && typeof c.id === 'string') {
      map.set(c.id, typeof c.resourceType === 'string' ? c.resourceType : 'resource');
    }
  }
  return map;
}

export interface ReferenceReport {
  /** Keyed by the Overview path of the Reference (entry[0].resource.subject). */
  byPath: Map<string, RefResolution>;
  issues: FhirParseIssue[];
}

/**
 * Resolve every reference in `json` (a Bundle or a single resource). Issue paths
 * use the validator's style (Bundle.entry[0].resource.subject.reference).
 */
export function resolveReferences(json: unknown): ReferenceReport {
  const byPath = new Map<string, RefResolution>();
  const issues: FhirParseIssue[] = [];
  if (!isObj(json)) return { byPath, issues };

  const isBundle = json.resourceType === 'Bundle';
  const bundleType = isBundle && typeof json.type === 'string' ? json.type : '';
  const byFullUrl = new Map<string, EntryTarget>();
  const byTypeId = new Map<string, EntryTarget>();
  const owners: { resource: Record<string, unknown>; path: string; fullUrl: string }[] = [];

  if (isBundle) {
    const entries = Array.isArray(json.entry) ? json.entry : [];
    entries.forEach((e, index) => {
      if (!isObj(e) || !isObj(e.resource)) return;
      const resourceType = typeof e.resource.resourceType === 'string' ? e.resource.resourceType : '';
      const id = typeof e.resource.id === 'string' ? e.resource.id : '';
      const target = { index, resourceType, id };
      const fullUrl = typeof e.fullUrl === 'string' ? e.fullUrl.trim() : '';
      if (fullUrl && !byFullUrl.has(fullUrl)) byFullUrl.set(fullUrl, target);
      if (resourceType && id && !byTypeId.has(`${resourceType}/${id}`)) byTypeId.set(`${resourceType}/${id}`, target);
      owners.push({ resource: e.resource, path: `entry[${index}].resource`, fullUrl });
    });
  } else {
    owners.push({ resource: json, path: '', fullUrl: '' });
  }

  const issuePath = (path: string) =>
    `${isBundle ? 'Bundle.' : typeof json.resourceType === 'string' ? `${json.resourceType}.` : ''}${path}.reference`;

  for (const owner of owners) {
    const contained = containedTypes(owner.resource);
    eachReference(owner.resource, owner.path, (path, refObj) => {
      const value = String(refObj.reference).trim();
      if (!value) return;
      const declaredType = typeof refObj.type === 'string' ? refObj.type : '';
      let target: { resourceType: string; note: string; kind: RefKind } | null = null;

      if (value.startsWith('#')) {
        const id = value.slice(1);
        const rt = id ? contained.get(id) : String(owner.resource.resourceType ?? 'resource');
        if (rt) {
          target = { kind: 'contained', resourceType: rt, note: id ? `contained ${rt}` : `this ${rt}` };
        } else {
          byPath.set(path, { kind: 'missing', note: 'No contained resource with this id' });
          issues.push({
            severity: 'error',
            message: `"${value}" points into contained[], but no contained resource has id "${id}".`,
            path: issuePath(path),
          });
          return;
        }
      } else if (isBundle) {
        let hit = byFullUrl.get(value);
        const rel = RELATIVE.exec(value);
        if (!hit && rel) {
          // Relative to this entry's server base when its fullUrl is a RESTful URL…
          const base = RESTFUL.exec(owner.fullUrl)?.[1];
          if (base) hit = byFullUrl.get(`${base}/${rel[1]}/${rel[2]}`);
          // …otherwise (or as well) by resourceType/id, which is how most senders mean it.
          hit ??= byTypeId.get(`${rel[1]}/${rel[2]}`);
        }
        if (hit) {
          target = {
            kind: 'entry',
            resourceType: hit.resourceType,
            note: `${hit.resourceType || 'resource'} · entry[${hit.index}]`,
          };
        } else if (/^urn:(uuid|oid):/i.test(value)) {
          byPath.set(path, { kind: 'missing', note: 'No entry has this fullUrl' });
          issues.push({
            severity: 'error',
            message: `"${value}" matches no entry.fullUrl. A urn: reference only means something inside the Bundle, so the receiver cannot resolve it.`,
            path: issuePath(path),
          });
          return;
        } else {
          byPath.set(path, { kind: 'outside', note: 'Not in this Bundle' });
          if (bundleType === 'document') {
            issues.push({
              severity: 'warning',
              message: `"${value}" is not in this document Bundle. A document should carry the resources it references.`,
              path: issuePath(path),
            });
          }
          return;
        }
      } else {
        return;
      }

      byPath.set(path, { kind: target.kind, note: target.note });
      if (declaredType && target.resourceType && declaredType !== target.resourceType) {
        issues.push({
          severity: 'warning',
          message: `Reference.type says ${declaredType}, but "${value}" resolves to a ${target.resourceType}.`,
          path: issuePath(path),
        });
      }
    });
  }

  return { byPath, issues };
}
