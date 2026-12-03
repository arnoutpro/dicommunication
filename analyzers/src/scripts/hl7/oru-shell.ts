import type { Hl7ParsedMessage } from './parser';
import { replyMsh, stubFields } from './stub-fields';

export type OruResultStatus = 'F' | 'P' | 'C';

export interface OruShellOptions {
  resultStatus?: OruResultStatus;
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
 * Build an ORU^R01 result shell with a placeholder OBX only — never invent clinical text.
 */
export function buildOruShell(parsed: Hl7ParsedMessage, options: OruShellOptions = {}): string {
  const fs = parsed.fieldSeparator || '|';
  const { pid3, pid5, placer, filler, service } = stubFields(parsed);
  const status = options.resultStatus || 'F';
  const now = hl7Timestamp();

  // The result goes back to whoever sent the order; values the order lacks stay blank.
  const lines = [
    replyMsh(parsed, 'ORU^R01^ORU_R01', msgId('ORU'), now),
    ['PID', '1', '', pid3, '', pid5].join(fs),
    ['ORC', 'RE', placer, filler].join(fs),
    ['OBR', '1', placer, filler, service, '', '', now, '', '', '', '', '', '', '', '', '', '', '', '', '', '', '', '', '', status].join(fs),
    ['OBX', '1', 'TX', 'IMP', '1', '[[edit report text]]', '', '', '', '', '', status].join(fs),
    ['NTE', '1', 'I', 'ORU shell — placeholder OBX only; do not invent clinical content'].join(fs),
  ];

  return lines.join('\r');
}
