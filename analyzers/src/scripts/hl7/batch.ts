import { splitMllpFrames } from './parser';

export interface Hl7BatchItem {
  index: number;
  raw: string;
  preview: string;
  messageType: string;
  controlId: string;
}

function normalizeNewlines(input: string): string {
  return input.replace(/\r\n/g, '\r').replace(/\n/g, '\r').trim();
}

function previewLine(raw: string): string {
  const msh = raw.split('\r').find((l) => l.startsWith('MSH')) || raw.slice(0, 80);
  return msh.length > 72 ? `${msh.slice(0, 72)}…` : msh;
}

function mshField(raw: string, index: number): string {
  const msh = raw.split('\r').find((l) => l.startsWith('MSH'));
  if (!msh || msh.length < 4) return '';
  const fs = msh.charAt(3);
  const parts = msh.split(fs);
  // MSH-1 is "MSH", MSH-2 is encoding — field N is parts[N-1] for N>=2, but
  // because MSH-1 has no leading empty, parts[0]=MSH, parts[1]=encoding (=MSH-2),
  // so MSH-n is parts[n-1].
  return (parts[index - 1] || '').trim();
}

/**
 * Split a paste that may contain multiple ER7 messages: several MLLP frames from a
 * wire log, several MSH segments in one block, or both.
 */
export function splitHl7Batch(input: string): Hl7BatchItem[] {
  const cleaned = normalizeNewlines(input);
  if (!cleaned) return [];

  const messages: string[][] = [];
  for (const frame of splitMllpFrames(cleaned)) {
    const lines = frame.split('\r').map((l) => l.trim()).filter(Boolean);
    let current: string[] = [];
    for (const line of lines) {
      if (line.startsWith('MSH') && current.length) {
        messages.push(current);
        current = [line];
      } else {
        current.push(line);
      }
    }
    if (current.length) messages.push(current);
  }

  return messages.map((segs, index) => {
    const raw = segs.join('\r');
    const typeField = mshField(raw, 9);
    const type = typeField.split('^').slice(0, 2).filter(Boolean).join('^') || '—';
    return {
      index,
      raw,
      preview: previewLine(raw),
      messageType: type,
      controlId: mshField(raw, 10) || '—',
    };
  });
}
