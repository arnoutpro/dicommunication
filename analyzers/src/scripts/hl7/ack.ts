import { escapeHl7Text, type Hl7ParsedMessage } from './parser';

export type AckCode = 'AA' | 'AE' | 'AR';

/** HL7 table 0357 codes this builder can put in ERR. */
export const ACK_ERROR_CODES = {
  '100': 'Segment sequence error',
  '101': 'Required field missing',
  '102': 'Data type error',
  '103': 'Table value not found',
  '207': 'Application internal error',
} as const;

export type AckErrorCode = keyof typeof ACK_ERROR_CODES;

/** Best 0357 code for one of the analyzer's own validation messages. */
export function ackErrorCodeFor(message: string): AckErrorCode {
  if (/must start with an MSH|First segment is|has no MSA segment/i.test(message)) return '100';
  if (/is empty|missing|required/i.test(message)) return '101';
  if (/not a valid|uncommon/i.test(message)) return '103';
  return '207';
}

export interface AckOptions {
  code: AckCode;
  errorText?: string;
  /** Table 0357 code for ERR; defaults to 207 (application internal error). */
  errorCode?: AckErrorCode;
  sendingApp?: string;
  sendingFacility?: string;
}

function hl7Timestamp(d = new Date()): string {
  const p = (n: number, w = 2) => String(n).padStart(w, '0');
  return (
    `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}` +
    `${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`
  );
}

/** True when an HL7 version string like "2.5.1" is at least major.minor. */
function versionAtLeast(version: string, major: number, minor: number): boolean {
  const [ma = 0, mi = 0] = version.split('.').map((n) => Number.parseInt(n, 10) || 0);
  return ma > major || (ma === major && mi >= minor);
}

function controlId(): string {
  return `ACK${Date.now().toString().slice(-8)}`;
}

/**
 * Build an ACK that swaps sending/receiving apps and echoes MSH-10 into MSA-2.
 */
export function buildAck(parsed: Hl7ParsedMessage, options: AckOptions): string {
  const fs = parsed.fieldSeparator || '|';
  const enc = `${parsed.encoding.component}${parsed.encoding.repeat}${parsed.encoding.escape}${parsed.encoding.subcomponent}`;
  const trigger = parsed.meta.triggerEvent || parsed.meta.messageType || '';
  const ackType = trigger ? `ACK^${trigger}^ACK` : 'ACK';

  const sendingApp = options.sendingApp || parsed.meta.receivingApp || 'HL7MessageAnalyzer';
  const sendingFacility = options.sendingFacility || parsed.meta.receivingFacility || 'LOCAL';
  const receivingApp = parsed.meta.sendingApp || 'SENDER';
  const receivingFacility = parsed.meta.sendingFacility || '';
  const version = parsed.meta.version || '2.5';
  const echoedId = parsed.meta.controlId || '';
  const errorText = options.errorText ? escapeHl7Text(options.errorText, parsed.encoding, fs) : '';

  const lines = [
    [
      'MSH',
      enc,
      sendingApp,
      sendingFacility,
      receivingApp,
      receivingFacility,
      hl7Timestamp(),
      '',
      ackType,
      controlId(),
      // Echo MSH-11 so a test (T) feed never receives a production (P) ACK.
      parsed.meta.processingId || 'P',
      version,
    ].join(fs),
    ['MSA', options.code, echoedId, errorText].join(fs),
  ];

  if ((options.code === 'AE' || options.code === 'AR') && errorText) {
    const code = options.errorCode ?? '207';
    const label = ACK_ERROR_CODES[code];
    if (versionAtLeast(version, 2, 5)) {
      // v2.5+: ERR-3 HL7 error code (CWE), ERR-4 severity, ERR-8 user message.
      const cwe = [code, label, 'HL70357'].join(parsed.encoding.component);
      lines.push(['ERR', '', '', cwe, 'E', '', '', '', errorText].join(fs));
    } else {
      // v2.3 / v2.4: ERR-1 error code and location (ELD); the code is its 4th component.
      const ce = [code, label, 'HL70357'].join(parsed.encoding.subcomponent);
      lines.push(['ERR', ['', '', '', ce].join(parsed.encoding.component)].join(fs));
    }
  }

  return lines.join('\r');
}
