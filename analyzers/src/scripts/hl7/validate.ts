import { findAccession } from './parser';
import type { Hl7ParseIssue, Hl7ParsedMessage, Hl7Segment } from './parser';

function fieldValue(segment: Hl7Segment | undefined, index: number): string {
  const raw = segment?.fields.find((f) => f.index === index)?.raw?.trim() ?? '';
  // A field that holds only delimiters ("^^", "~") is present but empty.
  return /^[\^~&\s]*$/.test(raw) ? '' : raw;
}

// HL7-defined tables (a value outside these is an error). Table 0001 (sex) is
// user-defined, so sites may extend it: an unknown value there is only a warning.
const TABLE_0001_SEX = ['A', 'F', 'M', 'N', 'O', 'U'];
const TABLE_0004_PATIENT_CLASS = ['B', 'C', 'E', 'I', 'N', 'O', 'P', 'R', 'U'];
const TABLE_0119_ORDER_CONTROL = [
  'AF', 'CA', 'CH', 'CN', 'CR', 'DC', 'DE', 'DF', 'DR', 'FU', 'HD', 'HR', 'LI', 'MC', 'NA', 'NW', 'OC', 'OD',
  'OE', 'OF', 'OH', 'OK', 'OP', 'OR', 'PA', 'PR', 'PY', 'RE', 'RF', 'RL', 'RO', 'RP', 'RQ', 'RR', 'RU', 'SC',
  'SN', 'SR', 'SS', 'UA', 'UC', 'UD', 'UF', 'UH', 'UM', 'UN', 'UR', 'UX', 'XO', 'XR', 'XX',
];

/**
 * Check an HL7 TS/DTM value (YYYY[MM[DD[HH[MM[SS[.S]]]]]][+/-ZZZZ]) and that its date part
 * names a real calendar day. Returns a reason, or '' when the value is fine.
 */
function timestampProblem(value: string, component: string): string {
  const v = value.split(component)[0] ?? '';
  const m = /^(\d{4})(\d{2})?(\d{2})?(\d{2})?(\d{2})?(\d{2}(?:\.\d{1,4})?)?([+-]\d{4})?$/.exec(v);
  if (!m) return 'is not in HL7 date/time format (YYYYMMDD[HHMM[SS]])';
  const [, y, mo, d, h, mi, s] = m;
  if (mo && (+mo < 1 || +mo > 12)) return 'has a month outside 01–12';
  if (d) {
    const date = new Date(Date.UTC(+y!, +mo! - 1, +d));
    if (date.getUTCMonth() !== +mo! - 1 || date.getUTCDate() !== +d) return 'is not a real calendar date';
  }
  if (h && +h > 23) return 'has an hour outside 00–23';
  if (mi && +mi > 59) return 'has minutes outside 00–59';
  if (s && Number.parseFloat(s) >= 60) return 'has seconds outside 00–59';
  return '';
}

function typeKey(parsed: Hl7ParsedMessage): string {
  return [parsed.meta.messageType, parsed.meta.triggerEvent].filter(Boolean).join('^');
}

/**
 * Soft validation / educational hints — not a full conformance profile.
 */
