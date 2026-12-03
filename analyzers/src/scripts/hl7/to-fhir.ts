import type { Hl7Field, Hl7ParsedMessage, Hl7Segment } from './parser';
import { decodeHl7Escapes } from './parser';

/**
 * HL7 v2 → FHIR R4, following the segment maps of the HL7 v2-to-FHIR
 * Implementation Guide for the messages a radiology department sees most:
 * ORM^O01 / OMI^O23 orders, ORU^R01 results and ADT A01/A04/A08.
 *
 * The result is a transaction Bundle plus a row per v2 field saying where it
 * went (or why it went nowhere). Nothing is invented: identifier systems,
 * local code systems and missing time zones are left out and called out.
 */

export interface MapRow {
  /** v2 position: PID-5, PID-3[2].1, OBX-5 (#3). */
  v2: string;
  value: string;
  /** FHIR element, e.g. Patient.name[0].family; empty when not mapped. */
  fhir: string;
  note?: string;
}

export interface FhirConversion {
  typeKey: string;
  supported: boolean;
  /** Why the message isn't converted (unsupported type, no MSH). */
  reason?: string;
  bundle?: Record<string, unknown>;
  /** Resource types in entry order, for the summary line. */
  resources: string[];
  rows: MapRow[];
  /** v2 fields with a value that the mapping left out. */
  unmapped: MapRow[];
}

export interface ConvertOptions {
  /** Sender's UTC offset (+01:00) for v2 times that carry none. */
  tzOffset?: string;
}

export const SUPPORTED_TYPES = ['ORM^O01', 'OMI^O23', 'ORU^R01', 'ADT^A01', 'ADT^A04', 'ADT^A08'];

const V2_0203 = 'http://terminology.hl7.org/CodeSystem/v2-0203';

/** CE/CWE coding-system names (component 3) with a FHIR URI. */
const CODE_SYSTEMS: Record<string, string> = {
  LN: 'http://loinc.org',
  SCT: 'http://snomed.info/sct',
  SNM: 'http://snomed.info/sct',
  SNOMED: 'http://snomed.info/sct',
  I10: 'http://hl7.org/fhir/sid/icd-10',
  I10C: 'http://hl7.org/fhir/sid/icd-10-cm',
  I9C: 'http://hl7.org/fhir/sid/icd-9-cm',
  C4: 'http://www.ama-assn.org/go/cpt',
  CPT: 'http://www.ama-assn.org/go/cpt',
  CPT4: 'http://www.ama-assn.org/go/cpt',
  RADLEX: 'http://radlex.org',
  RID: 'http://radlex.org',
  DCM: 'http://dicom.nema.org/resources/ontology/DCM',
  UCUM: 'http://unitsofmeasure.org',
};

const GENDER: Record<string, string> = { M: 'male', F: 'female', O: 'other', A: 'other', U: 'unknown', N: 'unknown' };

const ENCOUNTER_CLASS: Record<string, [string, string]> = {
  I: ['IMP', 'inpatient encounter'],
  O: ['AMB', 'ambulatory'],
  E: ['EMER', 'emergency'],
  P: ['PRENC', 'pre-admission'],
};

/** Table 0038 (order status) → ServiceRequest.status. */
const ORDER_STATUS: Record<string, string> = {
  A: 'active', CA: 'revoked', CM: 'completed', DC: 'revoked', ER: 'entered-in-error',
  HD: 'on-hold', IP: 'active', RP: 'revoked', SC: 'active',
};

/** Table 0119 (order control) → ServiceRequest.status, when ORC-5 is empty. */
const ORDER_CONTROL_STATUS: Record<string, string> = {
  NW: 'active', OK: 'active', SC: 'active', XO: 'active', RL: 'active', SN: 'active',
  CA: 'revoked', OC: 'revoked', DC: 'revoked', OD: 'revoked', CR: 'revoked', HD: 'on-hold', OH: 'on-hold',
};

/** Table 0123 (result status) → DiagnosticReport.status. */
const REPORT_STATUS: Record<string, string> = {
  O: 'registered', I: 'registered', S: 'registered', A: 'partial', P: 'preliminary',
  R: 'preliminary', C: 'corrected', F: 'final', X: 'cancelled',
};

/** Table 0085 (observation result status) → Observation.status. */
const OBSERVATION_STATUS: Record<string, string> = {
  C: 'corrected', D: 'entered-in-error', W: 'entered-in-error', F: 'final', U: 'final',
  I: 'registered', O: 'registered', P: 'preliminary', R: 'preliminary', S: 'preliminary', X: 'cancelled',
};

/** Report sections in the legacy CODE&SECTION form of OBX-3. */
const REPORT_SECTIONS: Record<string, string> = {
  IMP: 'Impression', GDT: 'Report text', ADT: 'Addendum', REC: 'Recommendation', FND: 'Findings', TCM: 'Technician comment',
};

const PRIORITY: Record<string, string> = { S: 'stat', A: 'asap', R: 'routine', T: 'urgent' };

const MARITAL = new Set(['A', 'D', 'I', 'L', 'M', 'P', 'S', 'T', 'U', 'W']);

/** Why a v2 field with a value went nowhere, where the reason is specific. */
const NOT_MAPPED: Record<string, string> = {
  'MSH-3': 'MessageHeader.source: only in a FHIR message Bundle, and this is a transaction.',
  'MSH-4': 'MessageHeader.source: only in a FHIR message Bundle, and this is a transaction.',
  'MSH-5': 'MessageHeader.destination: only in a FHIR message Bundle, and this is a transaction.',
  'MSH-6': 'MessageHeader.destination: only in a FHIR message Bundle, and this is a transaction.',
  'MSH-11': 'Processing ID has no place in a transaction Bundle.',
  'EVN-1': 'The v2-to-FHIR IG maps EVN to Provenance; left out here.',
  'EVN-2': 'The v2-to-FHIR IG maps EVN to Provenance; left out here.',
  'EVN-5': 'The v2-to-FHIR IG maps EVN to Provenance; left out here.',
  'EVN-6': 'The v2-to-FHIR IG maps EVN to Provenance; left out here.',
  'PID-1': 'Set ID only numbers segments in v2.',
  'PID-10': 'Race is a US Core extension; which one depends on the site.',
  'PID-18': 'Account number belongs on an Account resource, outside this mapping.',
  'PV1-1': 'Set ID only numbers segments in v2.',
  'ORC-1': 'Order control is the v2 action (NW new, CA cancel, RE results to follow); in an order it sets ServiceRequest.status when ORC-5 is empty.',
  'ORC-10': 'Entered-by goes to Provenance in the IG; left out here.',
  'ORC-13': 'Enterer’s location has no ServiceRequest element.',
  'ORC-17': 'Entering organization goes to Provenance in the IG; left out here.',
  'ORC-21': 'Ordering facility would be an Organization resource; left out here.',
  'OBR-1': 'Set ID only numbers segments in v2.',
  'OBX-1': 'Set ID only numbers segments in v2.',
  'OBX-2': 'Value type chose the FHIR value[x] type.',
  'OBX-4': 'Sub-ID only groups OBX segments in v2.',
  'OBX-18': 'Equipment would be a Device resource; left out here.',
  'NTE-1': 'Set ID only numbers segments in v2.',
  'TQ1-1': 'Set ID only numbers segments in v2.',
  'ZDS-1': 'The Study Instance UID belongs on ImagingStudy.identifier (urn:oid:…) once the study exists.',
  'IPC-3': 'The Study Instance UID belongs on ImagingStudy.identifier (urn:oid:…) once the study exists.',
  'IPC-4': 'Scheduled Procedure Step ID belongs to the DICOM worklist, not ServiceRequest.',
  'IPC-5': 'Modality belongs on ImagingStudy.modality once the study exists.',
  'IPC-9': 'The station AE Title is DICOM network configuration, not FHIR.',
};

