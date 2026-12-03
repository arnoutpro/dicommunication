export interface FhirSample {
  id: string;
  label: string;
  description: string;
  message: string;
}

/** Synthetic radiology / interface samples (no real PHI). */
export const FHIR_SAMPLES: FhirSample[] = [
  {
    id: 'patient',
    label: 'Patient — demographics',
    description: 'Minimal Patient with MRN identifier and name.',
    message: JSON.stringify(
      {
        resourceType: 'Patient',
        id: 'pat-jane-doe',
        meta: {
          versionId: '1',
          lastUpdated: '2026-03-15T10:30:00Z',
          profile: ['http://hl7.org/fhir/StructureDefinition/Patient'],
        },
        identifier: [
          {
            system: 'urn:oid:2.16.840.1.113883.2.4.6.3',
            value: 'MRN12345',
            type: { coding: [{ system: 'http://terminology.hl7.org/CodeSystem/v2-0203', code: 'MR' }] },
          },
        ],
        name: [{ use: 'official', family: 'Doe', given: ['Jane', 'A'] }],
        gender: 'female',
        birthDate: '1982-04-15',
        telecom: [{ system: 'phone', value: '555-123-4567', use: 'home' }],
        address: [
          {
            use: 'home',
            line: ['123 Main St'],
            city: 'City',
            state: 'ST',
            postalCode: '10001',
          },
        ],
      },
      null,
      2,
    ),
  },
  {
    id: 'service-request',
    label: 'ServiceRequest — imaging order',
    description: 'CT head order linked to Patient and Encounter.',
    message: JSON.stringify(
      {
        resourceType: 'ServiceRequest',
        id: 'sr-ct-head-77821',
        meta: { lastUpdated: '2026-03-15T10:25:00Z' },
        status: 'active',
        intent: 'order',
        category: [
          {
            coding: [
              {
                system: 'http://snomed.info/sct',
                code: '363679005',
                display: 'Imaging',
              },
            ],
          },
        ],
        code: {
          coding: [
            {
              system: 'http://www.ama-assn.org/go/cpt',
              code: '70450',
              display: 'CT HEAD/BRAIN W/O DYE',
            },
          ],
          text: 'CT HEAD WO CONTRAST',
        },
        subject: { reference: 'Patient/pat-jane-doe', display: 'DOE, Jane A' },
        authoredOn: '2026-03-15T10:25:00Z',
        requester: { reference: 'Practitioner/prac-smith', display: 'Dr John Smith' },
        reasonCode: [{ text: 'Persistent cough; rule out infiltrate' }],
        identifier: [{ system: 'urn:oid:1.2.3.4.5.6', value: 'ACC77821' }],
      },
      null,
      2,
    ),
  },
  {
    id: 'imaging-study',
    label: 'ImagingStudy — DICOM study',
    description: 'Completed CT study with accession and series count.',
    message: JSON.stringify(
      {
        resourceType: 'ImagingStudy',
        id: 'is-acc77821',
        meta: { lastUpdated: '2026-03-15T11:45:00Z' },
        status: 'available',
        subject: { reference: 'Patient/pat-jane-doe' },
        started: '2026-03-15T11:00:00Z',
        numberOfSeries: 2,
        numberOfInstances: 248,
        modality: [{ system: 'http://dicom.nema.org/resources/ontology/DCM', code: 'CT' }],
        identifier: [
          {
            system: 'urn:dicom:uid',
            value: 'urn:oid:1.2.840.113619.2.55.3.604688.123',
          },
          { type: { coding: [{ code: 'ACSN' }] }, value: 'ACC77821' },
        ],
        basedOn: [{ reference: 'ServiceRequest/sr-ct-head-77821' }],
        series: [
          {
            uid: '1.2.840.113619.2.55.3.604688.123.1',
            number: 1,
            modality: { system: 'http://dicom.nema.org/resources/ontology/DCM', code: 'CT' },
            description: 'Axial soft tissue',
            numberOfInstances: 120,
          },
          {
            uid: '1.2.840.113619.2.55.3.604688.123.2',
            number: 2,
            modality: { system: 'http://dicom.nema.org/resources/ontology/DCM', code: 'CT' },
            description: 'Axial brain',
            numberOfInstances: 128,
          },
        ],
      },
      null,
      2,
    ),
  },
  {
    id: 'diagnostic-report',
    label: 'DiagnosticReport — radiology result',
    description: 'Final report referencing ImagingStudy and ServiceRequest.',
    message: JSON.stringify(
      {
        resourceType: 'DiagnosticReport',
        id: 'dr-acc77821',
        meta: { lastUpdated: '2026-03-15T14:30:00Z' },
        status: 'final',
        category: [
          {
            coding: [
              {
                system: 'http://terminology.hl7.org/CodeSystem/v2-0074',
                code: 'RAD',
                display: 'Radiology',
              },
            ],
          },
        ],
        code: {
          coding: [
            {
              system: 'http://loinc.org',
              code: '18748-4',
              display: 'Diagnostic imaging study',
            },
          ],
          text: 'CT HEAD WO CONTRAST',
        },
        subject: { reference: 'Patient/pat-jane-doe', display: 'DOE, Jane A' },
        effectiveDateTime: '2026-03-15T11:00:00Z',
        issued: '2026-03-15T14:25:00Z',
        performer: [{ reference: 'Practitioner/prac-smith', display: 'Dr John Smith' }],
        basedOn: [{ reference: 'ServiceRequest/sr-ct-head-77821' }],
        imagingStudy: [{ reference: 'ImagingStudy/is-acc77821' }],
        conclusion: 'No acute intracranial abnormality.',
        identifier: [{ value: 'ACC77821' }],
      },
      null,
      2,
    ),
  },
  {
    id: 'bundle-searchset',
    label: 'Bundle — searchset',
    description: 'Patient search response with one match.',
    message: JSON.stringify(
      {
        resourceType: 'Bundle',
        id: 'bundle-patient-search',
        type: 'searchset',
        timestamp: '2026-03-15T10:30:00Z',
        total: 1,
        link: [
          {
            relation: 'self',
            url: 'https://fhir.example.org/Patient?identifier=MRN12345',
          },
        ],
        entry: [
          {
            fullUrl: 'https://fhir.example.org/Patient/pat-jane-doe',
            resource: {
              resourceType: 'Patient',
              id: 'pat-jane-doe',
              identifier: [{ system: 'urn:oid:2.16.840.1.113883.2.4.6.3', value: 'MRN12345' }],
              name: [{ family: 'Doe', given: ['Jane'] }],
              gender: 'female',
              birthDate: '1982-04-15',
            },
            search: { mode: 'match' },
          },
        ],
      },
      null,
      2,
    ),
  },
  {
    id: 'bundle-transaction',
    label: 'Bundle — transaction',
    description: 'Create Patient + ServiceRequest in one transaction.',
    message: JSON.stringify(
      {
        resourceType: 'Bundle',
        id: 'bundle-tx-order',
        type: 'transaction',
        timestamp: '2026-03-15T10:25:00Z',
        entry: [
          {
            fullUrl: 'urn:uuid:3f2b8c1e-6a4d-4e2f-9b7a-1c5d8e0f2a61',
            resource: {
              resourceType: 'Patient',
              identifier: [{ value: 'MRN12345' }],
              name: [{ family: 'Doe', given: ['Jane'] }],
              birthDate: '1982-04-15',
            },
            request: { method: 'POST', url: 'Patient' },
          },
          {
            fullUrl: 'urn:uuid:9d4e7a20-1b3c-4f58-8e6d-2a7b9c0d4e15',
            resource: {
              resourceType: 'ServiceRequest',
              status: 'active',
              intent: 'order',
              code: { text: 'CT HEAD WO CONTRAST' },
              subject: { reference: 'urn:uuid:3f2b8c1e-6a4d-4e2f-9b7a-1c5d8e0f2a61' },
              identifier: [{ value: 'ACC77821' }],
            },
            request: { method: 'POST', url: 'ServiceRequest' },
          },
        ],
      },
      null,
      2,
    ),
  },
  {
    id: 'operation-outcome',
    label: 'OperationOutcome — error',
    description: 'Validation failure response (educational sample).',
    message: JSON.stringify(
      {
        resourceType: 'OperationOutcome',
        id: 'oo-missing-subject',
        issue: [
          {
            severity: 'error',
            code: 'required',
            diagnostics: 'ServiceRequest.subject is required',
            expression: ['ServiceRequest.subject'],
          },
          {
            severity: 'warning',
            code: 'incomplete',
            diagnostics: 'No accession identifier found',
            expression: ['ServiceRequest.identifier'],
          },
        ],
      },
      null,
      2,
    ),
  },
  {
    id: 'patient-xml',
    label: 'Patient — FHIR XML',
    description: 'Same demographics as JSON Patient, pasted as FHIR XML (Format converts to JSON).',
    message: [
      '<?xml version="1.0" encoding="UTF-8"?>',
      '<Patient xmlns="http://hl7.org/fhir">',
      '  <id value="pat-jane-doe"/>',
      '  <identifier>',
      '    <system value="urn:oid:2.16.840.1.113883.2.4.6.3"/>',
      '    <value value="MRN12345"/>',
      '  </identifier>',
      '  <name>',
      '    <use value="official"/>',
      '    <family value="Doe"/>',
      '    <given value="Jane"/>',
      '  </name>',
      '  <gender value="female"/>',
      '  <birthDate value="1982-04-15"/>',
      '</Patient>',
    ].join('\n'),
  },
];