export function validateHl7(parsed: Hl7ParsedMessage): Hl7ParseIssue[] {
  const issues: Hl7ParseIssue[] = [...parsed.issues];
  const key = typeKey(parsed);
  const pid = parsed.segments.find((s) => s.id === 'PID');
  const orc = parsed.segments.find((s) => s.id === 'ORC');
  const obr = parsed.segments.find((s) => s.id === 'OBR');
  const msa = parsed.segments.find((s) => s.id === 'MSA');
  const mrg = parsed.segments.find((s) => s.id === 'MRG');
  const ids = parsed.segments.map((s) => s.id);

  // Without an MSH segment every MSH-based check below would fire too; the parser's
  // single "must start with MSH" error already says what's wrong.
  if (!ids.includes('MSH')) return issues;

  if (!parsed.meta.controlId) {
    issues.push({
      severity: 'error',
      message: 'MSH-10 Message Control ID is empty — receivers cannot ACK this message correctly.',
    });
  }

  if (!parsed.meta.messageType) {
    issues.push({
      severity: 'error',
      message: 'MSH-9 Message Type is missing or unreadable.',
    });
  }

  const checkTimestamp = (label: string, value: string) => {
    if (!value) return;
    const problem = timestampProblem(value, parsed.encoding.component);
    if (problem) issues.push({ severity: 'error', message: `${label} “${value}” ${problem}.` });
  };
  checkTimestamp('MSH-7 Date/Time of Message', parsed.meta.timestamp);
  checkTimestamp('PID-7 Date of Birth', fieldValue(pid, 7));
  checkTimestamp('ORC-9 Date/Time of Transaction', fieldValue(orc, 9));
  checkTimestamp('OBR-7 Observation Date/Time', fieldValue(obr, 7));

  const sex = fieldValue(pid, 8);
  if (sex && !TABLE_0001_SEX.includes(sex)) {
    issues.push({
      severity: 'warning',
      message: `PID-8 Administrative Sex “${sex}” is not in HL7 table 0001 (${TABLE_0001_SEX.join(', ')}). Sites can extend this table; check the receiver accepts it.`,
    });
  }
  const pv1 = parsed.segments.find((s) => s.id === 'PV1');
  const patientClass = fieldValue(pv1, 2);
  if (patientClass && !TABLE_0004_PATIENT_CLASS.includes(patientClass)) {
    issues.push({
      severity: 'error',
      message: `PV1-2 Patient Class “${patientClass}” is not in HL7 table 0004 (${TABLE_0004_PATIENT_CLASS.join(', ')}).`,
    });
  }
  const control = fieldValue(orc, 1);
  if (control && !TABLE_0119_ORDER_CONTROL.includes(control)) {
    issues.push({
      severity: 'error',
      message: `ORC-1 Order Control “${control}” is not in HL7 table 0119 (for example NW new, CA cancel, XO change, SC status).`,
    });
  }

  if (!parsed.meta.version) {
    issues.push({
      severity: 'warning',
      message: 'MSH-12 Version ID is empty — many engines expect 2.3 / 2.4 / 2.5 / 2.5.1.',
    });
  }

  if (!parsed.meta.sendingApp) {
    issues.push({
      severity: 'info',
      message: 'MSH-3 Sending Application is empty — useful for routing and troubleshooting.',
    });
  }

  // Segment order smell: MSH should be first
  if (ids[0] && ids[0] !== 'MSH') {
    issues.push({
      severity: 'error',
      message: `First segment is ${ids[0]}, expected MSH.`,
    });
  }

  // ACK checks
  if (parsed.meta.messageType === 'ACK' || key.startsWith('ACK')) {
    const ackCode = fieldValue(msa, 1);
    const echoed = fieldValue(msa, 2);
    if (!msa) {
      issues.push({ severity: 'error', message: 'ACK message has no MSA segment.' });
    } else {
      if (!ackCode) {
        issues.push({ severity: 'error', message: 'MSA-1 Acknowledgment Code is empty (expected AA, AE, or AR).' });
      } else if (!['AA', 'AE', 'AR', 'CA', 'CE', 'CR'].includes(ackCode)) {
        issues.push({
          severity: 'warning',
          message: `MSA-1 value “${ackCode}” is uncommon — typical application codes are AA, AE, AR.`,
        });
      }
      if (!echoed) {
        issues.push({
          severity: 'error',
          message: 'MSA-2 is empty — it must echo the inbound message’s MSH-10 control ID.',
        });
      } else {
        issues.push({
          severity: 'info',
          message: `MSA-2 echoes “${echoed}”. Confirm this matches the original message’s MSH-10.`,
        });
      }
      if ((ackCode === 'AE' || ackCode === 'AR') && !parsed.segments.some((s) => s.id === 'ERR') && !fieldValue(msa, 3)) {
        issues.push({
          severity: 'warning',
          message: 'Error ACK without MSA-3 text or ERR segment — receivers get little diagnostic detail.',
        });
      }
    }
  }

  // Patient identity
  if (['ORM', 'ORU', 'ADT', 'SIU', 'DFT'].includes(parsed.meta.messageType)) {
    if (!pid) {
      issues.push({ severity: 'warning', message: `${key || 'Message'} has no PID segment — patient identity may be missing.` });
    } else if (!fieldValue(pid, 3)) {
      issues.push({ severity: 'warning', message: 'PID-3 Patient Identifier List is empty — MRN/MPI matching will fail.' });
    }
  }

  // Orders / results
  if (key.startsWith('ORM') || key.startsWith('ORU')) {
    const filler = fieldValue(obr, 3) || fieldValue(orc, 3);
    const accession = findAccession(parsed.segments, parsed.encoding.component);
    const service = fieldValue(obr, 4);
    const orderControl = fieldValue(orc, 1);
    if (!obr) {
      issues.push({ severity: 'warning', message: `${key} without OBR — procedure / accession context is incomplete.` });
    }
    if (!filler) {
      issues.push({
        severity: 'warning',
        message: 'No filler order number in OBR-3 or ORC-3 — imaging systems key on it to match orders. (Under IHE the accession number is in OBR-18, or IPC-1 in the v2.5.1 option.)',
      });
    }
    if (accession && !accession.ihe) {
      issues.push({
        severity: 'info',
        message: `No accession number in IPC-1 or OBR-18; ${accession.source} (${accession.value}) is used as the accession instead. IHE places it in OBR-18 (or IPC-1), so check which field your PACS reads.`,
      });
    }
    if (obr && !service) {
      issues.push({ severity: 'error', message: 'OBR-4 Universal Service Identifier is required but empty — procedure code/description missing.' });
    }
    if (key.startsWith('ORM') && orc && !orderControl) {
      issues.push({ severity: 'warning', message: 'ORC-1 Order Control is empty — expected NW, XO, CA, etc.' });
    }
    if (orderControl === 'CA') {
      issues.push({ severity: 'info', message: 'ORC-1 = CA (cancel) — downstream MWL / order systems should remove or flag the order.' });
    }
  }

  if (key.startsWith('ORU')) {
    const obx = parsed.segments.filter((s) => s.id === 'OBX');
    if (!obx.length) {
      issues.push({ severity: 'warning', message: 'ORU without OBX — no observation/result payload present.' });
    }
    const resultStatus = fieldValue(obr, 25);
    if (resultStatus) {
      issues.push({ severity: 'info', message: `OBR-25 Result Status = ${resultStatus} (F=final, P=preliminary, C=corrected, X=cancelled).` });
    }
  }

  // Merge
  if (key === 'ADT^A40' || key === 'ADT^A18') {
    if (!mrg || !fieldValue(mrg, 1)) {
      issues.push({ severity: 'error', message: 'Merge event missing MRG-1 prior patient identifier (victim MRN).' });
    } else {
      issues.push({
        severity: 'info',
        message: `Merge: survivor PID-3 · victim MRG-1 = ${fieldValue(mrg, 1).split(parsed.encoding.component)[0] || fieldValue(mrg, 1)}.`,
      });
    }
  }

  // Duplicate control-looking tip
  if (parsed.meta.controlId && parsed.meta.controlId.length < 3) {
    issues.push({
      severity: 'info',
      message: 'MSH-10 is very short — prefer unique control IDs to avoid ACK mismatches in busy interfaces.',
    });
  }

  // IHE Radiology–flavored educational hints (not full profile conformance)
  pushIheRadHints(parsed, issues, key, pid, orc, obr);

  // Say what a clean result means, so an AA here isn't mistaken for a validation result.
  if (!issues.some((i) => i.severity === 'error' || i.severity === 'warning')) {
    issues.unshift({
      severity: 'info',
      message:
        'No errors or warnings in the checks this analyzer runs (structure, required MSH/PID/ORC/OBR fields, dates, HL7 tables 0001/0004/0119). This is not full conformance validation.',
    });
  }

  // De-dupe by message text
  const seen = new Set<string>();
  return issues.filter((i) => {
    const k = `${i.severity}:${i.message}`;
    if (seen.has(k)) return false;
    seen.add(k);
    return true;
  });
}