function isEmptyValue(v: unknown): boolean {
  if (v === undefined || v === null || v === '') return true;
  if (Array.isArray(v)) return v.length === 0;
  if (typeof v === 'object') return Object.keys(v as object).length === 0;
  return false;
}

/** Drop empty strings, arrays and objects so the JSON only carries what the message had. */
function prune<T>(value: T): T {
  if (Array.isArray(value)) {
    return value.map(prune).filter((v) => !isEmptyValue(v)) as T;
  }
  if (value && typeof value === 'object') {
    const out: Record<string, unknown> = {};
    for (const [k, v] of Object.entries(value as Record<string, unknown>)) {
      const p = prune(v);
      if (!isEmptyValue(p)) out[k] = p;
    }
    return out as T;
  }
  return value;
}

/** Stable UUID from text, so the same message gives the same Bundle. */
function stableUuid(text: string): string {
  let hex = '';
  for (let seed = 0; seed < 4; seed++) {
    let h = 0x811c9dc5 ^ seed;
    for (let i = 0; i < text.length; i++) {
      h ^= text.charCodeAt(i);
      h = Math.imul(h, 0x01000193);
    }
    hex += (h >>> 0).toString(16).padStart(8, '0');
  }
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-4${hex.slice(13, 16)}-8${hex.slice(17, 20)}-${hex.slice(20, 32)}`;
}

export function hl7ToFhir(parsed: Hl7ParsedMessage, options: ConvertOptions = {}): FhirConversion {
  const typeKey = [parsed.meta.messageType, parsed.meta.triggerEvent].filter(Boolean).join('^');
  const empty: FhirConversion = { typeKey, supported: false, resources: [], rows: [], unmapped: [] };
  if (!parsed.segments.some((s) => s.id === 'MSH')) {
    return { ...empty, reason: 'There is no MSH segment, so the message type is unknown.' };
  }
  if (!SUPPORTED_TYPES.includes(typeKey)) {
    return {
      ...empty,
      reason: `${typeKey || 'This message type'} isn’t mapped yet. This version maps ORM^O01 and OMI^O23 orders, ORU^R01 results, and ADT A01, A04 and A08.`,
    };
  }

  const enc = parsed.encoding;
  const tz = normalizeOffset(options.tzOffset ?? '');
  const rows: MapRow[] = [];
  const used = new Set<string>();
  const entries: Record<string, unknown>[] = [];
  const resources: string[] = [];
  const counts: Record<string, number> = {};

  // ── small readers ────────────────────────────────────────────────
  const fieldOf = (seg: Hl7Segment | undefined, n: number): Hl7Field | undefined =>
    seg?.fields.find((f) => f.index === n);
  const raw = (seg: Hl7Segment | undefined, n: number): string => fieldOf(seg, n)?.raw ?? '';
  const text = (v: string): string => decodeHl7Escapes(v, enc, parsed.fieldSeparator) ?? v;
  /** Component c (1-based) of repetition r, decoded. */
  const comp = (seg: Hl7Segment | undefined, n: number, c: number, r = 0): string =>
    text(fieldOf(seg, n)?.repeats[r]?.[c - 1]?.raw ?? '');
  const reps = (seg: Hl7Segment | undefined, n: number): number => {
    const f = fieldOf(seg, n);
    return f && f.raw ? f.repeats.length : 0;
  };
  const subs = (seg: Hl7Segment | undefined, n: number, c: number): string[] =>
    (fieldOf(seg, n)?.repeats[0]?.[c - 1]?.subcomponents ?? []).map(text);

  const tag = (seg: Hl7Segment, n: number, suffix = '') => {
    const count = parsed.segments.filter((s) => s.id === seg.id).length;
    const nth = count > 1 ? ` (#${parsed.segments.filter((s) => s.id === seg.id).indexOf(seg) + 1})` : '';
    return `${seg.id}-${n}${suffix}${nth}`;
  };
  const map = (seg: Hl7Segment, n: number, fhir: string, value?: string, note?: string, suffix = '') => {
    used.add(`${seg.index}:${n}`);
    rows.push({ v2: tag(seg, n, suffix), value: value ?? text(raw(seg, n)), fhir, note });
  };
  /** Fields with a value that this mapping deliberately leaves out, with the reason. */
  const skipped: MapRow[] = [];
  const skip = (seg: Hl7Segment, n: number, note: string) => {
    used.add(`${seg.index}:${n}`);
    skipped.push({ v2: tag(seg, n), value: text(raw(seg, n)), fhir: '', note });
  };

  // ── value builders ───────────────────────────────────────────────
  const dateOf = (v: string, kind: 'date' | 'dateTime' | 'instant'): { value?: string; note?: string } => {
    const m = /^(\d{4})(\d{2})?(\d{2})?(?:(\d{2})(\d{2})?(\d{2})?(\.\d+)?)?([+-]\d{4})?$/.exec(v.trim());
    if (!m) return { note: `“${v}” is not a v2 date/time.` };
    const [, y, mo, d, hh, mi, ss, frac, off] = m;
    const date = [y, mo, d].filter(Boolean).join('-');
    if (kind === 'date' || !hh) {
      if (kind === 'instant') return { note: 'FHIR instant needs a full date and time with a time zone.' };
      return { value: date };
    }
    const zone = off ? `${off.slice(0, 3)}:${off.slice(3)}` : tz;
    if (!zone || !d) {
      if (kind === 'instant') {
        return { note: 'FHIR instant needs a time zone, and this time has none. Set the sender’s UTC offset to keep it.' };
      }
      return { value: date, note: 'Time dropped: FHIR needs a time zone with a time, and this one has none. Set the sender’s UTC offset to keep it.' };
    }
    return { value: `${date}T${hh}:${mi ?? '00'}:${ss ?? '00'}${frac ?? ''}${zone}` };
  };

  const codeable = (seg: Hl7Segment | undefined, n: number, r = 0): { cc?: Record<string, unknown>; note?: string } => {
    let code = comp(seg, n, 1, r);
    let display = comp(seg, n, 2, r);
    const sysName = comp(seg, n, 3, r);
    if (!code && !display) return {};
    // Older radiology feeds put the report section after the code: 70450&IMP.
    const legacy = /^(.+)&(IMP|GDT|ADT|REC|FND|TCM)$/i.exec(code);
    let legacyNote = '';
    if (legacy) {
      code = legacy[1];
      const section = REPORT_SECTIONS[legacy[2].toUpperCase()];
      display ||= section;
      legacyNote = `“&${legacy[2]}” is the old radiology way to mark the report section (${section}); the code is ${code} and the section becomes the text.`;
    }
    const system = systemFor(sysName);
    const coding: Record<string, unknown>[] = [];
    if (code) coding.push({ system, code, display: display || undefined });
    const altCode = comp(seg, n, 4, r);
    if (altCode) coding.push({ system: systemFor(comp(seg, n, 6, r)), code: altCode, display: comp(seg, n, 5, r) || undefined });
    const notes = [
      legacyNote,
      code && sysName && !system ? `“${sysName}” is a local code system with no FHIR URI; set coding.system to your site’s URI.` : '',
    ].filter(Boolean);
    return { cc: { coding, text: display || undefined }, note: notes.join(' ') || undefined };
  };

  const practitionerRef = (seg: Hl7Segment, n: number, r = 0): Record<string, unknown> | undefined => {
    const id = comp(seg, n, 1, r);
    const name = [comp(seg, n, 6, r), comp(seg, n, 3, r), comp(seg, n, 4, r), comp(seg, n, 2, r)].filter(Boolean).join(' ');
    if (!id && !name) return undefined;
    const authority = comp(seg, n, 9, r);
    return { type: 'Practitioner', identifier: id ? { value: id, assigner: authority ? { display: authority } : undefined } : undefined, display: name || undefined };
  };

  /** NDL (OBR-32): the name is component 1, split into subcomponents ID&Family&Given. */
  const ndlRef = (seg: Hl7Segment, n: number): Record<string, unknown> | undefined => {
    const parts = subs(seg, n, 1);
    const [id, family, given] = parts;
    const name = [given, family].filter(Boolean).join(' ');
    if (!id && !name) return undefined;
    return { type: 'Practitioner', identifier: id ? { value: id } : undefined, display: name || undefined };
  };

  const identifierFromEi = (seg: Hl7Segment, n: number, typeCode: string, typeText: string): Record<string, unknown> | undefined => {
    const value = comp(seg, n, 1);
    if (!value) return undefined;
    const universal = comp(seg, n, 3);
    const universalType = comp(seg, n, 4).toUpperCase();
    return {
      type: { coding: [{ system: V2_0203, code: typeCode, display: typeText }] },
      system: universal && universalType === 'ISO' ? `urn:oid:${universal}` : undefined,
      value,
      assigner: comp(seg, n, 2) ? { display: comp(seg, n, 2) } : undefined,
    };
  };

  const addEntry = (resourceType: string, resource: Record<string, unknown>, request: Record<string, unknown>): string => {
    counts[resourceType] = (counts[resourceType] ?? 0) + 1;
    const fullUrl = `urn:uuid:${stableUuid(`${parsed.raw}|${resourceType}|${counts[resourceType]}`)}`;
    entries.push({ fullUrl, resource: { resourceType, ...resource }, request });
    resources.push(resourceType);
    return fullUrl;
  };

  // ── MSH → Bundle ─────────────────────────────────────────────────
  const msh = parsed.segments.find((s) => s.id === 'MSH')!;
  const bundleMeta: Record<string, unknown> = {};
  map(msh, 9, '(chooses this mapping)');
  const typeRow = rows[rows.length - 1];
  if (raw(msh, 10)) {
    bundleMeta.identifier = { value: text(raw(msh, 10)) };
    map(msh, 10, 'Bundle.identifier.value');
  }
  if (raw(msh, 7)) {
    const ts = dateOf(raw(msh, 7), 'instant');
    if (ts.value) {
      bundleMeta.timestamp = ts.value;
      map(msh, 7, 'Bundle.timestamp', undefined, ts.note);
    } else {
      skip(msh, 7, ts.note ?? 'Not a v2 date/time.');
    }
  }
  if (raw(msh, 12)) map(msh, 12, '(read as v2.x)', undefined, 'FHIR R4 output; v2 versions 2.3–2.8 map the same way for these fields.');

  // ── PID → Patient ────────────────────────────────────────────────
  const pid = parsed.segments.find((s) => s.id === 'PID');
  const isUpdate = typeKey === 'ADT^A08';
  let patientUrl = '';
  let patientSearch = '';
  if (pid) {
    const patient: Record<string, unknown> = {};
    const identifiers: Record<string, unknown>[] = [];
    for (let r = 0; r < reps(pid, 3); r++) {
      const value = comp(pid, 3, 1, r);
      if (!value) continue;
      const authority = comp(pid, 3, 4, r);
      const typeCode = comp(pid, 3, 5, r);
      identifiers.push({
        type: typeCode ? { coding: [{ system: V2_0203, code: typeCode }] } : undefined,
        value,
        assigner: authority ? { display: authority } : undefined,
      });
      const i = identifiers.length - 1;
      const suffix = reps(pid, 3) > 1 ? `[${r + 1}]` : '';
      map(pid, 3, `Patient.identifier[${i}].value`, value,
        'No identifier.system: v2 names the assigning authority but has no URI for it. Set the system your FHIR server uses.', `${suffix}.1`);
      if (authority) map(pid, 3, `Patient.identifier[${i}].assigner.display`, authority, undefined, `${suffix}.4`);
      if (typeCode) map(pid, 3, `Patient.identifier[${i}].type`, typeCode, 'Coded in v2 table 0203.', `${suffix}.5`);
      if (!patientSearch) patientSearch = `identifier=${encodeURIComponent(value)}`;
    }
    if (raw(pid, 2) && !identifiers.length) {
      identifiers.push({ value: comp(pid, 2, 1) });
      map(pid, 2, 'Patient.identifier[0].value', comp(pid, 2, 1), 'PID-2 is deprecated; used because PID-3 is empty.');
    }
    if (raw(pid, 19)) {
      identifiers.push({ type: { coding: [{ system: V2_0203, code: 'SS' }] }, system: 'http://hl7.org/fhir/sid/us-ssn', value: comp(pid, 19, 1) });
      map(pid, 19, `Patient.identifier[${identifiers.length - 1}]`, undefined, 'US Social Security number system.');
    }
    patient.identifier = identifiers;

    const names: Record<string, unknown>[] = [];
    for (let r = 0; r < reps(pid, 5); r++) {
      const family = comp(pid, 5, 1, r);
      const given = [comp(pid, 5, 2, r), comp(pid, 5, 3, r)].filter(Boolean);
      if (!family && !given.length) continue;
      const nameType = comp(pid, 5, 7, r);
      const use = nameType === 'L' ? 'official' : nameType === 'M' ? 'maiden' : nameType === 'D' ? 'usual' : nameType === 'A' ? 'nickname' : undefined;
      names.push({
        use,
        family: family || undefined,
        given,
        suffix: comp(pid, 5, 4, r) ? [comp(pid, 5, 4, r)] : undefined,
        prefix: comp(pid, 5, 5, r) ? [comp(pid, 5, 5, r)] : undefined,
      });
      const i = names.length - 1;
      const sfx = reps(pid, 5) > 1 ? `[${r + 1}]` : '';
      if (family) map(pid, 5, `Patient.name[${i}].family`, family, undefined, `${sfx}.1`);
      if (given.length) map(pid, 5, `Patient.name[${i}].given`, given.join(' '), undefined, `${sfx}.2–3`);
      if (comp(pid, 5, 4, r)) map(pid, 5, `Patient.name[${i}].suffix`, comp(pid, 5, 4, r), undefined, `${sfx}.4`);
      if (comp(pid, 5, 5, r)) map(pid, 5, `Patient.name[${i}].prefix`, comp(pid, 5, 5, r), undefined, `${sfx}.5`);
      if (nameType) map(pid, 5, `Patient.name[${i}].use`, nameType, use ? `${nameType} → ${use}` : 'No FHIR name use for this code.', `${sfx}.7`);
    }
    patient.name = names;

    if (raw(pid, 6)) {
      const maiden = comp(pid, 6, 1);
      patient.extension = [{ url: 'http://hl7.org/fhir/StructureDefinition/patient-mothersMaidenName', valueString: maiden }];
      map(pid, 6, 'Patient.extension (mothersMaidenName)', maiden);
    }
    if (raw(pid, 7)) {
      const d = dateOf(raw(pid, 7), 'date');
      if (d.value) {
        patient.birthDate = d.value;
        map(pid, 7, 'Patient.birthDate', undefined, raw(pid, 7).length > 8 ? 'birthDate is a date; the time of birth is dropped.' : undefined);
      } else skip(pid, 7, d.note ?? '');
    }
    if (raw(pid, 8)) {
      const g = GENDER[raw(pid, 8).toUpperCase()];
      if (g) {
        patient.gender = g;
        map(pid, 8, 'Patient.gender', undefined, `${raw(pid, 8)} → ${g}`);
      } else skip(pid, 8, `“${raw(pid, 8)}” has no FHIR gender.`);
    }
    const addresses: Record<string, unknown>[] = [];
    for (let r = 0; r < reps(pid, 11); r++) {
      const line = [comp(pid, 11, 1, r), comp(pid, 11, 2, r)].filter(Boolean);
      addresses.push({
        line,
        city: comp(pid, 11, 3, r) || undefined,
        state: comp(pid, 11, 4, r) || undefined,
        postalCode: comp(pid, 11, 5, r) || undefined,
        country: comp(pid, 11, 6, r) || undefined,
      });
    }
    if (addresses.length) {
      patient.address = addresses;
      map(pid, 11, 'Patient.address (line, city, state, postalCode, country)');
    }
    const telecom: Record<string, unknown>[] = [];
    const phones = (n: number, use: string) => {
      for (let r = 0; r < reps(pid, n); r++) {
        const email = comp(pid, n, 4, r);
        const number = comp(pid, n, 1, r) || [comp(pid, n, 5, r), comp(pid, n, 6, r), comp(pid, n, 7, r)].filter(Boolean).join(' ');
        if (email) telecom.push({ system: 'email', value: email, use });
        else if (number) telecom.push({ system: 'phone', value: number, use });
      }
    };
    phones(13, 'home');
    if (raw(pid, 13)) map(pid, 13, 'Patient.telecom (use home)');
    phones(14, 'work');
    if (raw(pid, 14)) map(pid, 14, 'Patient.telecom (use work)');
    patient.telecom = telecom;
    if (raw(pid, 15)) {
      const { cc } = codeable(pid, 15);
      patient.communication = [{ language: cc }];
      map(pid, 15, 'Patient.communication[0].language');
    }
    if (raw(pid, 16)) {
      const code = comp(pid, 16, 1);
      patient.maritalStatus = MARITAL.has(code)
        ? { coding: [{ system: 'http://terminology.hl7.org/CodeSystem/v3-MaritalStatus', code }] }
        : codeable(pid, 16).cc;
      map(pid, 16, 'Patient.maritalStatus');
    }
    if (raw(pid, 29)) {
      const d = dateOf(raw(pid, 29), 'dateTime');
      if (d.value) {
        patient.deceasedDateTime = d.value;
        map(pid, 29, 'Patient.deceasedDateTime', undefined, d.note);
        if (raw(pid, 30)) map(pid, 30, 'Patient.deceasedDateTime', undefined, 'The date already says the patient died.');
      } else skip(pid, 29, d.note ?? '');
    } else if (raw(pid, 30)) {
      patient.deceasedBoolean = raw(pid, 30).toUpperCase() === 'Y';
      map(pid, 30, 'Patient.deceasedBoolean');
    }

    const request = isUpdate && patientSearch
      ? { method: 'PUT', url: `Patient?${patientSearch}` }
      : { method: 'POST', url: 'Patient', ifNoneExist: patientSearch || undefined };
    patientUrl = addEntry('Patient', patient, request);
  }

  // ── PV1 → Encounter ──────────────────────────────────────────────
  const pv1 = parsed.segments.find((s) => s.id === 'PV1');
  let encounterUrl = '';
  if (pv1 && pv1.fields.some((f) => f.index > 1 && f.raw.trim())) {
    const enc1: Record<string, unknown> = {};
    const discharged = Boolean(raw(pv1, 45));
    const admitted = typeKey === 'ADT^A01' || typeKey === 'ADT^A04';
    enc1.status = discharged ? 'finished' : admitted ? 'in-progress' : 'unknown';
    const cls = raw(pv1, 2).toUpperCase();
    const mapped = ENCOUNTER_CLASS[cls];
    enc1.class = mapped
      ? { system: 'http://terminology.hl7.org/CodeSystem/v3-ActCode', code: mapped[0], display: mapped[1] }
      : { system: 'http://terminology.hl7.org/CodeSystem/v2-0004', code: cls || 'U' };
    if (cls) map(pv1, 2, 'Encounter.class', undefined, mapped ? `${cls} → ${mapped[0]} (${mapped[1]})` : 'Kept as a v2 table 0004 code.');
    if (raw(pv1, 3)) {
      const display = [1, 2, 3, 4].map((c) => comp(pv1, 3, c)).filter(Boolean).join(' ');
      enc1.location = [{ location: { display } }];
      map(pv1, 3, 'Encounter.location[0].location.display', display);
    }
    const participants: Record<string, unknown>[] = [];
    const addParticipant = (n: number, code: string, label: string) => {
      for (let r = 0; r < reps(pv1, n); r++) {
        const ref = practitionerRef(pv1, n, r);
        if (!ref) continue;
        participants.push({
          type: [{ coding: [{ system: 'http://terminology.hl7.org/CodeSystem/v3-ParticipationType', code, display: label }] }],
          individual: ref,
        });
      }
      if (raw(pv1, n)) map(pv1, n, `Encounter.participant (${code})`, undefined, 'A logical reference by identifier: no Practitioner resource is created.');
    };
    addParticipant(7, 'ATND', 'attender');
    addParticipant(8, 'REF', 'referrer');
    addParticipant(9, 'CON', 'consultant');
    enc1.participant = participants;
    if (raw(pv1, 10)) {
      enc1.serviceType = { coding: [{ system: 'http://terminology.hl7.org/CodeSystem/v2-0069', code: comp(pv1, 10, 1) }] };
      map(pv1, 10, 'Encounter.serviceType');
    }
    if (raw(pv1, 19)) {
      enc1.identifier = [{ type: { coding: [{ system: V2_0203, code: 'VN', display: 'Visit number' }] }, value: comp(pv1, 19, 1) }];
      map(pv1, 19, 'Encounter.identifier (VN)', comp(pv1, 19, 1));
    }
    const hosp: Record<string, unknown> = {};
    if (raw(pv1, 14)) {
      hosp.admitSource = { coding: [{ system: 'http://terminology.hl7.org/CodeSystem/v2-0023', code: comp(pv1, 14, 1) }] };
      map(pv1, 14, 'Encounter.hospitalization.admitSource');
    }
    if (raw(pv1, 36)) {
      hosp.dischargeDisposition = { coding: [{ system: 'http://terminology.hl7.org/CodeSystem/v2-0112', code: comp(pv1, 36, 1) }] };
      map(pv1, 36, 'Encounter.hospitalization.dischargeDisposition');
    }
    enc1.hospitalization = hosp;
    const period: Record<string, string> = {};
    for (const [n, key] of [[44, 'start'], [45, 'end']] as const) {
      if (!raw(pv1, n)) continue;
      const d = dateOf(raw(pv1, n), 'dateTime');
      if (d.value) {
        period[key] = d.value;
        map(pv1, n, `Encounter.period.${key}`, undefined, d.note);
      } else skip(pv1, n, d.note ?? '');
    }
    enc1.period = period;
    if (patientUrl) enc1.subject = { reference: patientUrl };
    const visit = comp(pv1, 19, 1);
    const request = visit
      ? isUpdate
        ? { method: 'PUT', url: `Encounter?identifier=${encodeURIComponent(visit)}` }
        : { method: 'POST', url: 'Encounter', ifNoneExist: `identifier=${encodeURIComponent(visit)}` }
      : { method: 'POST', url: 'Encounter' };
    encounterUrl = addEntry('Encounter', enc1, request);
  }

  const subjectRefs = () => ({
    subject: patientUrl ? { reference: patientUrl } : undefined,
    encounter: encounterUrl ? { reference: encounterUrl } : undefined,
  });

  // ── Orders: ORC / TQ1 / OBR / IPC / NTE → ServiceRequest ─────────
  const isOrder = typeKey === 'ORM^O01' || typeKey === 'OMI^O23';
  const isResult = typeKey === 'ORU^R01';
  if (isOrder) {
    for (const group of orderGroups(parsed.segments)) {
      const { orc, obr, tq1, ipc, notes } = group;
      const sr: Record<string, unknown> = { intent: 'order' };
      const label = 'ServiceRequest';
      // status
      const orc5 = raw(orc, 5).toUpperCase();
      const orc1 = raw(orc, 1).toUpperCase();
      if (orc && orc5 && ORDER_STATUS[orc5]) {
        sr.status = ORDER_STATUS[orc5];
        map(orc, 5, `${label}.status`, undefined, `${orc5} → ${sr.status}`);
      } else if (orc && orc1 && ORDER_CONTROL_STATUS[orc1]) {
        sr.status = ORDER_CONTROL_STATUS[orc1];
        map(orc, 1, `${label}.status`, undefined, `${orc1} → ${sr.status} (ORC-5 is empty)`);
      } else {
        sr.status = 'unknown';
      }
      // identifiers
      const ids: Record<string, unknown>[] = [];
      const placer = orc && raw(orc, 2) ? [orc, 2] as const : obr && raw(obr, 2) ? [obr, 2] as const : null;
      const filler = orc && raw(orc, 3) ? [orc, 3] as const : obr && raw(obr, 3) ? [obr, 3] as const : null;
      if (placer) {
        ids.push(identifierFromEi(placer[0], placer[1], 'PLAC', 'Placer Identifier')!);
        map(placer[0], placer[1], `${label}.identifier (PLAC)`, comp(placer[0], placer[1], 1));
      }
      if (filler) {
        ids.push(identifierFromEi(filler[0], filler[1], 'FILL', 'Filler Identifier')!);
        map(filler[0], filler[1], `${label}.identifier (FILL)`, comp(filler[0], filler[1], 1),
          'Many RIS send the accession number here; if yours does, add a second identifier with type ACSN.');
      }
      if (obr && orc) {
        if (raw(obr, 2) && placer?.[0] === orc) map(obr, 2, `${label}.identifier (PLAC)`, comp(obr, 2, 1), 'Same as ORC-2.');
        if (raw(obr, 3) && filler?.[0] === orc) map(obr, 3, `${label}.identifier (FILL)`, comp(obr, 3, 1), 'Same as ORC-3.');
      }
      if (ipc && raw(ipc, 1)) {
        ids.push(identifierFromEi(ipc, 1, 'ACSN', 'Accession ID')!);
        map(ipc, 1, `${label}.identifier (ACSN)`, comp(ipc, 1, 1));
      } else if (obr && raw(obr, 18)) {
        ids.push({
          type: { coding: [{ system: V2_0203, code: 'ACSN', display: 'Accession ID' }] },
          value: raw(obr, 18),
        });
        map(obr, 18, `${label}.identifier (ACSN)`, raw(obr, 18), 'IHE places the accession number in OBR-18 (HL7 v2.3.1).');
      }
      if (ipc && raw(ipc, 2)) map(ipc, 2, `${label}.identifier`, comp(ipc, 2, 1), 'Requested Procedure ID, kept as a plain identifier.');
      if (ipc && raw(ipc, 2)) ids.push({ value: comp(ipc, 2, 1) });
      sr.identifier = ids;
      // what
      if (obr && raw(obr, 4)) {
        const { cc, note } = codeable(obr, 4);
        sr.code = cc;
        map(obr, 4, `${label}.code`, undefined, note);
      }
      if (obr && raw(obr, 24)) {
        sr.category = [{ coding: [{ system: 'http://terminology.hl7.org/CodeSystem/v2-0074', code: comp(obr, 24, 1) }] }];
        map(obr, 24, `${label}.category`, undefined, 'Coded in v2 table 0074 (diagnostic service section).');
      }
      // priority: TQ1-9, then ORC-7.6, then OBR-5
      const prio = tq1 && raw(tq1, 9) ? [tq1, 9, comp(tq1, 9, 1)] as const
        : orc && comp(orc, 7, 6) ? [orc, 7, comp(orc, 7, 6)] as const
          : obr && raw(obr, 5) ? [obr, 5, comp(obr, 5, 1)] as const : null;
      if (prio) {
        const p = PRIORITY[prio[2].toUpperCase()];
        if (p) {
          sr.priority = p;
          map(prio[0], prio[1], `${label}.priority`, prio[2], `${prio[2]} → ${p}`);
        } else skip(prio[0], prio[1], `Priority “${prio[2]}” has no FHIR request-priority code.`);
      }
      // when: the first scheduled time that is present
      const when = [
        tq1 && raw(tq1, 7) ? [tq1, 7, comp(tq1, 7, 1)] as const : null,
        obr && raw(obr, 36) ? [obr, 36, comp(obr, 36, 1)] as const : null,
        orc && comp(orc, 7, 4) ? [orc, 7, comp(orc, 7, 4)] as const : null,
        obr && raw(obr, 6) ? [obr, 6, comp(obr, 6, 1)] as const : null,
      ].filter(Boolean) as (readonly [Hl7Segment, number, string])[];
      when.forEach(([seg, n, v], i) => {
        if (i === 0) {
          const d = dateOf(v, 'dateTime');
          if (d.value) {
            sr.occurrenceDateTime = d.value;
            if (!(seg === prio?.[0] && n === prio?.[1])) map(seg, n, `${label}.occurrenceDateTime`, v, d.note);
          } else skip(seg, n, d.note ?? '');
        } else if (!(seg === prio?.[0] && n === prio?.[1])) {
          skip(seg, n, `Also a start time; ${tag(when[0][0], when[0][1])} already gave occurrenceDateTime.`);
        }
      });
      if (orc && raw(orc, 9)) {
        const d = dateOf(raw(orc, 9), 'dateTime');
        if (d.value) {
          sr.authoredOn = d.value;
          map(orc, 9, `${label}.authoredOn`, undefined, d.note);
        } else skip(orc, 9, d.note ?? '');
      }
      // who
      const req = orc && raw(orc, 12) ? [orc, 12] as const : obr && raw(obr, 16) ? [obr, 16] as const : null;
      if (req) {
        sr.requester = practitionerRef(req[0], req[1]);
        map(req[0], req[1], `${label}.requester`, undefined, 'A logical reference by identifier: no Practitioner resource is created.');
        if (req[0] === orc && obr && raw(obr, 16)) map(obr, 16, `${label}.requester`, undefined, 'Same as ORC-12.');
      }
      // why
      if (obr && raw(obr, 31)) {
        sr.reasonCode = Array.from({ length: reps(obr, 31) }, (_, r) => codeable(obr, 31, r).cc);
        map(obr, 31, `${label}.reasonCode`);
      }
      const notes1: Record<string, unknown>[] = [];
      if (obr && raw(obr, 13)) {
        notes1.push({ text: `Relevant clinical information: ${text(raw(obr, 13))}` });
        map(obr, 13, `${label}.note`, undefined, 'R4 supportingInfo must be a resource reference, so the text goes in a note.');
      }
      for (const nte of notes) {
        if (!raw(nte, 3)) continue;
        notes1.push({ text: noteText(nte) });
        map(nte, 3, `${label}.note`, noteText(nte));
      }
      sr.note = notes1;
      Object.assign(sr, subjectRefs());
      addEntry('ServiceRequest', sr, { method: 'POST', url: 'ServiceRequest' });
    }
  }

  // ── Results: OBR / OBX / NTE → DiagnosticReport + Observation ────
  if (isResult) {
    for (const group of resultGroups(parsed.segments)) {
      const { obr, obxs } = group;
      const dr: Record<string, unknown> = {};
      const label = 'DiagnosticReport';
      const st = raw(obr, 25).toUpperCase();
      dr.status = REPORT_STATUS[st] ?? 'unknown';
      if (st) map(obr, 25, `${label}.status`, undefined, REPORT_STATUS[st] ? `${st} → ${dr.status}` : `“${st}” has no FHIR status; set to unknown.`);
      const ids: Record<string, unknown>[] = [];
      if (raw(obr, 2)) {
        ids.push(identifierFromEi(obr, 2, 'PLAC', 'Placer Identifier')!);
        map(obr, 2, `${label}.basedOn (ServiceRequest by PLAC identifier)`, comp(obr, 2, 1));
        dr.basedOn = [{ type: 'ServiceRequest', identifier: identifierFromEi(obr, 2, 'PLAC', 'Placer Identifier') }];
      }
      if (raw(obr, 3)) {
        ids.push(identifierFromEi(obr, 3, 'FILL', 'Filler Identifier')!);
        map(obr, 3, `${label}.identifier (FILL)`, comp(obr, 3, 1));
      }
      dr.identifier = ids.filter((id) => (id.type as { coding: { code: string }[] }).coding[0].code === 'FILL');
      const orcs = parsed.segments.filter((s) => s.id === 'ORC');
      for (const orc of orcs) {
        if (raw(orc, 2)) skip(orc, 2, 'Same order as OBR-2; used there.');
        if (raw(orc, 3)) skip(orc, 3, 'Same order as OBR-3; used there.');
      }
      if (raw(obr, 24)) {
        dr.category = [{ coding: [{ system: 'http://terminology.hl7.org/CodeSystem/v2-0074', code: comp(obr, 24, 1) }] }];
        map(obr, 24, `${label}.category`, undefined, 'Coded in v2 table 0074 (diagnostic service section).');
      }
      if (raw(obr, 4)) {
        const { cc, note } = codeable(obr, 4);
        dr.code = cc;
        map(obr, 4, `${label}.code`, undefined, note);
      }
      if (raw(obr, 7)) {
        const d = dateOf(raw(obr, 7), 'dateTime');
        if (d.value) {
          dr.effectiveDateTime = d.value;
          map(obr, 7, `${label}.effectiveDateTime`, undefined, d.note);
        } else skip(obr, 7, d.note ?? '');
      }
      if (raw(obr, 22)) {
        const d = dateOf(raw(obr, 22), 'instant');
        if (d.value) {
          dr.issued = d.value;
          map(obr, 22, `${label}.issued`);
        } else skip(obr, 22, d.note ?? '');
      }
      if (raw(obr, 32)) {
        dr.resultsInterpreter = [ndlRef(obr, 32)];
        map(obr, 32, `${label}.resultsInterpreter`, undefined, 'A logical reference by identifier: no Practitioner resource is created.');
      }
      if (raw(obr, 16)) skip(obr, 16, 'The ordering provider belongs on the ServiceRequest, which this message only points to.');
      for (const nte of group.notes) {
        if (raw(nte, 3)) skip(nte, 3, 'DiagnosticReport has no note in R4 (R5 adds one).');
      }

      const results: Record<string, unknown>[] = [];
      const presented: Record<string, unknown>[] = [];
      for (const run of observationRuns(obxs, parsed)) {
        const first = run.obxs[0];
        const valueType = raw(first, 2).toUpperCase();
        if (valueType === 'ED') {
          const typeOfData = comp(first, 5, 2).toUpperCase();
          const subtype = comp(first, 5, 3).toUpperCase();
          const encoding = comp(first, 5, 4).toUpperCase();
          const data = fieldOf(first, 5)?.repeats[0]?.[4]?.raw ?? '';
          const contentType = subtype === 'PDF' ? 'application/pdf' : subtype === 'HTML' ? 'text/html' : subtype === 'RTF' ? 'application/rtf'
            : typeOfData === 'TEXT' ? 'text/plain' : `${typeOfData.toLowerCase() || 'application'}/${subtype.toLowerCase() || 'octet-stream'}`;
          if (encoding === 'BASE64' || encoding === 'B64') {
            presented.push({ contentType, data, title: comp(first, 3, 2) || undefined });
            map(first, 5, `${label}.presentedForm`, `${contentType}, ${data.length} base64 characters`, 'An embedded document becomes an attachment on the report, not an Observation.');
          } else {
            skip(first, 5, `Embedded data in “${encoding || 'no'}” encoding; FHIR attachments need base64.`);
          }
          for (const obx of run.obxs) {
            if (raw(obx, 3)) used.add(`${obx.index}:3`);
            used.add(`${obx.index}:2`);
            used.add(`${obx.index}:11`);
          }
          continue;
        }
        const obs: Record<string, unknown> = {};
        const olabel = 'Observation';
        const os = raw(first, 11).toUpperCase();
        obs.status = OBSERVATION_STATUS[os] ?? 'unknown';
        if (os) map(first, 11, `${olabel}.status`, undefined, OBSERVATION_STATUS[os] ? `${os} → ${obs.status}` : 'No FHIR status for this code; set to unknown.');
        if (raw(first, 3)) {
          const { cc, note } = codeable(first, 3);
          obs.code = cc;
          map(first, 3, `${olabel}.code`, undefined, note);
        }
        const value = observationValue(run.obxs, valueType);
        Object.assign(obs, value.value);
        if (run.obxs.length > 1) {
          map(first, 5, `${olabel}.${value.element}`, `${run.obxs.length} lines joined`,
            'Consecutive text OBX with the same OBX-3 are joined into one Observation (the IG makes one per OBX).');
          for (const obx of run.obxs.slice(1)) {
            for (const n of [1, 2, 3, 4, 5, 11]) used.add(`${obx.index}:${n}`);
          }
        } else if (raw(first, 5)) {
          map(first, 5, `${olabel}.${value.element}`, undefined, value.note);
        }
        if (raw(first, 6) && value.element === 'valueQuantity') map(first, 6, `${olabel}.valueQuantity.unit`);
        else if (raw(first, 6)) skip(first, 6, 'Units only apply to a numeric value.');
        if (raw(first, 7)) {
          obs.referenceRange = [{ text: text(raw(first, 7)) }];
          map(first, 7, `${olabel}.referenceRange.text`);
        }
        if (raw(first, 8)) {
          obs.interpretation = [{ coding: [{ system: 'http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation', code: comp(first, 8, 1) }] }];
          map(first, 8, `${olabel}.interpretation`, undefined, 'Table 0078 codes are the same in FHIR’s ObservationInterpretation.');
        }
        const eff = raw(first, 14) || raw(obr, 7);
        if (eff) {
          const d = dateOf(raw(first, 14) || raw(obr, 7), 'dateTime');
          if (d.value) {
            obs.effectiveDateTime = d.value;
            if (raw(first, 14)) map(first, 14, `${olabel}.effectiveDateTime`, undefined, d.note);
          } else if (raw(first, 14)) skip(first, 14, d.note ?? '');
        }
        if (raw(first, 16)) {
          obs.performer = [practitionerRef(first, 16)];
          map(first, 16, `${olabel}.performer`, undefined, 'A logical reference by identifier: no Practitioner resource is created.');
        }
        if (raw(first, 17)) {
          obs.method = codeable(first, 17).cc;
          map(first, 17, `${olabel}.method`);
        }
        if (raw(first, 19)) skip(first, 19, 'The analysis time has no Observation element in R4.');
        const notes2 = run.notes.filter((n) => raw(n, 3)).map((n) => ({ text: noteText(n) }));
        for (const n of run.notes) if (raw(n, 3)) map(n, 3, `${olabel}.note`, noteText(n));
        obs.note = notes2;
        Object.assign(obs, subjectRefs());
        const url = addEntry('Observation', obs, { method: 'POST', url: 'Observation' });
        results.push({ reference: url });
      }
      dr.result = results;
      dr.presentedForm = presented;
      Object.assign(dr, subjectRefs());
      // The report goes after its Observations so its result[] points backwards, like a server would expect.
      addEntry('DiagnosticReport', dr, { method: 'POST', url: 'DiagnosticReport' });
    }
  }

  // ── Everything with a value that nothing used ────────────────────
  const unmapped: MapRow[] = [...skipped];
  for (const seg of parsed.segments) {
    for (const f of seg.fields) {
      if (seg.id === 'MSH' && f.index <= 2) continue;
      if (!f.raw.trim() || used.has(`${seg.index}:${f.index}`)) continue;
      const key = `${seg.id}-${f.index}`;
      unmapped.push({
        v2: tag(seg, f.index),
        value: text(f.raw),
        fhir: '',
        note: NOT_MAPPED[key] ?? (seg.id.startsWith('Z') ? 'Z-segments are site-specific; there is no standard mapping.' : 'Not part of this mapping.'),
      });
    }
  }

  typeRow.note = `${typeKey} → ${[...new Set(resources)].join(', ') || 'no resources'}`;
  const bundle = prune({ resourceType: 'Bundle', ...bundleMeta, type: 'transaction', entry: entries });
  return { typeKey, supported: true, bundle, resources, rows, unmapped };

  // ── helpers that need the closure ────────────────────────────────
  function noteText(nte: Hl7Segment): string {
    const f = fieldOf(nte, 3);
    if (!f) return '';
    return f.repeats.map((rep) => text(rep.map((c) => c.raw).join(enc.component))).join('\n');
  }

  function observationValue(obxs: Hl7Segment[], valueType: string): { value: Record<string, unknown>; element: string; note?: string } {
    const first = obxs[0];
    const fullText = () =>
      obxs
        .map((obx) => (fieldOf(obx, 5)?.repeats ?? []).map((rep) => text(rep.map((c) => c.raw).join(enc.component))).join('\n'))
        .join('\n');
    switch (valueType) {
      case 'NM': {
        const n = Number(raw(first, 5));
        if (Number.isNaN(n)) return { value: { valueString: raw(first, 5) }, element: 'valueString', note: 'Not a number; kept as text.' };
        const unitCode = comp(first, 6, 1);
        const unitSystem = comp(first, 6, 3).toUpperCase();
        return {
          value: {
            valueQuantity: {
              value: n,
              unit: comp(first, 6, 2) || unitCode || undefined,
              system: unitSystem === 'UCUM' || unitSystem === 'ISO+' ? 'http://unitsofmeasure.org' : undefined,
              code: unitSystem === 'UCUM' ? unitCode : undefined,
            },
          },
          element: 'valueQuantity',
        };
      }
      case 'SN': {
        const cmp = comp(first, 5, 1);
        const n1 = Number(comp(first, 5, 2));
        if (['<', '<=', '>', '>='].includes(cmp) && !Number.isNaN(n1) && !comp(first, 5, 3)) {
          return { value: { valueQuantity: { value: n1, comparator: cmp, unit: comp(first, 6, 2) || comp(first, 6, 1) || undefined } }, element: 'valueQuantity' };
        }
        return { value: { valueString: fullText() }, element: 'valueString', note: 'A range or ratio; kept as text.' };
      }
      case 'CE':
      case 'CWE':
      case 'CNE': {
        const { cc, note } = codeable(first, 5);
        return { value: { valueCodeableConcept: cc }, element: 'valueCodeableConcept', note };
      }
      case 'DT':
      case 'TS':
      case 'DTM': {
        const d = dateOf(raw(first, 5), 'dateTime');
        return d.value
          ? { value: { valueDateTime: d.value }, element: 'valueDateTime', note: d.note }
          : { value: { valueString: raw(first, 5) }, element: 'valueString', note: d.note };
      }
      case 'ST':
      case 'TX':
      case 'FT':
        return { value: { valueString: fullText() }, element: 'valueString', note: 'Escape sequences decoded; \\.br\\ and repetitions become line breaks.' };
      default:
        return { value: { valueString: fullText() }, element: 'valueString', note: `Value type “${valueType || 'none'}” has no specific mapping; kept as text.` };
    }
  }
}

