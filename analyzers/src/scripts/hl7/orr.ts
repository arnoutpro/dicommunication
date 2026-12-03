import type { Hl7ParsedMessage } from './parser';
import { escapeHl7Text } from './parser';
import { replyMsh, stubFields } from './stub-fields';

export type OrrDisposition = 'accept' | 'reject';

export interface OrrOptions {
  disposition: OrrDisposition;
  note?: string;
}

function hl7Timestamp(d = new Date()): string {
  const p = (n: number) => String(n).padStart(2, '0');
  return (
    `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}` +
    `${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`
  );
}

function msgId(prefix: string): string {
  return `${prefix}${Date.now().toString().slice(-8)}`;
}


/**
 * Build an ORR^O02 order-response stub from an ORM (structure + IDs only).
 * Accept → MSA AA + ORC OK; Reject → MSA AR + ORC UA (unable to accept order).
 */
export function buildOrr(parsed: Hl7ParsedMessage, options: OrrOptions): string {
  const fs = parsed.fieldSeparator || '|';
  const { pid3, pid5, placer, filler, service } = stubFields(parsed);
  const controlId = parsed.meta.controlId;
  const now = hl7Timestamp();
  const accept = options.disposition === 'accept';
  const msaCode = accept ? 'AA' : 'AR';
  const orcControl = accept ? 'OK' : 'UA';
  const note =
    options.note?.trim() ||
    (accept ? 'Order accepted (stub)' : 'Order rejected (stub)');

  // Values the order lacks stay blank rather than being invented.
  const lines = [
    replyMsh(parsed, 'ORR^O02^ORR_O02', msgId('ORR'), now),
    ['MSA', msaCode, controlId, escapeHl7Text(note, parsed.encoding, fs)].join(fs),
    ['PID', '1', '', pid3, '', pid5].join(fs),
    ['ORC', orcControl, placer, filler, '', '', '', '', '', now].join(fs),
    ['OBR', '1', placer, filler, service].join(fs),
    ['NTE', '1', 'I', 'ORR stub — structure only; edit before production use'].join(fs),
  ];

  return lines.join('\r');
}
