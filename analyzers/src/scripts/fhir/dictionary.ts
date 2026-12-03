/** Plain-language labels for common FHIR R4 paths (educational, not complete). */
const PATH_LABELS: Record<string, string> = {
  // Core
  resourceType: 'FHIR resource type',
  id: 'Logical id',
  meta: 'Metadata',
  'meta.versionId': 'Version id',
  'meta.lastUpdated': 'Last updated',
  'meta.profile': 'StructureDefinition profile(s)',
  'meta.source': 'Provenance source URI',
  'meta.security': 'Security labels',
  'meta.tag': 'Tags',
  implicitRules: 'Implicit rules',
  language: 'Language',
  text: 'Narrative text',
  'text.status': 'Narrative status',
  'text.div': 'Narrative XHTML',
  contained: 'Contained resources',
  extension: 'Extension(s)',
  modifierExtension: 'ModifierExtension(s)',

  // Identifiers & coding
  identifier: 'Business identifier(s)',
  'identifier.use': 'Identifier use',
  'identifier.type': 'Identifier type',
  'identifier.system': 'Identifier system',
  'identifier.value': 'Identifier value',
  'identifier.period': 'Identifier period',
  'identifier.assigner': 'Assigning organization',
  system: 'Coding / identifier system',
  code: 'Code / CodeableConcept',
  display: 'Display text',
  coding: 'Coding list',
  'coding.system': 'Code system',
  'coding.code': 'Code',
  'coding.display': 'Code display',
  'coding.userSelected': 'User-selected coding',
  value: 'Value',
  unit: 'Unit',
  comparator: 'Quantity comparator',

  // References
  reference: 'Reference string (Type/id or absolute URL)',
  type: 'Type (resource / Bundle / coding)',
  subject: 'Patient / subject reference',
  'subject.reference': 'Subject reference',
  'subject.display': 'Subject display',
  patient: 'Patient reference',
  encounter: 'Encounter reference',
  basedOn: 'Based on (e.g. ServiceRequest)',
  'basedOn.reference': 'BasedOn reference',
  partOf: 'Part of',
  requester: 'Requester',
  'requester.reference': 'Requester reference',
  performer: 'Performer',
  'performer.reference': 'Performer reference',
  author: 'Author',
  resultsInterpreter: 'Results interpreter',
  imagingStudy: 'Linked ImagingStudy',
  'imagingStudy.reference': 'ImagingStudy reference',
  focus: 'Focus',
  hasMember: 'Has member',
  derivedFrom: 'Derived from',

  // Patient
  name: 'Human name(s)',
  'name.use': 'Name use',
  'name.family': 'Family name',
  'name.given': 'Given name(s)',
  'name.prefix': 'Name prefix',
  'name.suffix': 'Name suffix',
  'name.text': 'Name text',
  gender: 'Administrative gender',
  birthDate: 'Birth date',
  deceasedBoolean: 'Deceased flag',
  deceasedDateTime: 'Deceased date/time',
  telecom: 'Contact point(s)',
  'telecom.system': 'Telecom system',
  'telecom.value': 'Telecom value',
  'telecom.use': 'Telecom use',
  address: 'Address(es)',
  'address.use': 'Address use',
  'address.type': 'Address type',
  'address.line': 'Street line(s)',
  'address.city': 'City',
  'address.state': 'State / province',
  'address.postalCode': 'Postal code',
  'address.country': 'Country',
  'address.text': 'Address text',
  maritalStatus: 'Marital status',
  multipleBirthBoolean: 'Multiple birth',
  photo: 'Photo',
  contact: 'Contact person(s)',
  communication: 'Communication / language',
  generalPractitioner: 'General practitioner',
  managingOrganization: 'Managing organization',
  link: 'Patient link (merge / see-also)',
  'link.other': 'Linked patient',
  'link.type': 'Link type',
  active: 'Active flag',

  // ServiceRequest / orders
  status: 'Status',
  intent: 'Intent (orders)',
  priority: 'Priority',
  doNotPerform: 'Do-not-perform flag',
  category: 'Category',
  authoredOn: 'Authored on',
  occurrenceDateTime: 'Occurrence date/time',
  occurrencePeriod: 'Occurrence period',
  asNeededBoolean: 'As needed',
  reasonCode: 'Reason code',
  reasonReference: 'Reason reference',
  supportingInfo: 'Supporting information',
  specimen: 'Specimen',
  bodySite: 'Body site',
  note: 'Annotation / note',
  patientInstruction: 'Patient instruction',

  // ImagingStudy
  modality: 'Imaging modality',
  started: 'Study started',
  numberOfSeries: 'Series count',
  numberOfInstances: 'Instance count',
  procedureReference: 'Procedure reference',
  procedureCode: 'Procedure code',
  location: 'Location',
  reason: 'Reason',
  description: 'Description',
  series: 'Imaging series',
  'series.uid': 'Series Instance UID',
  'series.number': 'Series number',
  'series.modality': 'Series modality',
  'series.description': 'Series description',
  'series.numberOfInstances': 'Instances in series',
  'series.bodySite': 'Series body site',
  'series.started': 'Series started',
  'series.instance': 'SOP instances',
  'series.instance.uid': 'SOP Instance UID',
  'series.instance.sopClass': 'SOP Class',
  'series.instance.number': 'Instance number',
  endpoint: 'DICOM / WADO endpoint',

  // DiagnosticReport
  conclusion: 'Report conclusion',
  conclusionCode: 'Conclusion code',
  issued: 'Report issued',
  effectiveDateTime: 'Clinically relevant time',
  effectivePeriod: 'Effective period',
  result: 'Result Observation(s)',
  media: 'Embedded media',
  presentedForm: 'Presented form (PDF / …)',

  // Observation
  effectiveTiming: 'Effective timing',
  valueQuantity: 'Value (Quantity)',
  valueCodeableConcept: 'Value (CodeableConcept)',
  valueString: 'Value (string)',
  valueBoolean: 'Value (boolean)',
  valueInteger: 'Value (integer)',
  valueRange: 'Value (Range)',
  valueRatio: 'Value (Ratio)',
  valueSampledData: 'Value (SampledData)',
  valueTime: 'Value (time)',
  valueDateTime: 'Value (dateTime)',
  valuePeriod: 'Value (Period)',
  dataAbsentReason: 'Data absent reason',
  interpretation: 'Interpretation',
  referenceRange: 'Reference range',
  component: 'Component',
  method: 'Method',
  device: 'Device',

  // Bundle
  timestamp: 'Bundle timestamp',
  total: 'Search total',
  link: 'Bundle link(s)',
  'link.relation': 'Link relation',
  'link.url': 'Link URL',
  entry: 'Bundle entries',
  'entry.fullUrl': 'Entry fullUrl',
  'entry.resource': 'Contained resource',
  'entry.search': 'Search metadata',
  'entry.search.mode': 'Search mode (match / include)',
  'entry.search.score': 'Search score',
  'entry.request': 'Transaction request',
  'entry.request.method': 'HTTP method',
  'entry.request.url': 'Request URL',
  'entry.request.ifNoneMatch': 'If-None-Match',
  'entry.request.ifModifiedSince': 'If-Modified-Since',
  'entry.request.ifMatch': 'If-Match',
  'entry.request.ifNoneExist': 'If-None-Exist',
  'entry.response': 'Transaction response',
  'entry.response.status': 'Response status',
  'entry.response.location': 'Response location',
  'entry.response.etag': 'Response ETag',
  'entry.response.lastModified': 'Response lastModified',
  'entry.response.outcome': 'Response OperationOutcome',
  signature: 'Bundle signature',

  // OperationOutcome
  issue: 'OperationOutcome issue(s)',
  'issue.severity': 'Issue severity',
  'issue.code': 'Issue code',
  'issue.details': 'Issue details',
  'issue.diagnostics': 'Diagnostics text',
  'issue.location': 'XPath location (legacy)',
  'issue.expression': 'FHIRPath expression',

  // Practitioner / Encounter (common)
  qualification: 'Qualification',
  period: 'Period',
  'period.start': 'Period start',
  'period.end': 'Period end',
  class: 'Encounter class',
  serviceType: 'Service type',
  serviceProvider: 'Service provider',
  hospitalization: 'Hospitalization',
};

