import type { FhirParseIssue, FhirParsedMessage } from './parser';
import { resolveReferences } from './references';

function isObj(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

function hasIdentifierValue(resource: Record<string, unknown>): boolean {
  if (!Array.isArray(resource.identifier)) return false;
  return resource.identifier.some(
    (id) => isObj(id) && typeof id.value === 'string' && id.value.trim().length > 0,
  );
}

/** A logical reference names its target by identifier instead of a URL; that is valid FHIR. */
function isLogicalRef(ref: Record<string, unknown>): boolean {
  return isObj(ref.identifier) && typeof ref.identifier.value === 'string' && ref.identifier.value.trim().length > 0;
}

function refLooksBroken(ref: unknown): boolean {
  if (!isObj(ref)) return true;
  const r = ref.reference;
  return (typeof r !== 'string' || !r.trim()) && !isLogicalRef(ref);
}

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

/** Acceptable FHIR reference shapes: Type/id, absolute URL, urn:uuid:… */
function refShapeIssue(path: string, ref: unknown): FhirParseIssue | null {
  if (!isObj(ref)) return null;
  const r = ref.reference;
  if ((typeof r !== 'string' || !r.trim()) && isLogicalRef(ref)) return null;
  if (typeof r !== 'string' || !r.trim()) {
    return {
      severity: 'error',
      message: 'No reference string.',
      path,
    };
  }
  const value = r.trim();
  if (value.includes(' ')) {
    return {
      severity: 'warning',
      message: 'Reference contains spaces — FHIR references are usually Type/id or a URL.',
      path,
    };
  }
  if (/^urn:uuid:/i.test(value)) {
    if (UUID_RE.test(value.slice('urn:uuid:'.length))) return null;
    return {
      severity: 'info',
      message: `"${value}" is not a valid UUID — urn:uuid: must be followed by 8-4-4-4-12 hex digits.`,
      path,
    };
  }
  const ok =
    /^[A-Z][A-Za-z]+\/[A-Za-z0-9\-\.]{1,64}$/.test(value) ||
    /^https?:\/\//i.test(value) ||
    /^#/.test(value);
  if (!ok) {
    return {
      severity: 'info',
      message: `Unusual reference "${value}". Expected Type/id, urn:uuid:…, #contained, or absolute URL.`,
      path,
    };
  }
  return null;
}

function checkRefField(issues: FhirParseIssue[], path: string, ref: unknown, required: boolean): void {
  if (ref == null) {
    if (required) {
      issues.push({
        severity: 'error',
        message: 'Missing.',
        path,
      });
    }
    return;
  }
  if (Array.isArray(ref)) {
    ref.forEach((r, i) => {
      if (refLooksBroken(r)) {
        issues.push({
          severity: required ? 'error' : 'warning',
          message: 'Missing a reference.',
          path: `${path}[${i}]`,
        });
      } else {
        const shape = refShapeIssue(`${path}[${i}].reference`, r);
        if (shape) issues.push(shape);
      }
    });
    return;
  }
  if (refLooksBroken(ref)) {
    issues.push({
      severity: required ? 'error' : 'warning',
      message: 'Missing or has no reference.',
      path,
    });
    return;
  }
  const shape = refShapeIssue(`${path}.reference`, ref);
  if (shape) issues.push(shape);
}

// Required-binding value sets from FHIR R4 (a value outside these is invalid, not just unusual).
export const ISSUE_TYPE_CODES = [
  'invalid', 'structure', 'required', 'value', 'invariant', 'security', 'login', 'unknown',
  'expired', 'forbidden', 'suppressed', 'processing', 'not-supported', 'duplicate',
  'multiple-matches', 'not-found', 'deleted', 'too-long', 'code-invalid', 'extension',
  'too-costly', 'business-rule', 'conflict', 'transient', 'lock-error', 'no-store',
  'exception', 'timeout', 'incomplete', 'throttled', 'informational',
] as const;

const VALUE_SETS: Record<string, readonly string[]> = {
  'Patient.gender': ['male', 'female', 'other', 'unknown'],
  'Patient.link.type': ['replaced-by', 'replaces', 'refer', 'seealso'],
  'ServiceRequest.status': ['draft', 'active', 'on-hold', 'revoked', 'completed', 'entered-in-error', 'unknown'],
  'ServiceRequest.intent': [
    'proposal', 'plan', 'directive', 'order', 'original-order', 'reflex-order', 'filler-order',
    'instance-order', 'option',
  ],
  'ImagingStudy.status': ['registered', 'available', 'cancelled', 'entered-in-error', 'unknown'],
  'DiagnosticReport.status': [
    'registered', 'partial', 'preliminary', 'final', 'amended', 'corrected', 'appended',
    'cancelled', 'entered-in-error', 'unknown',
  ],
  'Observation.status': [
    'registered', 'preliminary', 'final', 'amended', 'corrected', 'cancelled', 'entered-in-error', 'unknown',
  ],
  'OperationOutcome.issue.severity': ['fatal', 'error', 'warning', 'information'],
  'OperationOutcome.issue.code': ISSUE_TYPE_CODES,
  'Bundle.type': [
    'document', 'message', 'transaction', 'transaction-response', 'batch', 'batch-response',
    'history', 'searchset', 'collection',
  ],
  'Bundle.entry.request.method': ['GET', 'HEAD', 'POST', 'PUT', 'DELETE', 'PATCH'],
};

/** Push an error when a coded value sits outside its required value set. */
function checkCode(issues: FhirParseIssue[], set: string, value: unknown, path: string): void {
  if (value == null) return;
  const allowed = VALUE_SETS[set];
  if (typeof value === 'string' && allowed.includes(value)) return;
  const shown = typeof value === 'string' ? `"${value}"` : JSON.stringify(value);
  issues.push({
    severity: 'error',
    message: `${shown} is not a valid ${set} code. Allowed: ${allowed.join(' | ')}.`,
    path,
  });
}

/** A 1..1 element that is absent: servers reject the resource. */
function requireField(issues: FhirParseIssue[], resource: Record<string, unknown>, rt: string, field: string, path: string, hint = ''): boolean {
  if (resource[field] != null && resource[field] !== '') return true;
  issues.push({ severity: 'error', message: `${rt}.${field} is required${hint}.`, path });
  return false;
}

// FHIR R4 primitive formats (from the spec's regexes).
const DATE_RE = /^(\d{4})(-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?)?$/;
const DATETIME_RE =
  /^(\d{4})(-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01])(T([01]\d|2[0-3]):[0-5]\d:([0-5]\d|60)(\.\d+)?(Z|[+-]((0\d|1[0-3]):[0-5]\d|14:00)))?)?)?$/;