function normalizeOffset(v: string): string {
  const m = /^\s*([+-])(\d{1,2}):?(\d{2})?\s*$/.exec(v);
  if (!m) return v.trim().toUpperCase() === 'Z' ? 'Z' : '';
  const hh = Number(m[2]);
  if (hh > 14) return '';
  return `${m[1]}${String(hh).padStart(2, '0')}:${m[3] ?? '00'}`;
}

function systemFor(name: string): string | undefined {
  const key = name.trim().toUpperCase();
  if (!key) return undefined;
  if (CODE_SYSTEMS[key]) return CODE_SYSTEMS[key];
  const table = /^HL7(\d{4})$/.exec(key);
  if (table) return `http://terminology.hl7.org/CodeSystem/v2-${table[1]}`;
  return undefined;
}

interface OrderGroup {
  orc?: Hl7Segment;
  obr?: Hl7Segment;
  tq1?: Hl7Segment;
  ipc?: Hl7Segment;
  notes: Hl7Segment[];
}

/** One group per ORC (with its TQ1, OBR, IPC and NTE). An OBR without a new ORC shares the last one. */
function orderGroups(segments: Hl7Segment[]): OrderGroup[] {
  const groups: OrderGroup[] = [];
  let current: OrderGroup | null = null;
  for (const seg of segments) {
    if (seg.id === 'ORC') {
      current = { orc: seg, notes: [] };
      groups.push(current);
    } else if (seg.id === 'OBR') {
      if (!current || current.obr) {
        current = { orc: current?.orc, obr: seg, notes: [] };
        groups.push(current);
      } else current.obr = seg;
    } else if (current && seg.id === 'TQ1' && !current.tq1) current.tq1 = seg;
    else if (current && seg.id === 'IPC' && !current.ipc) current.ipc = seg;
    else if (current && seg.id === 'NTE') current.notes.push(seg);
  }
  return groups;
}

