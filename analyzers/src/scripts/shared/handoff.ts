/**
 * The HL7 analyzer's "Open in FHIR analyzer" puts the converted Bundle here
 * (sessionStorage, this tab only); the FHIR analyzer loads it once and removes it.
 */
export const FHIR_HANDOFF_KEY = 'az-handoff-fhir';

/** Dicommunication: a message handed from the analyzers to the HL7 send page (sessionStorage, this tab only). */
export const SEND_HANDOFF_KEY = 'az-handoff-hl7-send';

/** Take the handed-over text, if any, and clear it so a reload doesn't load it again. */
export function takeHandoff(key: string): string | null {
  try {
    const value = sessionStorage.getItem(key);
    if (value !== null) sessionStorage.removeItem(key);
    return value;
  } catch {
    return null;
  }
}