export function labelForPath(path: string): string {
  if (!path) return '';
  if (PATH_LABELS[path]) return PATH_LABELS[path];
  // Strip array indexes for lookup: entry[0].resource → entry.resource
  const normalized = path.replace(/\[\d+\]/g, '');
  if (PATH_LABELS[normalized]) return PATH_LABELS[normalized];
  // Drop leading resourceType if present: Patient.name.family
  const withoutRt = normalized.replace(
    /^(Patient|ServiceRequest|ImagingStudy|DiagnosticReport|Observation|Bundle|OperationOutcome|Practitioner|Encounter)\./,
    '',
  );
  if (withoutRt !== normalized && PATH_LABELS[withoutRt]) return PATH_LABELS[withoutRt];
  const leaf = normalized.split('.').pop() || '';
  if (PATH_LABELS[leaf]) return PATH_LABELS[leaf];
  return '';
}

export function resourceTypeLabel(resourceType: string): string {
  const map: Record<string, string> = {
    Patient: 'Demographics & identifiers',
    ServiceRequest: 'Order / request',
    ImagingStudy: 'DICOM study metadata',
    DiagnosticReport: 'Clinical / radiology report',
    Bundle: 'Collection of resources',
    OperationOutcome: 'Processing / validation result',
    Practitioner: 'Clinician / staff',
    Encounter: 'Visit / encounter',
    Observation: 'Observation / result value',
    Organization: 'Organization',
    Location: 'Location / room',
    Device: 'Device',
    Media: 'Media / image reference',
    DocumentReference: 'Document reference',
    Condition: 'Condition / problem',
    AllergyIntolerance: 'Allergy / intolerance',
    MedicationRequest: 'Medication request',
    Procedure: 'Procedure',
    Appointment: 'Appointment',
    Schedule: 'Schedule',
    Slot: 'Slot',
    Binary: 'Binary payload',
    Parameters: 'Parameters',
  };
  return map[resourceType] || 'FHIR resource';
}

