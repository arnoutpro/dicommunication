/**
 * Lightweight FHIR XML → JSON converter for pasted payloads.
 * Handles common R4 XML shapes; not a full FHIR XML specification implementation.
 */

function isElement(n: Node): n is Element {
  return n.nodeType === Node.ELEMENT_NODE;
}

function localName(el: Element): string {
  return el.localName || el.nodeName.replace(/^.*:/, '');
}

function childElements(el: Element): Element[] {
  return Array.from(el.childNodes).filter(isElement);
}

function parsePrimitive(text: string): unknown {
  const t = text.trim();
  if (t === 'true') return true;
  if (t === 'false') return false;
  if (/^-?\d+$/.test(t)) {
    const n = Number(t);
    if (Number.isSafeInteger(n)) return n;
  }
  if (/^-?\d+\.\d+$/.test(t)) {
    const n = Number(t);
    if (!Number.isNaN(n)) return n;
  }
  return t;
}

function elementToValue(el: Element): unknown {
  const name = localName(el);
  // xhtml narrative
  if (name === 'div' || el.getAttribute('xmlns') === 'http://www.w3.org/1999/xhtml') {
    return el.innerHTML || el.textContent || '';
  }

  const valueAttr = el.getAttribute('value');
  const kids = childElements(el);

  if (valueAttr !== null && kids.length === 0) {
    return parsePrimitive(valueAttr);
  }

  // url / value attributes on Extension-like nodes with children still build object
  if (kids.length === 0) {
    if (valueAttr !== null) return parsePrimitive(valueAttr);
    const text = (el.textContent || '').trim();
    return text ? parsePrimitive(text) : null;
  }

  const obj: Record<string, unknown> = {};
  if (valueAttr !== null) obj.value = parsePrimitive(valueAttr);
  const urlAttr = el.getAttribute('url');
  if (urlAttr) obj.url = urlAttr;
  const idAttr = el.getAttribute('id');
  if (idAttr) obj.id = idAttr;

  for (const child of kids) {
    const key = localName(child);
    const val = elementToValue(child);
    if (Object.prototype.hasOwnProperty.call(obj, key)) {
      const existing = obj[key];
      if (Array.isArray(existing)) existing.push(val);
      else obj[key] = [existing, val];
    } else {
      // FHIR XML: repeating elements appear as siblings — promote to array when second appears
      obj[key] = val;
    }
  }

  // Second pass: if only one child name appears multiple times we already array'd.
  // For known always-array FHIR elements that appear once, leave as single (JSON FHIR allows both).
  return obj;
}

export function isLikelyFhirXml(raw: string): boolean {
  const t = raw.trim();
  if (!t.startsWith('<')) return false;
  return (
    /<(?:\w+:)?(Bundle|Patient|ServiceRequest|ImagingStudy|DiagnosticReport|Observation|OperationOutcome|Practitioner|Encounter)\b/i.test(
      t,
    ) || /xmlns\s*=\s*["']urn:hl7-org:fhir/i.test(t)
  );
}

export function fhirXmlToJson(raw: string): unknown {
  const parser = new DOMParser();
  const doc = parser.parseFromString(raw.trim(), 'application/xml');
  const parseError = doc.querySelector('parsererror');
  if (parseError) {
    throw new Error(parseError.textContent?.trim() || 'XML parse error');
  }
  const root = doc.documentElement;
  if (!root) throw new Error('Empty XML document');

  const name = localName(root);
  const body = elementToValue(root);
  if (body && typeof body === 'object' && !Array.isArray(body)) {
    return { resourceType: name, ...(body as Record<string, unknown>) };
  }
  return { resourceType: name, value: body };
}
