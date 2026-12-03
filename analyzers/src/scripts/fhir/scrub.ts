/**
 * Local PHI scrubber for FHIR JSON — replaces common PII fields with synthetic values.
 * Educational / screenshot-safe; not a formal de-identification algorithm.
 */

const FAKE_FAMILY = 'Example';
const FAKE_GIVEN = ['Alex'];
const FAKE_DISPLAY = 'Example, Alex';
const FAKE_ID = 'MRN-SCRUBBED';
const FAKE_PHONE = '555-0100';
const FAKE_EMAIL = 'alex.example@example.org';
const FAKE_URL = 'https://example.org';
const FAKE_LINE = ['100 Demo Street'];
const FAKE_CITY = 'Anytown';
const FAKE_POSTAL = '00000';
const FAKE_BIRTH = '1980-01-01';
const FAKE_DEATH = '2000-01-01';
const REDACTED_TEXT = '[[redacted]]';
const REDACTED_NARRATIVE = '<div xmlns="http://www.w3.org/1999/xhtml">[[redacted narrative]]</div>';

/** Elements that point at a person, so their `display` is a name. */
const PERSON_REF_KEYS = new Set([
  'subject', 'patient', 'generalPractitioner', 'performer', 'requester', 'author', 'resultsInterpreter',
  'referrer', 'individual', 'who', 'actor', 'recorder', 'asserter', 'informationSource',
]);
const PERSON_REF_RE = /^(Patient|Practitioner|PractitionerRole|RelatedPerson|Person)\//;

export interface FhirScrubResult {
  message: string;
  changed: boolean;
  /** Kinds of data replaced, in plain words ("names", "birth dates"…). */
  scrubbed: string[];
}

/** What a scrub never touches, so the status line can say so. */
export const FHIR_SCRUB_KEPT = 'codes, resource ids and references, and dates other than birth and death';

