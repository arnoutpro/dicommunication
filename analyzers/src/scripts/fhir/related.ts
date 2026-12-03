import type { FhirParsedMessage } from './parser';
import { prettyPrintFhir } from './parser';

export interface FhirRelatedTemplate {
  id: string;
  role: 'companion' | 'next' | 'reply';
  label: string;
  description: string;
  message: string;
}

function isObj(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

/** The patient this resource is about, copied as-is; undefined when it names none. */
function patientRef(json: Record<string, unknown>): { reference: string; display?: string } | undefined {
  if (json.resourceType === 'Patient' && typeof json.id === 'string') {
    return { reference: `Patient/${json.id}` };
  }
  if (isObj(json.subject) && typeof json.subject.reference === 'string') {
    return {
      reference: json.subject.reference,
      display: typeof json.subject.display === 'string' ? json.subject.display : undefined,
    };
  }
  return undefined;
}

/** The resource's first identifier, as an identifier list; undefined when it has none. */
function identifierFrom(json: Record<string, unknown>): { value: string }[] | undefined {
  if (Array.isArray(json.identifier)) {
    for (const id of json.identifier) {
      if (isObj(id) && typeof id.value === 'string' && id.value.trim()) return [{ value: id.value.trim() }];
    }
  }
  return undefined;
}

function selfRef(json: Record<string, unknown>, type: string): { reference: string }[] | undefined {
  return typeof json.id === 'string' ? [{ reference: `${type}/${json.id}` }] : undefined;
}

export interface FhirRelatedOptions {
  /** Whether the resource has validation errors; accept replies are only offered without. */
  hasErrors?: boolean;
}

/**
 * Companion / next-step stubs for common radiology FHIR resources. Values the resource
 * doesn't have (patient, identifiers, ids) are left out rather than invented.
 */
export function buildRelatedTemplates(parsed: FhirParsedMessage, options: FhirRelatedOptions = {}): FhirRelatedTemplate[] {
  const json = parsed.json;
  if (!isObj(json)) return [];
  const rt = typeof json.resourceType === 'string' ? json.resourceType : '';
  const subject = patientRef(json);
  const identifier = identifierFrom(json);
  const templates: FhirRelatedTemplate[] = [];

  if (rt === 'Patient') {
    templates.push({
      id: 'sr-from-patient',
      role: 'next',
      label: 'ServiceRequest — imaging order',
      description: 'Typical next step: place an imaging order for this patient (a new order has no accession yet).',
      message: prettyPrintFhir({
        resourceType: 'ServiceRequest',
        status: 'active',
        intent: 'order',
        code: { text: '[[edit procedure]]' },
        subject,
      }),
    });
  }

  if (rt === 'ServiceRequest') {
    const basedOn = selfRef(json, 'ServiceRequest');
    templates.push({
      id: 'is-from-sr',
      role: 'next',
      label: 'ImagingStudy — study available',
      description: 'After acquisition, ImagingStudy often references the order via basedOn.',
      message: prettyPrintFhir({
        resourceType: 'ImagingStudy',
        status: 'available',
        subject,
        basedOn,
        modality: [{ system: 'http://dicom.nema.org/resources/ontology/DCM', code: 'CT' }],
        identifier,
      }),
    });
    templates.push({
      id: 'dr-from-sr',
      role: 'next',
      label: 'DiagnosticReport — final result',
      description: 'Report shell linked to this ServiceRequest.',
      message: prettyPrintFhir({
        resourceType: 'DiagnosticReport',
        status: 'final',
        code: isObj(json.code) ? json.code : { text: 'Imaging report' },
        subject,
        basedOn,
        conclusion: 'Placeholder impression — replace with real report text.',
        identifier,
      }),
    });
  }

  if (rt === 'ImagingStudy') {
    templates.push({
      id: 'dr-from-is',
      role: 'companion',
      label: 'DiagnosticReport — for this study',
      description: 'Companion report referencing this ImagingStudy.',
      message: prettyPrintFhir({
        resourceType: 'DiagnosticReport',
        status: 'preliminary',
        code: { text: 'Imaging report' },
        subject,
        imagingStudy: selfRef(json, 'ImagingStudy'),
        basedOn: Array.isArray(json.basedOn) ? json.basedOn : undefined,
        conclusion: 'Placeholder impression.',
        identifier,
      }),
    });
  }

  // Accept replies only for a resource without errors (same rule as the outcome builder).
  if (rt === 'DiagnosticReport' && !options.hasErrors) {
    templates.push({
      id: 'oo-ack-ok',
      role: 'reply',
      label: 'OperationOutcome — accept',
      description: 'Simple success outcome (ACK analogue).',
      message: prettyPrintFhir({
        resourceType: 'OperationOutcome',
        issue: [
          {
            severity: 'information',
            code: 'informational',
            diagnostics: 'DiagnosticReport accepted',
          },
        ],
      }),
    });
  }

  const bundleType = typeof json.type === 'string' ? json.type : '';
  if (rt === 'Bundle' && (bundleType === 'transaction' || bundleType === 'batch') && !options.hasErrors) {
    templates.push({
      id: 'oo-bundle',
      role: 'reply',
      label: 'OperationOutcome — bundle processed',
      description: 'Reply stub after accepting a Bundle.',
      message: prettyPrintFhir({
        resourceType: 'OperationOutcome',
        issue: [
          {
            severity: 'information',
            code: 'informational',
            diagnostics: `Bundle type=${typeof json.type === 'string' ? json.type : '?'} processed (stub)`,
          },
        ],
      }),
    });
  }

  // Always offer a generic error outcome
  templates.push({
    id: 'oo-error',
    role: 'reply',
    label: 'OperationOutcome — error stub',
    description: 'Generic processing error for interface drills.',
    message: prettyPrintFhir({
      resourceType: 'OperationOutcome',
      issue: [
        {
          severity: 'error',
          code: 'processing',
          diagnostics: 'Stub error — replace with real diagnostics',
          expression: [rt || 'Resource'],
        },
      ],
    }),
  });

  return templates;
}