export interface FhirHighlight {
  label: string;
  value: string;
}

function isObj(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

function codingText(cc: unknown): string {
  if (!isObj(cc)) return '';
  if (typeof cc.text === 'string' && cc.text.trim()) return cc.text.trim();
  if (Array.isArray(cc.coding)) {
    for (const c of cc.coding) {
      if (!isObj(c)) continue;
      if (typeof c.display === 'string' && c.display.trim()) return c.display.trim();
      if (typeof c.code === 'string' && c.code.trim()) return c.code.trim();
    }
  }
  return '';
}

function firstIdentifier(resource: Record<string, unknown>): string {
  if (!Array.isArray(resource.identifier)) return '';
  for (const id of resource.identifier) {
    if (isObj(id) && typeof id.value === 'string' && id.value.trim()) return id.value.trim();
  }
  return '';
}

function patientName(resource: Record<string, unknown>): string {
  if (!Array.isArray(resource.name) || !resource.name.length) return '';
  const n = resource.name[0];
  if (!isObj(n)) return '';
  if (typeof n.text === 'string' && n.text.trim()) return n.text.trim();
  const family = typeof n.family === 'string' ? n.family : '';
  const given = Array.isArray(n.given) ? n.given.filter((g) => typeof g === 'string').join(' ') : '';
  return [family, given].filter(Boolean).join(', ') || given || family;
}

function refDisplay(ref: unknown): string {
  if (!isObj(ref)) return '';
  if (typeof ref.display === 'string' && ref.display.trim()) return ref.display.trim();
  if (typeof ref.reference === 'string' && ref.reference.trim()) return ref.reference.trim();
  return '';
}

/** Key facts for the inspect highlight strip (resource-aware). */
export function extractHighlights(json: unknown): FhirHighlight[] {
  if (!isObj(json)) return [];
  const rt = typeof json.resourceType === 'string' ? json.resourceType : '';
  const out: FhirHighlight[] = [];

  if (rt === 'Patient') {
    const name = patientName(json);
    const mrn = firstIdentifier(json);
    if (name) out.push({ label: 'Name', value: name });
    if (mrn) out.push({ label: 'MRN / id', value: mrn });
    if (typeof json.gender === 'string') out.push({ label: 'Gender', value: json.gender });
    if (typeof json.birthDate === 'string') out.push({ label: 'DOB', value: json.birthDate });
  }

  if (rt === 'ServiceRequest') {
    if (typeof json.status === 'string') out.push({ label: 'Status', value: json.status });
    if (typeof json.intent === 'string') out.push({ label: 'Intent', value: json.intent });
    const code = codingText(json.code);
    if (code) out.push({ label: 'Code', value: code });
    const acc = firstIdentifier(json);
    if (acc) out.push({ label: 'Accession / id', value: acc });
    const subj = refDisplay(json.subject);
    if (subj) out.push({ label: 'Subject', value: subj });
  }

  if (rt === 'ImagingStudy') {
    if (typeof json.status === 'string') out.push({ label: 'Status', value: json.status });
    if (Array.isArray(json.modality) && json.modality[0]) {
      const m = json.modality[0];
      const mod = isObj(m) && typeof m.code === 'string' ? m.code : codingText(m);
      if (mod) out.push({ label: 'Modality', value: mod });
    }
    const acc = firstIdentifier(json);
    if (acc) out.push({ label: 'Accession / UID', value: acc });
    if (typeof json.numberOfInstances === 'number') {
      out.push({ label: 'Instances', value: String(json.numberOfInstances) });
    }
    const subj = refDisplay(json.subject);
    if (subj) out.push({ label: 'Subject', value: subj });
  }

  if (rt === 'DiagnosticReport') {
    if (typeof json.status === 'string') out.push({ label: 'Status', value: json.status });
    const code = codingText(json.code);
    if (code) out.push({ label: 'Code', value: code });
    const acc = firstIdentifier(json);
    if (acc) out.push({ label: 'Accession / id', value: acc });
    if (typeof json.conclusion === 'string' && json.conclusion.trim()) {
      out.push({
        label: 'Conclusion',
        value: json.conclusion.length > 80 ? `${json.conclusion.slice(0, 77)}…` : json.conclusion,
      });
    }
  }

  if (rt === 'Observation') {
    if (typeof json.status === 'string') out.push({ label: 'Status', value: json.status });
    const code = codingText(json.code);
    if (code) out.push({ label: 'Code', value: code });
    if (isObj(json.valueQuantity) && json.valueQuantity.value != null) {
      const u = typeof json.valueQuantity.unit === 'string' ? ` ${json.valueQuantity.unit}` : '';
      out.push({ label: 'Value', value: `${json.valueQuantity.value}${u}` });
    } else if (typeof json.valueString === 'string') {
      out.push({ label: 'Value', value: json.valueString });
    } else {
      const vc = codingText(json.valueCodeableConcept);
      if (vc) out.push({ label: 'Value', value: vc });
    }
  }

  if (rt === 'Bundle') {
    if (typeof json.type === 'string') out.push({ label: 'Type', value: json.type });
    if (typeof json.total === 'number') out.push({ label: 'Total', value: String(json.total) });
    if (Array.isArray(json.entry)) out.push({ label: 'Entries', value: String(json.entry.length) });
    if (typeof json.timestamp === 'string') out.push({ label: 'Timestamp', value: json.timestamp });
  }

  if (rt === 'OperationOutcome' && Array.isArray(json.issue) && json.issue[0] && isObj(json.issue[0])) {
    const issue = json.issue[0];
    if (typeof issue.severity === 'string') out.push({ label: 'Severity', value: issue.severity });
    if (typeof issue.code === 'string') out.push({ label: 'Code', value: issue.code });
    if (typeof issue.diagnostics === 'string') {
      out.push({
        label: 'Diagnostics',
        value: issue.diagnostics.length > 80 ? `${issue.diagnostics.slice(0, 77)}…` : issue.diagnostics,
      });
    }
  }

  if (out.length === 0 && typeof json.id === 'string') {
    out.push({ label: 'id', value: json.id });
  }

  return out.slice(0, 6);
}