interface ResultGroup {
  obr: Hl7Segment;
  notes: Hl7Segment[];
  obxs: { obx: Hl7Segment; notes: Hl7Segment[] }[];
}

/** One group per OBR, with its own NTEs and its OBX segments (each with the NTEs that follow it). */
function resultGroups(segments: Hl7Segment[]): ResultGroup[] {
  const groups: ResultGroup[] = [];
  let current: ResultGroup | null = null;
  for (const seg of segments) {
    if (seg.id === 'OBR') {
      current = { obr: seg, notes: [], obxs: [] };
      groups.push(current);
    } else if (current && seg.id === 'OBX') {
      current.obxs.push({ obx: seg, notes: [] });
    } else if (current && seg.id === 'NTE') {
      const last = current.obxs[current.obxs.length - 1];
      if (last) last.notes.push(seg);
      else current.notes.push(seg);
    }
  }
  return groups;
}

/** Consecutive text OBX with the same OBX-3 (a report split over lines) become one run. */
function observationRuns(
  obxs: { obx: Hl7Segment; notes: Hl7Segment[] }[],
  parsed: Hl7ParsedMessage,
): { obxs: Hl7Segment[]; notes: Hl7Segment[] }[] {
  const runs: { obxs: Hl7Segment[]; notes: Hl7Segment[]; key: string }[] = [];
  const value = (seg: Hl7Segment, n: number) => seg.fields.find((f) => f.index === n)?.raw ?? '';
  for (const { obx, notes } of obxs) {
    const type = value(obx, 2).toUpperCase();
    const key = ['TX', 'FT', 'ST'].includes(type) ? `${type}|${value(obx, 3).split(parsed.encoding.component)[0]}` : '';
    const last = runs[runs.length - 1];
    if (key && last && last.key === key && !last.notes.length) {
      last.obxs.push(obx);
      last.notes.push(...notes);
    } else {
      runs.push({ obxs: [obx], notes: [...notes], key });
    }
  }
  return runs;
}
