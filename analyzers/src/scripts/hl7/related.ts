import { ackErrorCodeFor, buildAck } from './ack';
import { buildOrr } from './orr';
import { buildOruShell } from './oru-shell';
import type { Hl7ParseIssue, Hl7ParsedMessage } from './parser';
import { replyMsh, stubFields } from './stub-fields';

export interface RelatedTemplate {
  id: string;
  title: string;
  role: 'before' | 'this' | 'next' | 'reply';
  description: string;
  message: string;
}

export interface RelatedOptions {
  /** Validation errors of the message; replies turn into rejects when there are any. */
  errors?: Hl7ParseIssue[];
}

function ts(): string {
  const d = new Date();
  const p = (n: number) => String(n).padStart(2, '0');
  return `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`;
}

function msgId(prefix: string): string {
  return `${prefix}${Date.now().toString().slice(-6)}`;
}

/** MSH for a message in the same direction as the original (same sender and receiver). */
function forwardMsh(parsed: Hl7ParsedMessage, type: string, controlId: string, timestamp: string): string {
  const fs = parsed.fieldSeparator || '|';
  const enc = `${parsed.encoding.component}${parsed.encoding.repeat}${parsed.encoding.escape}${parsed.encoding.subcomponent}`;
  const m = parsed.meta;
  return ['MSH', enc, m.sendingApp, m.sendingFacility, m.receivingApp, m.receivingFacility, timestamp, '', type, controlId, m.processingId || 'P', m.version || '2.5'].join(fs);
}

/**
 * Related conversation templates for the inspected message. Every reply comes from the
 * same guarded builders as the ACK / ORR / ORU tools: no reply without an MSH-10 to echo,
 * a reject instead of an accept when the message has errors, MSH-11 and version copied,
 * and patient/order values copied from the original rather than invented.
 */
export function buildRelatedTemplates(parsed: Hl7ParsedMessage, options: RelatedOptions = {}): RelatedTemplate[] {
  const errors = options.errors ?? [];
  const typeKey = [parsed.meta.messageType, parsed.meta.triggerEvent].filter(Boolean).join('^');
  const fs = parsed.fieldSeparator || '|';
  const canReply = parsed.segments.some((s) => s.id === 'MSH') && Boolean(parsed.meta.controlId);
  const { pid3, pid5, placer, filler, service, missing } = stubFields(parsed);
  const missingNote = missing.length ? ` Left blank (not in the original): ${missing.join(', ')}.` : '';
  const now = ts();

  const templates: RelatedTemplate[] = [
    {
      id: 'this',
      title: 'This message',
      role: 'this',
      description: parsed.meta.summary,
      message: parsed.raw,
    },
  ];

  const ackReply = (description: string): RelatedTemplate | null => {
    if (!canReply) return null;
    const first = errors[0];
    return {
      id: 'ack',
      title: first ? 'Typical reply — ACK (AR)' : 'Typical reply — ACK (AA)',
      role: 'reply',
      description: first
        ? `Application reject naming the first error: ${first.message}`
        : description,
      message: buildAck(
        parsed,
        first
          ? { code: 'AR', errorText: first.message, errorCode: ackErrorCodeFor(first.message) }
          : { code: 'AA' },
      ),
    };
  };
  const push = (t: RelatedTemplate | null) => {
    if (t) templates.push(t);
  };

  if (typeKey.startsWith('ORM')) {
    push(ackReply('Application accept acknowledging the order control ID.'));
    if (canReply) {
      const reject = errors.length > 0;
      templates.push({
        id: 'orr',
        title: reject ? 'Order response — ORR^O02 reject' : 'Order response — ORR^O02 accept',
        role: 'reply',
        description: `${reject ? 'MSA AR + ORC UA, because the order has errors.' : 'MSA AA + ORC OK.'} Structure only.${missingNote}`,
        message: buildOrr(parsed, { disposition: reject ? 'reject' : 'accept' }),
      });
    }
    templates.push({
      id: 'oru-follow',
      title: 'Typical next — ORU^R01 shell',
      role: 'next',
      description: `Result shell reusing the order's patient and IDs; placeholder OBX only.${missingNote}`,
      message: buildOruShell(parsed, { resultStatus: 'F' }),
    });
  } else if (typeKey.startsWith('ORU')) {
    push(ackReply('Acknowledge the result message.'));
    // The order travels the other way (placer → filler), so its MSH is the reply direction.
    templates.push({
      id: 'orm-parent',
      title: 'Related earlier — ORM^O01 shell',
      role: 'before',
      description: `Order that typically precedes this result (same patient and IDs).${missingNote}`,
      message: [
        replyMsh(parsed, 'ORM^O01^ORM_O01', msgId('ORM'), now),
        ['PID', '1', '', pid3, '', pid5].join(fs),
        ['ORC', 'NW', placer, filler, '', '', '', '', '', now].join(fs),
        ['OBR', '1', placer, filler, service, '', '', now].join(fs),
      ].join('\r'),
    });
  } else if (typeKey.startsWith('ADT')) {
    push(ackReply('Acknowledge the ADT event.'));
    if (parsed.meta.triggerEvent === 'A40') {
      templates.push({
        id: 'adt-a08-after-merge',
        title: 'Typical next — ADT^A08 on survivor',
        role: 'next',
        description: `Downstream systems often expect updates on the surviving MRN after a merge.${missingNote}`,
        message: [
          forwardMsh(parsed, 'ADT^A08^ADT_A08', msgId('ADT'), now),
          ['EVN', 'A08', now].join(fs),
          ['PID', '1', '', pid3, '', pid5].join(fs),
        ].join('\r'),
      });
    }
  } else if (parsed.meta.messageType === 'ACK' || typeKey.startsWith('ACK')) {
    templates.push({
      id: 'ack-note',
      title: 'Match the original',
      role: 'before',
      description: `MSA should echo the inbound MSH-10. This ACK references: ${parsed.segments.find((s) => s.id === 'MSA')?.fields.find((f) => f.index === 2)?.raw || '—'}.`,
      message: parsed.raw,
    });
  } else {
    push(ackReply('Generic application accept for the current control ID.'));
  }

  return templates;
}
