import type { Hl7ParsedMessage } from './parser';

function field(parsed: Hl7ParsedMessage, segId: string, index: number): string {
  return parsed.segments.find((s) => s.id === segId)?.fields.find((f) => f.index === index)?.raw?.trim() ?? '';
}

/** True when a field holds only delimiters (e.g. "^^"): present but empty. */
export function isEmptyValue(value: string, parsed: Hl7ParsedMessage): boolean {
  const { component, repeat, subcomponent } = parsed.encoding;
  return value.split('').every((ch) => ch === component || ch === repeat || ch === subcomponent || ch === ' ');
}

export interface StubFields {
  /** PID-3 exactly as sent (with assigning authority), or '' when absent. */
  pid3: string;
  /** PID-5 exactly as sent, or ''. */
  pid5: string;
  placer: string;
  filler: string;
  /** OBR-4 exactly as sent, or ''. */
  service: string;
  /** Plain names of the values the original lacks; stubs leave them blank. */
  missing: string[];
}

/**
 * Patient and order fields a reply or next-message stub copies from the original.
 * Nothing is invented: a value the original lacks stays blank and is listed in `missing`.
 */
export function stubFields(parsed: Hl7ParsedMessage): StubFields {
  const val = (seg: string, i: number) => {
    const raw = field(parsed, seg, i);
    return isEmptyValue(raw, parsed) ? '' : raw;
  };
  const pid3 = val('PID', 3);
  const pid5 = val('PID', 5);
  const placer = val('ORC', 2) || val('OBR', 2);
  const filler = val('ORC', 3) || val('OBR', 3);
  const service = val('OBR', 4);
  const missing: string[] = [];
  if (!pid3) missing.push('patient ID (PID-3)');
  if (!pid5) missing.push('patient name (PID-5)');
  if (!placer) missing.push('placer order number');
  if (!filler) missing.push('filler order / accession');
  if (!service) missing.push('service (OBR-4)');
  return { pid3, pid5, placer, filler, service, missing };
}

/**
 * MSH for a message sent back to the original sender: applications swapped, and
 * MSH-11 (P/T/D) and the version copied, so a test feed never gets a production reply.
 */
export function replyMsh(parsed: Hl7ParsedMessage, type: string, controlId: string, timestamp: string): string {
  const fs = parsed.fieldSeparator || '|';
  const enc = `${parsed.encoding.component}${parsed.encoding.repeat}${parsed.encoding.escape}${parsed.encoding.subcomponent}`;
  return [
    'MSH',
    enc,
    parsed.meta.receivingApp,
    parsed.meta.receivingFacility,
    parsed.meta.sendingApp,
    parsed.meta.sendingFacility,
    timestamp,
    '',
    type,
    controlId,
    parsed.meta.processingId || 'P',
    parsed.meta.version || '2.5',
  ].join(fs);
}