const INSTANT_RE =
  /^(\d{4})-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])T([01]\d|2[0-3]):[0-5]\d:([0-5]\d|60)(\.\d+)?(Z|[+-]((0\d|1[0-3]):[0-5]\d|14:00))$/;

type DateKind = 'date' | 'dateTime' | 'instant';

const DATE_HINT: Record<DateKind, string> = {
  date: 'YYYY, YYYY-MM or YYYY-MM-DD',
  dateTime: 'YYYY-MM-DD, or YYYY-MM-DDThh:mm:ss with a time zone (Z or +01:00)',
  instant: 'YYYY-MM-DDThh:mm:ss with a time zone (Z or +01:00)',
};

/** True when the year-month-day part names a real calendar day (no 30 February). */
function realCalendarDay(value: string): boolean {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(value);
  if (!m) return true;
  const [y, mo, d] = [Number(m[1]), Number(m[2]), Number(m[3])];
  const date = new Date(Date.UTC(y, mo - 1, d));
  return date.getUTCFullYear() === y && date.getUTCMonth() === mo - 1 && date.getUTCDate() === d;
}

function checkDate(issues: FhirParseIssue[], kind: DateKind, value: unknown, path: string): void {
  if (value == null) return;
  const re = kind === 'date' ? DATE_RE : kind === 'dateTime' ? DATETIME_RE : INSTANT_RE;
  const shown = typeof value === 'string' ? `"${value}"` : JSON.stringify(value);
  if (typeof value === 'string' && re.test(value)) {
    if (realCalendarDay(value)) return;
    // Right shape, impossible day (30 February): say that, not "wrong format".
    issues.push({ severity: 'error', message: `${shown} is not a real calendar date.`, path });
    return;
  }
  issues.push({
    severity: 'error',
    message: `${shown} is not a valid FHIR ${kind}. Expected ${DATE_HINT[kind]}.`,
    path,
  });
}

/** Date-typed elements the analyzer checks, per resource type. */
const DATE_FIELDS: Record<string, [string, DateKind][]> = {
  Patient: [['birthDate', 'date'], ['deceasedDateTime', 'dateTime']],
  ServiceRequest: [['authoredOn', 'dateTime'], ['occurrenceDateTime', 'dateTime']],
  ImagingStudy: [['started', 'dateTime']],
  DiagnosticReport: [['effectiveDateTime', 'dateTime'], ['issued', 'instant']],
  Observation: [['effectiveDateTime', 'dateTime'], ['effectiveInstant', 'instant'], ['issued', 'instant']],
};