function isObj(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

class Scrubber {
  readonly found = new Set<string>();

  private mark(kind: string): void {
    this.found.add(kind);
  }

  private humanName(n: unknown): unknown {
    if (!isObj(n)) return n;
    this.mark('names');
    return { ...n, family: FAKE_FAMILY, given: FAKE_GIVEN, text: undefined, prefix: undefined, suffix: undefined };
  }

  private telecom(t: unknown): unknown {
    if (!isObj(t) || typeof t.value !== 'string') return t;
    this.mark('phone numbers and emails');
    const system = typeof t.system === 'string' ? t.system : '';
    const value =
      system === 'email' || t.value.includes('@') ? FAKE_EMAIL : system === 'url' ? FAKE_URL : FAKE_PHONE;
    return { ...t, value };
  }

  private address(a: unknown): unknown {
    if (!isObj(a)) return a;
    this.mark('addresses');
    return { ...a, line: FAKE_LINE, city: FAKE_CITY, postalCode: FAKE_POSTAL, district: undefined, text: undefined };
  }

  value(key: string, value: unknown): unknown {
    if (Array.isArray(value)) return value.map((item) => this.value(key, item));
    if (isObj(value)) return this.object(value, key);
    if (typeof value !== 'string') return value;
    const k = key.toLowerCase();
    if (k === 'city') return FAKE_CITY;
    if (k === 'postalcode' || k === 'zip') return FAKE_POSTAL;
    if ((k === 'text' || k === 'diagnostics') && /\b(doe|jane|john|smith)\b/i.test(value)) {
      this.mark('names');
      return value.replace(/\b(Doe|Jane|John|Smith)\b/gi, FAKE_FAMILY);
    }
    return value;
  }

  object(obj: Record<string, unknown>, parentKey = ''): Record<string, unknown> {
    const out: Record<string, unknown> = {};
    const isPersonRef =
      PERSON_REF_KEYS.has(parentKey) || (typeof obj.reference === 'string' && PERSON_REF_RE.test(obj.reference));

    for (const [key, value] of Object.entries(obj)) {
      if (key === 'name' && (Array.isArray(value) || (isObj(value) && ('family' in value || 'given' in value)))) {
        // HumanName is an array on Patient/Practitioner but a single object on Patient.contact.
        out[key] = Array.isArray(value) ? value.map((n) => this.humanName(n)) : this.humanName(value);
        continue;
      }
      if (key === 'telecom' && Array.isArray(value)) {
        out[key] = value.map((t) => this.telecom(t));
        continue;
      }
      if (key === 'address') {
        out[key] = Array.isArray(value) ? value.map((a) => this.address(a)) : this.address(value);
        continue;
      }
      if (key === 'identifier' && Array.isArray(value)) {
        this.mark('identifiers');
        out[key] = value.map((id, i) => (isObj(id) ? { ...id, value: `${FAKE_ID}-${i + 1}` } : id));
        continue;
      }
      if (key === 'birthDate' && typeof value === 'string') {
        this.mark('birth dates');
        // Keep the precision the sender used (YYYY, YYYY-MM or YYYY-MM-DD).
        out[key] = FAKE_BIRTH.slice(0, value.length === 4 ? 4 : value.length === 7 ? 7 : 10);
        continue;
      }
      if (key === 'deceasedDateTime' && typeof value === 'string') {
        this.mark('death dates');
        out[key] = FAKE_DEATH;
        continue;
      }
      if (key === 'display' && typeof value === 'string' && isPersonRef) {
        this.mark('names');
        out[key] = FAKE_DISPLAY;
        continue;
      }
      if (key === 'text' && isObj(value) && typeof value.div === 'string') {
        this.mark('narrative text');
        out[key] = { ...value, div: REDACTED_NARRATIVE };
        continue;
      }
      if (key === 'note' && Array.isArray(value)) {
        this.mark('notes');
        out[key] = value.map((n) => (isObj(n) ? { ...n, text: REDACTED_TEXT, authorString: undefined } : n));
        continue;
      }
      if (key === 'photo' && Array.isArray(value)) {
        this.mark('photos');
        continue;
      }
      if ((key === 'extension' || key === 'modifierExtension') && Array.isArray(value)) {
        out[key] = value.map((ext) => this.extension(ext));
        continue;
      }
      out[key] = this.value(key, value);
    }
    return out;
  }

  /** Free-text, name, address and contact values inside extensions (mother's maiden name, birth place…). */
  private extension(ext: unknown): unknown {
    if (!isObj(ext)) return ext;
    const next: Record<string, unknown> = { ...ext };
    if (typeof next.valueString === 'string') {
      this.mark('extension values');
      next.valueString = REDACTED_TEXT;
    }
    if (next.valueHumanName) next.valueHumanName = this.humanName(next.valueHumanName);
    if (next.valueAddress) next.valueAddress = this.address(next.valueAddress);
    if (next.valueContactPoint) next.valueContactPoint = this.telecom(next.valueContactPoint);
    if (Array.isArray(next.extension)) next.extension = next.extension.map((e) => this.extension(e));
    return next;
  }
}

export function scrubFhir(raw: string): FhirScrubResult {
  const trimmed = raw.trim();
  if (!trimmed) return { message: raw, changed: false, scrubbed: [] };
  try {
    const json = JSON.parse(trimmed) as unknown;
    if (!isObj(json) && !Array.isArray(json)) return { message: raw, changed: false, scrubbed: [] };
    const scrubber = new Scrubber();
    const scrubbed = Array.isArray(json)
      ? json.map((item) => (isObj(item) ? scrubber.object(item) : item))
      : scrubber.object(json);
    const message = JSON.stringify(scrubbed, null, 2);
    return { message, changed: message !== JSON.stringify(json, null, 2), scrubbed: [...scrubber.found] };
  } catch {
    // Fallback: naive string replacements for broken JSON pastes
    const message = raw
      .replace(/\bDoe\b/g, 'Example')
      .replace(/\bJane\b/g, 'Alex')
      .replace(/\bJohn\b/g, 'Alex')
      .replace(/\bSmith\b/g, 'Example')
      .replace(/MRN\d+/gi, FAKE_ID)
      .replace(/ACC\d+/gi, 'ACC-SCRUBBED')
      .replace(/[\w.+-]+@[\w-]+\.[\w.]+/g, FAKE_EMAIL)
      .replace(/555[-.\s]?\d{3}[-.\s]?\d{4}/g, FAKE_PHONE);
    return {
      message,
      changed: message !== raw,
      scrubbed: message !== raw ? ['common names, identifiers, emails and phone numbers (text match only)'] : [],
    };
  }
}
