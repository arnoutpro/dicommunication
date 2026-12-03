import { labelForPath } from './dictionary';

export interface FhirFlatRow {
  path: string;
  label: string;
  value: string;
  kind: 'value' | 'empty' | 'reference';
}

function isObj(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

function formatLeaf(value: unknown): string {
  if (value === null || value === undefined) return '—';
  if (typeof value === 'string') return value;
  if (typeof value === 'number' || typeof value === 'boolean') return String(value);
  return JSON.stringify(value);
}

function looksLikeReference(obj: Record<string, unknown>): boolean {
  return typeof obj.reference === 'string' || typeof obj.display === 'string';
}

function formatReference(obj: Record<string, unknown>): string {
  const ref = typeof obj.reference === 'string' ? obj.reference : '';
  const display = typeof obj.display === 'string' ? obj.display : '';
  if (ref && display) return `${display} (${ref})`;
  return ref || display || formatLeaf(obj);
}

/**
 * Flatten a FHIR JSON value into path rows for Overview inspect.
 * Stops at references as a single row; expands other objects/arrays.
 */
export function flattenFhirPaths(json: unknown, maxRows = 400): FhirFlatRow[] {
  const rows: FhirFlatRow[] = [];

  function walk(value: unknown, path: string): void {
    if (rows.length >= maxRows) return;

    if (value === null || value === undefined) {
      rows.push({
        path: path || '$',
        label: labelForPath(path),
        value: '—',
        kind: 'empty',
      });
      return;
    }

    if (Array.isArray(value)) {
      if (value.length === 0) {
        rows.push({
          path,
          label: labelForPath(path),
          value: '[]',
          kind: 'empty',
        });
        return;
      }
      value.forEach((item, i) => walk(item, `${path}[${i}]`));
      return;
    }

    if (isObj(value)) {
      // Treat Reference-like objects as one readable row
      if (looksLikeReference(value) && !('resourceType' in value)) {
        rows.push({
          path,
          label: labelForPath(path) || 'Reference',
          value: formatReference(value),
          kind: 'reference',
        });
        return;
      }

      // CodeableConcept shorthand: prefer text / first coding as one row + keep coding if needed
      if (
        ('coding' in value || 'text' in value) &&
        !('resourceType' in value) &&
        !('reference' in value)
      ) {
        const text =
          typeof value.text === 'string' && value.text.trim()
            ? value.text.trim()
            : Array.isArray(value.coding) && isObj(value.coding[0])
              ? [
                  typeof value.coding[0].display === 'string' ? value.coding[0].display : '',
                  typeof value.coding[0].code === 'string' ? value.coding[0].code : '',
                ]
                  .filter(Boolean)
                  .join(' · ')
              : '';
        if (text) {
          rows.push({
            path,
            label: labelForPath(path) || 'CodeableConcept',
            value: text,
            kind: 'value',
          });
          return;
        }
      }

      const keys = Object.keys(value);
      if (keys.length === 0) {
        rows.push({
          path: path || '$',
          label: labelForPath(path),
          value: '{}',
          kind: 'empty',
        });
        return;
      }

      // Prefer resourceType first when present
      const ordered = keys.includes('resourceType')
        ? ['resourceType', ...keys.filter((k) => k !== 'resourceType')]
        : keys;

      for (const key of ordered) {
        if (rows.length >= maxRows) break;
        // Skip bulky narrative HTML in overview
        if (key === 'div' && path.endsWith('text')) {
          rows.push({
            path: path ? `${path}.div` : 'div',
            label: 'Narrative XHTML',
            value: '(narrative — see Structure / raw JSON)',
            kind: 'value',
          });
          continue;
        }
        walk(value[key], path ? `${path}.${key}` : key);
      }
      return;
    }

    rows.push({
      path: path || '$',
      label: labelForPath(path),
      value: formatLeaf(value),
      kind: 'value',
    });
  }

  walk(json, '');
  return rows;
}

export function isEmptyFlatRow(row: FhirFlatRow): boolean {
  if (row.kind === 'empty') return true;
  const v = row.value.trim();
  return v === '' || v === '—';
}

export function filterFlatRows(rows: FhirFlatRow[], query: string): FhirFlatRow[] {
  const q = query.trim().toLowerCase();
  if (!q) return rows;
  return rows.filter(
    (r) =>
      r.path.toLowerCase().includes(q) ||
      r.label.toLowerCase().includes(q) ||
      r.value.toLowerCase().includes(q),
  );
}

/** Overview list + CSV: search first, then drop empty paths unless Show empty is on. */
export function visibleFlatRows(rows: FhirFlatRow[], query: string, showEmpty: boolean): FhirFlatRow[] {
  const matched = filterFlatRows(rows, query);
  return showEmpty ? matched : matched.filter((row) => !isEmptyFlatRow(row));
}