function validateResource(
  resource: Record<string, unknown>,
  pathPrefix: string,
  issues: FhirParseIssue[],
): void {
  const rt = typeof resource.resourceType === 'string' ? resource.resourceType : '';
  const p = (suffix: string) => (pathPrefix ? `${pathPrefix}.${suffix}` : suffix);

  if (!rt) {
    issues.push({
      severity: 'warning',
      message: 'Missing resourceType.',
      path: pathPrefix || 'resourceType',
    });
    return;
  }

  const meta = resource.meta;
  if (isObj(meta)) checkDate(issues, 'instant', meta.lastUpdated, p('meta.lastUpdated'));
  for (const [field, kind] of DATE_FIELDS[rt] ?? []) checkDate(issues, kind, resource[field], p(field));

  if (rt === 'Patient') {
    checkCode(issues, 'Patient.gender', resource.gender, p('gender'));
    if (!hasIdentifierValue(resource)) {
      issues.push({
        severity: 'warning',
        message: 'Patient has no identifier.value — demographics matching often needs an MRN.',
        path: p('identifier'),
      });
    }
    if (!Array.isArray(resource.name) || resource.name.length === 0) {
      issues.push({
        severity: 'info',
        message: 'Patient.name is empty — common in anonymized test fixtures.',
        path: p('name'),
      });
    }
    if (Array.isArray(resource.link)) {
      for (let i = 0; i < resource.link.length; i++) {
        const link = resource.link[i];
        if (!isObj(link)) continue;
        checkRefField(issues, p(`link[${i}].other`), link.other, true);
        if (!link.type) {
          issues.push({
            severity: 'error',
            message: `Patient.link[${i}].type is required (replaced-by | replaces | refer | seealso).`,
            path: p(`link[${i}].type`),
          });
        } else {
          checkCode(issues, 'Patient.link.type', link.type, p(`link[${i}].type`));
        }
      }
    }
  }

  if (rt === 'ServiceRequest') {
    checkRefField(issues, p('subject'), resource.subject, true);
    if (requireField(issues, resource, rt, 'status', p('status'), ' (usually active)')) {
      checkCode(issues, 'ServiceRequest.status', resource.status, p('status'));
    }
    if (requireField(issues, resource, rt, 'intent', p('intent'), ' (usually order)')) {
      checkCode(issues, 'ServiceRequest.intent', resource.intent, p('intent'));
    }
    if (!resource.code) {
      issues.push({
        severity: 'info',
        message: 'ServiceRequest.code is empty — procedure / exam code helps downstream matching.',
        path: p('code'),
      });
    }
    if (!hasIdentifierValue(resource)) {
      issues.push({
        severity: 'info',
        message: 'No accession-style identifier — radiology interfaces often key on ACC / placer id.',
        path: p('identifier'),
      });
    }
  }

  if (rt === 'ImagingStudy') {
    checkRefField(issues, p('subject'), resource.subject, true);
    if (requireField(issues, resource, rt, 'status', p('status'))) {
      checkCode(issues, 'ImagingStudy.status', resource.status, p('status'));
    }
    if (!Array.isArray(resource.modality) || resource.modality.length === 0) {
      issues.push({
        severity: 'info',
        message: 'ImagingStudy.modality is empty — DICOM modality (CT, MR, …) is usually present.',
        path: p('modality'),
      });
    }
    if (!hasIdentifierValue(resource)) {
      issues.push({
        severity: 'info',
        message: 'No Study Instance UID / accession identifier on ImagingStudy.',
        path: p('identifier'),
      });
    }
    if (Array.isArray(resource.series)) {
      for (let i = 0; i < resource.series.length; i++) {
        const s = resource.series[i];
        if (!isObj(s)) continue;
        if (typeof s.uid !== 'string' || !s.uid.trim()) {
          issues.push({
            severity: 'warning',
            message: `ImagingStudy.series[${i}].uid is missing — Series Instance UID is required in DICOM.`,
            path: p(`series[${i}].uid`),
          });
        }
      }
    }
  }

  if (rt === 'DiagnosticReport') {
    checkRefField(issues, p('subject'), resource.subject, true);
    if (requireField(issues, resource, rt, 'status', p('status'), ' (preliminary | final | …)')) {
      checkCode(issues, 'DiagnosticReport.status', resource.status, p('status'));
    }
    requireField(issues, resource, rt, 'code', p('code'));
    if (!resource.basedOn && !resource.imagingStudy) {
      issues.push({
        severity: 'info',
        message: 'No basedOn or imagingStudy link — radiology reports often reference the order and study.',
        path: p('basedOn'),
      });
    }
    if (resource.basedOn) checkRefField(issues, p('basedOn'), resource.basedOn, false);
    if (resource.imagingStudy) checkRefField(issues, p('imagingStudy'), resource.imagingStudy, false);
  }

  if (rt === 'Observation') {
    checkRefField(issues, p('subject'), resource.subject, false);
    if (requireField(issues, resource, rt, 'status', p('status'))) {
      checkCode(issues, 'Observation.status', resource.status, p('status'));
    }
    requireField(issues, resource, rt, 'code', p('code'));
    const hasValue =
      resource.valueQuantity != null ||
      resource.valueCodeableConcept != null ||
      resource.valueString != null ||
      resource.valueBoolean != null ||
      resource.valueInteger != null ||
      resource.valueRange != null ||
      resource.dataAbsentReason != null ||
      (Array.isArray(resource.component) && resource.component.length > 0);
    if (!hasValue) {
      issues.push({
        severity: 'info',
        message: 'Observation has no value[x] / component / dataAbsentReason.',
        path: p('value'),
      });
    }
  }

  if (rt === 'OperationOutcome') {
    if (!Array.isArray(resource.issue) || resource.issue.length === 0) {
      issues.push({
        severity: 'warning',
        message: 'OperationOutcome has no issue[] entries.',
        path: p('issue'),
      });
    } else {
      for (let i = 0; i < resource.issue.length; i++) {
        const issue = resource.issue[i];
        if (!isObj(issue)) continue;
        if (!issue.severity) {
          issues.push({
            severity: 'error',
            message: `issue[${i}].severity is required.`,
            path: p(`issue[${i}].severity`),
          });
        } else {
          checkCode(issues, 'OperationOutcome.issue.severity', issue.severity, p(`issue[${i}].severity`));
        }
        if (!issue.code) {
          issues.push({
            severity: 'error',
            message: `issue[${i}].code is required.`,
            path: p(`issue[${i}].code`),
          });
        } else {
          checkCode(issues, 'OperationOutcome.issue.code', issue.code, p(`issue[${i}].code`));
        }
        if (issue.severity === 'information' && issue.code && issue.code !== 'informational') {
          issues.push({
            severity: 'warning',
            message: `issue[${i}] pairs severity information with code "${String(issue.code)}", which describes a problem.`,
            path: p(`issue[${i}].code`),
          });
        }
        if ((issue.severity === 'error' || issue.severity === 'fatal') && issue.code === 'informational') {
          issues.push({
            severity: 'warning',
            message: `issue[${i}] pairs severity ${issue.severity} with code "informational", which means "not an error".`,
            path: p(`issue[${i}].code`),
          });
        }
      }
    }
  }

  // Generic subject/patient shape when present
  if (resource.subject != null && rt !== 'ServiceRequest' && rt !== 'ImagingStudy' && rt !== 'DiagnosticReport' && rt !== 'Observation') {
    checkRefField(issues, p('subject'), resource.subject, false);
  }
  if (resource.patient != null) {
    checkRefField(issues, p('patient'), resource.patient, false);
  }
}

