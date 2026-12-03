/**
 * HL7 v2 data types for the fields the dictionary knows, and the names of their
 * components. Names follow v2.5.1; positions are the same in 2.3–2.8 for the
 * types listed here (CE and CWE share their first six components).
 */

const CODED = ['Identifier', 'Text', 'Name of Coding System', 'Alternate Identifier', 'Alternate Text', 'Name of Alternate Coding System'];

const PERSON_NAME = [
  'Family Name',
  'Given Name',
  'Second and Further Given Names or Initials',
  'Suffix',
  'Prefix',
  'Degree',
];

export const COMPONENTS: Record<string, string[]> = {
  CE: CODED,
  CWE: CODED,
  CNE: CODED,
  CQ: ['Quantity', 'Units'],
  CP: ['Price', 'Price Type', 'From Value', 'To Value', 'Range Units', 'Range Type'],
  CX: [
    'ID Number',
    'Check Digit',
    'Check Digit Scheme',
    'Assigning Authority',
    'Identifier Type Code',
    'Assigning Facility',
    'Effective Date',
    'Expiration Date',
  ],
  DLN: ['License Number', 'Issuing State, Province, Country', 'Expiration Date'],
  DR: ['Range Start Date/Time', 'Range End Date/Time'],
  ED: ['Source Application', 'Type of Data', 'Data Subtype', 'Encoding', 'Data'],
  EI: ['Entity Identifier', 'Namespace ID', 'Universal ID', 'Universal ID Type'],
  ELD: ['Segment ID', 'Segment Sequence', 'Field Position', 'Code Identifying Error'],
  ERL: ['Segment ID', 'Segment Sequence', 'Field Position', 'Field Repetition', 'Component Number', 'Sub-Component Number'],
  HD: ['Namespace ID', 'Universal ID', 'Universal ID Type'],
  MSG: ['Message Code', 'Trigger Event', 'Message Structure'],
  NDL: ['Name', 'Start Date/Time', 'End Date/Time', 'Point of Care', 'Room', 'Bed', 'Facility', 'Location Status', 'Patient Location Type', 'Building', 'Floor'],
  PL: ['Point of Care', 'Room', 'Bed', 'Facility', 'Location Status', 'Person Location Type', 'Building', 'Floor', 'Location Description'],
  /** IHE ZDS-1 Study Instance UID. */
  RP: ['Pointer', 'Application ID', 'Type of Data', 'Subtype'],
  PT: ['Processing ID', 'Processing Mode'],
  SN: ['Comparator', 'Num1', 'Separator/Suffix', 'Num2'],
  TQ: [
    'Quantity',
    'Interval',
    'Duration',
    'Start Date/Time',
    'End Date/Time',
    'Priority',
    'Condition',
    'Text',
    'Conjunction',
    'Order Sequencing',
    'Occurrence Duration',
    'Total Occurrences',
  ],
  TS: ['Time', 'Degree of Precision'],
  VID: ['Version ID', 'Internationalization Code', 'International Version ID'],
  XAD: [
    'Street Address',
    'Other Designation',
    'City',
    'State or Province',
    'Zip or Postal Code',
    'Country',
    'Address Type',
    'Other Geographic Designation',
    'County/Parish Code',
    'Census Tract',
  ],
  XCN: [
    'ID Number',
    ...PERSON_NAME,
    'Source Table',
    'Assigning Authority',
    'Name Type Code',
    'Identifier Check Digit',
    'Check Digit Scheme',
    'Identifier Type Code',
    'Assigning Facility',
  ],
  XON: [
    'Organization Name',
    'Organization Name Type Code',
    'ID Number',
    'Check Digit',
    'Check Digit Scheme',
    'Assigning Authority',
    'Identifier Type Code',
    'Assigning Facility',
    'Name Representation Code',
    'Organization Identifier',
  ],
  XPN: [...PERSON_NAME, 'Name Type Code', 'Name Representation Code'],
  XTN: [
    'Telephone Number',
    'Telecommunication Use Code',
    'Telecommunication Equipment Type',
    'Email Address',
    'Country Code',
    'Area/City Code',
    'Local Number',
    'Extension',
    'Any Text',
  ],
};

const FIELD_TYPES: Record<string, Record<number, string>> = {
  MSH: { 3: 'HD', 4: 'HD', 5: 'HD', 6: 'HD', 7: 'TS', 9: 'MSG', 11: 'PT', 12: 'VID', 21: 'EI' },
  EVN: { 2: 'TS', 3: 'TS', 5: 'XCN', 6: 'TS', 7: 'HD' },
  PID: {
    2: 'CX', 3: 'CX', 4: 'CX', 5: 'XPN', 6: 'XPN', 7: 'TS', 10: 'CE', 11: 'XAD', 13: 'XTN', 14: 'XTN',
    15: 'CE', 16: 'CE', 18: 'CX', 20: 'DLN', 22: 'CE', 29: 'TS',
  },
  PD1: { 3: 'XON', 4: 'XCN', 12: 'CE' },
  PV1: { 3: 'PL', 6: 'PL', 7: 'XCN', 8: 'XCN', 9: 'XCN', 19: 'CX', 44: 'TS', 45: 'TS' },
  MRG: { 1: 'CX', 2: 'CX', 3: 'CX', 5: 'CX', 7: 'XPN' },
  ORC: { 2: 'EI', 3: 'EI', 4: 'EI', 7: 'TQ', 9: 'TS', 10: 'XCN', 12: 'XCN', 13: 'PL', 15: 'TS', 16: 'CE', 17: 'CE', 21: 'XON' },
  OBR: {
    2: 'EI', 3: 'EI', 4: 'CE', 6: 'TS', 7: 'TS', 8: 'TS', 14: 'TS', 16: 'XCN', 22: 'TS', 27: 'TQ',
    31: 'CE', 32: 'NDL', 34: 'NDL', 36: 'TS', 44: 'CE', 45: 'CE',
  },
  OBX: { 3: 'CE', 6: 'CE', 14: 'TS', 15: 'CE', 16: 'XCN', 17: 'CE', 18: 'EI', 19: 'TS' },
  MSA: { 6: 'CE' },
  ERR: { 1: 'ELD', 2: 'ERL', 3: 'CWE', 5: 'CWE' },
  NTE: { 4: 'CE' },
  TQ1: { 2: 'CQ', 7: 'TS', 8: 'TS', 9: 'CWE' },
  SCH: { 1: 'EI', 2: 'EI', 6: 'CE', 7: 'CE', 8: 'CE', 11: 'TQ', 16: 'XCN', 19: 'PL', 20: 'XCN', 25: 'CE' },
  FT1: { 4: 'DR', 7: 'CE', 11: 'CP', 16: 'PL', 20: 'XCN', 21: 'XCN', 25: 'CE' },
  DG1: { 3: 'CE', 5: 'TS' },
  ZDS: { 1: 'RP' },
};

/**
 * Data type of a field, or '' when unknown. OBX-5 takes its type from OBX-2
 * (`obxValueType`), so a CE result is split like any other CE.
 */
export function fieldType(segmentId: string, fieldIndex: number, obxValueType = ''): string {
  if (segmentId === 'OBX' && fieldIndex === 5) {
    return obxValueType.trim().toUpperCase();
  }
  return FIELD_TYPES[segmentId]?.[fieldIndex] ?? '';
}

/** Name of component `position` (1-based) of `type`, or "Component n" when unknown. */
export function componentLabel(type: string, position: number): string {
  return COMPONENTS[type]?.[position - 1] ?? `Component ${position}`;
}