function pushIheRadHints(
  parsed: Hl7ParsedMessage,
  issues: Hl7ParseIssue[],
  key: string,
  pid: Hl7Segment | undefined,
  orc: Hl7Segment | undefined,
  obr: Hl7Segment | undefined,
): void {
  if (!(key.startsWith('ORM') || key.startsWith('ORU') || key.startsWith('ORR'))) return;

  const placer = fieldValue(orc, 2) || fieldValue(obr, 2);
  const filler = fieldValue(orc, 3) || fieldValue(obr, 3);
  const service = fieldValue(obr, 4);
  const obrPlacer = fieldValue(obr, 2);
  const obrFiller = fieldValue(obr, 3);
  const orcPlacer = fieldValue(orc, 2);
  const orcFiller = fieldValue(orc, 3);

  if (key.startsWith('ORM') || key.startsWith('ORU')) {
    issues.push({
      severity: 'info',
      message:
        'IHE RAD hint: Imaging orders/results typically key on the filler order number in ORC-3 / OBR-3 for MWL and report matching; the accession number itself is in OBR-18 (or IPC-1 in the v2.5.1 option).',
    });
  }

  if (placer && filler && placer === filler) {
    issues.push({
      severity: 'info',
      message:
        'IHE RAD hint: Placer and filler order numbers are identical — common when one number is used for the whole order, but confirm both sides agree.',
    });
  }

  if (orc && obr) {
    if (orcPlacer && obrPlacer && orcPlacer !== obrPlacer) {
      issues.push({
        severity: 'warning',
        message: `IHE RAD hint: ORC-2 placer (${orcPlacer}) ≠ OBR-2 (${obrPlacer}) — order identity may not reconcile.`,
      });
    }
    if (orcFiller && obrFiller && orcFiller !== obrFiller) {
      issues.push({
        severity: 'warning',
        message: `IHE RAD hint: ORC-3 filler order number (${orcFiller}) ≠ OBR-3 (${obrFiller}) — MWL / report linkage risk.`,
      });
    }
  }

  if (service) {
    const hasCode = service.split(parsed.encoding.component)[0]?.trim();
    const hasText = service.split(parsed.encoding.component)[1]?.trim();
    if (hasCode && !hasText) {
      issues.push({
        severity: 'info',
        message:
          'IHE RAD hint: OBR-4 has a code but no text component — procedure dictionaries often need both for display and matching.',
      });
    }
  }

  if (pid && fieldValue(pid, 3)) {
    const idType = fieldValue(pid, 3).split(parsed.encoding.component)[4]?.trim();
    if (!idType) {
      issues.push({
        severity: 'info',
        message:
          'IHE RAD hint: PID-3 identifier type (component 5, e.g. MR) is empty — assigning authority / ID type helps patient matching.',
      });
    }
  }

  if (key.startsWith('ORU')) {
    const resultStatus = fieldValue(obr, 25);
    if (!resultStatus) {
      issues.push({
        severity: 'warning',
        message:
          'IHE RAD hint: OBR-25 Result Status empty on ORU — SWF/report consumers often expect F / P / C / X.',
      });
    }
    const obxStatuses = parsed.segments
      .filter((s) => s.id === 'OBX')
      .map((s) => fieldValue(s, 11))
      .filter(Boolean);
    if (resultStatus && obxStatuses.length && obxStatuses.some((s) => s !== resultStatus)) {
      issues.push({
        severity: 'info',
        message:
          'IHE RAD hint: OBX-11 observation status differs from OBR-25 — confirm whether partial results are intentional.',
      });
    }
  }

  if (
    key.startsWith('ORM') &&
    fieldValue(orc, 1) === 'NW' &&
    !fieldValue(obr, 6) &&
    !fieldValue(obr, 7) &&
    !fieldValue(obr, 27)
  ) {
    issues.push({
      severity: 'info',
      message:
        'IHE RAD hint: New order without timing in OBR-6 / OBR-7 / OBR-27 — scheduling / MWL may need a requested or observation date-time.',
    });
  }
}