function validateBundle(bundle: Record<string, unknown>, issues: FhirParseIssue[]): void {
  const type = typeof bundle.type === 'string' ? bundle.type : '';
  if (!type) {
    issues.push({
      severity: 'error',
      message: 'Bundle.type is required (searchset | transaction | collection | …).',
      path: 'Bundle.type',
    });
  } else {
    checkCode(issues, 'Bundle.type', type, 'Bundle.type');
  }
  checkDate(issues, 'instant', bundle.timestamp, 'Bundle.timestamp');
  if (isObj(bundle.meta)) checkDate(issues, 'instant', bundle.meta.lastUpdated, 'Bundle.meta.lastUpdated');

  const entries = Array.isArray(bundle.entry) ? bundle.entry : [];
  if (entries.length === 0) {
    issues.push({
      severity: 'warning',
      message: 'Bundle has no entry[] resources.',
      path: 'Bundle.entry',
    });
    return;
  }

  if (type === 'searchset' && typeof bundle.total === 'number' && bundle.total < entries.length) {
    issues.push({
      severity: 'warning',
      message: `Bundle.total (${bundle.total}) is less than entry count (${entries.length}).`,
      path: 'Bundle.total',
    });
  }

  const seenIds = new Map<string, number>();
  const fullUrls = new Set<string>();

  for (let i = 0; i < entries.length; i++) {
    const e = entries[i];
    if (!isObj(e)) {
      issues.push({
        severity: 'error',
        message: 'Entry is not an object.',
        path: `Bundle.entry[${i}]`,
      });
      continue;
    }

    if (typeof e.fullUrl === 'string' && e.fullUrl.trim()) {
      if (fullUrls.has(e.fullUrl)) {
        issues.push({
          severity: 'warning',
          message: `Duplicate fullUrl: ${e.fullUrl}`,
          path: `Bundle.entry[${i}].fullUrl`,
        });
      }
      fullUrls.add(e.fullUrl);
      const fu = e.fullUrl.trim();
      if (/^urn:uuid:/i.test(fu) && !UUID_RE.test(fu.slice('urn:uuid:'.length))) {
        issues.push({
          severity: 'info',
          message: `"${fu}" is not a valid UUID — urn:uuid: must be followed by 8-4-4-4-12 hex digits.`,
          path: `Bundle.entry[${i}].fullUrl`,
        });
      }
    } else if (type === 'transaction' || type === 'batch') {
      issues.push({
        severity: 'info',
        message: `Entry has no fullUrl — helpful for urn:uuid cross-references in ${type}.`,
        path: `Bundle.entry[${i}].fullUrl`,
      });
    }

    if (type === 'transaction' || type === 'batch') {
      if (!isObj(e.request) || typeof e.request.method !== 'string') {
        issues.push({
          severity: 'error',
          message: `Entry is missing request.method (required for ${type}).`,
          path: `Bundle.entry[${i}].request`,
        });
      } else if (!VALUE_SETS['Bundle.entry.request.method'].includes(e.request.method)) {
        checkCode(issues, 'Bundle.entry.request.method', e.request.method, `Bundle.entry[${i}].request.method`);
      } else if (typeof e.request.url !== 'string' || !e.request.url.trim()) {
        issues.push({
          severity: 'warning',
          message: 'request.url is missing.',
          path: `Bundle.entry[${i}].request.url`,
        });
      }
    }

    if (type === 'transaction-response' || type === 'batch-response') {
      if (!isObj(e.response) || typeof e.response.status !== 'string') {
        issues.push({
          severity: 'error',
          message: `Entry is missing response.status (required for ${type}).`,
          path: `Bundle.entry[${i}].response`,
        });
      }
    }

    if (isObj(e.resource)) {
      const rt = typeof e.resource.resourceType === 'string' ? e.resource.resourceType : '?';
      const id = typeof e.resource.id === 'string' ? e.resource.id : '';
      if (id) {
        const key = `${rt}/${id}`;
        if (seenIds.has(key)) {
          issues.push({
            severity: 'warning',
            message: `Duplicate resource id ${key} (also in entry[${seenIds.get(key)}]).`,
            path: `Bundle.entry[${i}].resource.id`,
          });
        } else {
          seenIds.set(key, i);
        }
      }
      validateResource(e.resource, `Bundle.entry[${i}].resource`, issues);
    } else if (type !== 'transaction-response' && type !== 'batch-response') {
      issues.push({
        severity: 'warning',
        message: 'Entry has no resource.',
        path: `Bundle.entry[${i}].resource`,
      });
    }
  }
}

/** Educational soft checks — not a FHIR validator / IG conformance engine. */
export function validateFhir(parsed: FhirParsedMessage): FhirParseIssue[] {
  const issues: FhirParseIssue[] = [...parsed.parseIssues];
  const json = parsed.json;
  if (!isObj(json)) return issues;

  const rt = typeof json.resourceType === 'string' ? json.resourceType : '';

  if (rt === 'Bundle') {
    validateBundle(json, issues);
  } else if (rt) {
    // Without a resourceType the parser has already said so; don't repeat it.
    validateResource(json, rt, issues);
  }
  issues.push(...resolveReferences(json).issues);

  // Cap noise — keep the most severe first
  const rank = { error: 0, warning: 1, info: 2 } as const;
  issues.sort((a, b) => rank[a.severity] - rank[b.severity]);

  if (issues.length === 0) {
    issues.push({
      severity: 'info',
      message: 'No issues found in the checks this analyzer runs (required fields, common codes, dates, references). This is not full FHIR validation.',
    });
  }

  return issues.slice(0, 40);
}
