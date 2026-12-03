export interface Hl7Sample {
  id: string;
  label: string;
  description: string;
  message: string;
}

/** Synthetic radiology / interface samples for the workbench (no real PHI). */
export const HL7_SAMPLES: Hl7Sample[] = [
  {
    id: 'orm-o01',
    label: 'ORM^O01 — Radiology order',
    description: 'New imaging order (CT head) with patient and accession.',
    message: [
      'MSH|^~\\&|RIS|HOSPITAL|PACS|IMAGING|20260315103000||ORM^O01^ORM_O01|MSG00001|P|2.5',
      'PID|1||MRN12345^^^HOSPITAL^MR||DOE^JANE^A||19820415|F|||123 MAIN ST^^CITY^ST^10001||5551234567',
      'PV1|1|O|RAD^CT1||||DOC001^SMITH^JOHN^^^^^^NPI',
      'ORC|NW|ORD77821|ACC77821||||||20260315102500|||DOC001^SMITH^JOHN',
      'OBR|1|ORD77821|ACC77821|70450^CT HEAD WO CONTRAST^C4|||20260315110000|||||||||DOC001^SMITH^JOHN||||||20260315103000|||||1^^^20260315110000^^R',
    ].join('\r'),
  },
  {
    id: 'orm-ca',
    label: 'ORM^O01 — Cancel order',
    description: 'Cancel (CA) for an existing accession — MWL should drop/flag the item.',
    message: [
      'MSH|^~\\&|RIS|HOSPITAL|PACS|IMAGING|20260315104500||ORM^O01^ORM_O01|MSG00008|P|2.5',
      'PID|1||MRN12345^^^HOSPITAL^MR||DOE^JANE^A||19820415|F',
      'ORC|CA|ORD77821|ACC77821||||||20260315104400|||DOC001^SMITH^JOHN',
      'OBR|1|ORD77821|ACC77821|70450^CT HEAD WO CONTRAST^C4|||20260315110000',
    ].join('\r'),
  },
  {
    id: 'oru-r01',
    label: 'ORU^R01 — Result',
    description: 'Preliminary radiology result with report text in OBX.',
    message: [
      'MSH|^~\\&|PACS|IMAGING|EMR|HOSPITAL|20260315143000||ORU^R01^ORU_R01|MSG00042|P|2.5',
      'PID|1||MRN12345^^^HOSPITAL^MR||DOE^JANE^A||19820415|F',
      'ORC|RE|ORD77821|ACC77821',
      'OBR|1|ORD77821|ACC77821|70450^CT HEAD WO CONTRAST^C4|||20260315110000|||||||||DOC001^SMITH^JOHN||||||20260315142500|||P',
      'OBX|1|TX|70450&IMP|1|No acute intracranial abnormality.||||||P|||20260315142500',
    ].join('\r'),
  },
  {
    id: 'adt-a08',
    label: 'ADT^A08 — Patient update',
    description: 'Demographic update that often breaks priors matching.',
    message: [
      'MSH|^~\\&|ADT|HOSPITAL|PACS|IMAGING|20260315090000||ADT^A08^ADT_A08|MSG00017|P|2.5',
      'EVN|A08|20260315090000',
      'PID|1||MRN12345^^^HOSPITAL^MR~OLD999^^^HOSPITAL^MR||DOE^JANE^A||19820415|F|||123 MAIN ST^^CITY^ST^10001',
      'PV1|1|I|3W^301^A||||DOC001^SMITH^JOHN',
    ].join('\r'),
  },
  {
    id: 'adt-a40',
    label: 'ADT^A40 — Merge',
    description: 'Patient merge — MRN survivor / victim pattern.',
    message: [
      'MSH|^~\\&|ADT|HOSPITAL|PACS|IMAGING|20260315120000||ADT^A40^ADT_A39|MSG00055|P|2.5',
      'EVN|A40|20260315120000',
      'PID|1||MRN12345^^^HOSPITAL^MR||DOE^JANE^A||19820415|F',
      'MRG|MRN99999^^^HOSPITAL^MR',
    ].join('\r'),
  },
  {
    id: 'siu-s12',
    label: 'SIU^S12 — New appointment',
    description: 'Scheduling notification (simplified) for an imaging slot.',
    message: [
      'MSH|^~\\&|SCH|HOSPITAL|RIS|IMAGING|20260314080000||SIU^S12^SIU_S12|MSG00060|P|2.5',
      'SCH|APT100|FILL200||||BOOK||CT|||^^^20260315110000||||||||^CT ROOM 1|DOC001^SMITH^JOHN|||||Booked',
      'PID|1||MRN12345^^^HOSPITAL^MR||DOE^JANE^A||19820415|F',
      'PV1|1|O|RAD^CT1',
    ].join('\r'),
  },
  {
    id: 'dft-p03',
    label: 'DFT^P03 — Charge post',
    description: 'Simple financial transaction tied to a procedure code.',
    message: [
      'MSH|^~\\&|BILLING|HOSPITAL|PACS|IMAGING|20260315150000||DFT^P03^DFT_P03|MSG00070|P|2.5',
      'EVN|P03|20260315150000',
      'PID|1||MRN12345^^^HOSPITAL^MR||DOE^JANE^A||19820415|F',
      'FT1|1|TX900||20260315150000||CG|70450^CT HEAD WO CONTRAST^C4|||1|250.00|||||RAD^CT1|||||DOC001^SMITH^JOHN',
    ].join('\r'),
  },
  {
    id: 'ack-aa',
    label: 'ACK — Accept (AA)',
    description: 'Application accept acknowledging MSG00001.',
    message: [
      'MSH|^~\\&|PACS|IMAGING|RIS|HOSPITAL|20260315103001||ACK^O01^ACK|ACK00001|P|2.5',
      'MSA|AA|MSG00001',
    ].join('\r'),
  },
  {
    id: 'ack-ae',
    label: 'ACK — Error (AE)',
    description: 'Application error with ERR detail for a missing PID.',
    message: [
      'MSH|^~\\&|PACS|IMAGING|RIS|HOSPITAL|20260315103100||ACK^O01^ACK|ACK00009|P|2.5',
      'MSA|AE|MSG00001|Missing required patient identifier',
      'ERR||PID^1^3|101^Required field missing^HL70357|E',
    ].join('\r'),
  },
  {
    id: 'ack-bad-msa',
    label: 'ACK — Bad control ID echo',
    description: 'Broken ACK: MSA-2 does not match a plausible inbound control ID (for validation demos).',
    message: [
      'MSH|^~\\&|PACS|IMAGING|RIS|HOSPITAL|20260315103200||ACK^O01^ACK|ACK00011|P|2.5',
      'MSA|AA|',
    ].join('\r'),
  },
];
