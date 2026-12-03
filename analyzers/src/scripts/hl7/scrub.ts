import { parseHl7 } from './parser';

/** What a scrub never touches, so the status line can say so. */
export const HL7_SCRUB_KEPT = 'MSH routing, codes, and dates other than birth and death';

const FAKE_NAMES = ['DOE^JANE^A', 'SMITH^JOHN^B', 'NGUYEN^ANH^C', 'GARCIA^MARIA^L'];
const FAKE_STREETS = ['100 DEMO STREET', '200 SAMPLE AVE', '300 TEST ROAD'];

function pick<T>(arr: T[], i: number): T {
  return arr[i % arr.length]!;
}

function fakeMrn(seed: string, i: number): string {
  let n = 0;
  for (let c = 0; c < seed.length; c++) n = (n + seed.charCodeAt(c) * (c + 1)) % 90000;
  return `MRN${String(10000 + ((n + i * 17) % 90000))}`;
}

function fakeAcc(i: number): string {
  return `ACC${String(70000 + ((i * 37) % 20000))}`;
}

/**
 * Best-effort local PHI scrubber for screenshots / sharing.
 * Replaces common identity fields with synthetic values. Not a guarantee of full de-identification.
 */
export function scrubHl7(raw: string): { message: string; changed: boolean; notes: string[] } {
  const parsed = parseHl7(raw);
  if (!parsed) {
    return { message: raw, changed: false, notes: ['Nothing to scrub — message did not parse.'] };
  }

  const notes: string[] = [];
  const lines = parsed.raw.split(/\r/);
  let nameIdx = 0;
  let idIdx = 0;
  let streetIdx = 0;
  let changed = false;

  const out = lines.map((line) => {
    if (!line || line.length < 3) return line;
    const id = line.slice(0, 3);
    const fs = parsed.fieldSeparator;

    if (id === 'MSH') {
      // Keep structure; optionally anonymize sending/receiving apps if they look site-specific — leave apps for troubleshooting.
      return line;
    }

    const parts = line.split(fs);

    const set = (idx: number, value: string) => {
      // parts[0] is segment id; HL7 field N is parts[N]
      if (parts.length <= idx) {
        while (parts.length <= idx) parts.push('');
      }
      if (parts[idx] !== value) {
        parts[idx] = value;
        changed = true;
      }
    };

    if (id === 'PID') {
      if (parts[3]) {
        const repeats = parts[3].split(parsed.encoding.repeat);
        parts[3] = repeats
          .map((rep, ri) => {
            const comps = rep.split(parsed.encoding.component);
            const old = comps[0] || rep;
            comps[0] = fakeMrn(old || 'x', idIdx++);
            return comps.join(parsed.encoding.component);
          })
          .join(parsed.encoding.repeat);
        changed = true;
        notes.push('Scrubbed PID-3 identifiers');
      }
      if (parts[5]) {
        set(5, pick(FAKE_NAMES, nameIdx++));
        notes.push('Scrubbed PID-5 patient name');
      }
      if (parts[7]) {
        set(7, '19800101');
        notes.push('Scrubbed PID-7 date of birth');
      }
      if (parts[11]) {
        const comps = parts[11].split(parsed.encoding.component);
        comps[0] = pick(FAKE_STREETS, streetIdx++);
        if (comps[2] !== undefined) comps[2] = 'CITY';
        if (comps[3] !== undefined) comps[3] = 'ST';
        if (comps[4] !== undefined) comps[4] = '00000';
        parts[11] = comps.join(parsed.encoding.component);
        changed = true;
        notes.push('Scrubbed PID-11 address');
      }
      if (parts[6]) {
        set(6, 'EXAMPLE');
        notes.push("Scrubbed PID-6 mother's maiden name");
      }
      if (parts[9]) {
        set(9, '');
        notes.push('Scrubbed PID-9 alias');
      }
      if (parts[13]) {
        set(13, '5550000000');
        notes.push('Scrubbed PID-13 phone/email');
      }
      if (parts[14]) {
        set(14, '5550000001');
        notes.push('Scrubbed PID-14 business phone');
      }
      if (parts[20]) {
        set(20, '');
        notes.push("Scrubbed PID-20 driver's license");
      }
      if (parts[29]) {
        set(29, '20000101');
        notes.push('Scrubbed PID-29 death date');
      }
      if (parts[18]) {
        set(18, `ACCT${1000 + idIdx}`);
      }
      if (parts[19]) {
        set(19, '');
      }
    }

    if (id === 'IPC' && parts[1]) {
      const comps = parts[1].split(parsed.encoding.component);
      comps[0] = fakeAcc(idIdx++);
      parts[1] = comps.join(parsed.encoding.component);
      changed = true;
      notes.push('Scrubbed IPC-1 accession');
    }

    if (id === 'MRG' && parts[1]) {
      const comps = parts[1].split(parsed.encoding.component);
      comps[0] = fakeMrn(comps[0] || 'mrg', idIdx++);
      parts[1] = comps.join(parsed.encoding.component);
      changed = true;
      notes.push('Scrubbed MRG-1 prior identifier');
    }

    if (id === 'ORC' || id === 'OBR') {
      if (parts[2]) {
        set(2, `ORD${80000 + idIdx}`);
      }
      if (parts[3]) {
        set(3, fakeAcc(idIdx++));
        notes.push(`Scrubbed ${id}-3 order/accession`);
      }
      // Accession number in OBR-18 (IHE, HL7 v2.3.1)
      if (id === 'OBR' && parts[18]) {
        set(18, fakeAcc(idIdx++));
        notes.push('Scrubbed OBR-18 accession');
      }
      // Ordering provider names in ORC-12 / OBR-16
      const providerIdx = id === 'ORC' ? 12 : 16;
      if (parts[providerIdx]) {
        const comps = parts[providerIdx].split(parsed.encoding.component);
        if (comps[0]) comps[0] = 'DOC001';
        if (comps[1]) comps[1] = 'PROVIDER';
        if (comps[2]) comps[2] = 'DEMO';
        parts[providerIdx] = comps.join(parsed.encoding.component);
        changed = true;
        notes.push(`Scrubbed ${id}-${providerIdx} ordering provider`);
      }
    }

    if (id === 'NK1') {
      // Next of kin: name, address, phones.
      if (parts[2]) {
        set(2, pick(FAKE_NAMES, nameIdx++));
        notes.push('Scrubbed NK1-2 next-of-kin name');
      }
      if (parts[4]) {
        set(4, [pick(FAKE_STREETS, streetIdx++), '', 'CITY', 'ST', '00000'].join(parsed.encoding.component));
        notes.push('Scrubbed NK1-4 next-of-kin address');
      }
      if (parts[5]) {
        set(5, '5550000002');
        notes.push('Scrubbed NK1-5 next-of-kin phone');
      }
      if (parts[6]) {
        set(6, '5550000003');
        notes.push('Scrubbed NK1-6 next-of-kin business phone');
      }
    }

    if (id === 'PV1') {
      // Attending, referring, consulting and admitting doctors.
      for (const idx of [7, 8, 9, 17]) {
        if (!parts[idx]) continue;
        const comps = parts[idx].split(parsed.encoding.component);
        if (comps[0]) comps[0] = 'DOC001';
        if (comps[1]) comps[1] = 'PROVIDER';
        if (comps[2]) comps[2] = 'DEMO';
        parts[idx] = comps.join(parsed.encoding.component);
        changed = true;
        notes.push(`Scrubbed PV1-${idx} doctor`);
      }
    }

    if (id === 'OBX' && parts[5] && parts[5].length > 8) {
      // Keep short codes; scrub longer free text
      set(5, '[[redacted observation text]]');
      notes.push('Scrubbed OBX-5 observation text');
    }

    if (id === 'NTE' && parts[3]) {
      set(3, '[[redacted comment]]');
      notes.push('Scrubbed NTE-3 comment');
    }

    return parts.join(fs);
  });

  const uniqueNotes = [...new Set(notes)];
  if (!changed) {
    uniqueNotes.push('No common identity fields found to scrub.');
  } else {
    uniqueNotes.unshift('Local scrub only — review before sharing; not a legal de-identification guarantee.');
  }

  return {
    message: out.join('\r'),
    changed,
    notes: uniqueNotes,
  };
}
