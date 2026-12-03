/* Dicommunication: changed from pacsadministration.com. See analyzers/README.md. */
import type { Hl7ParsedMessage } from './parser';

export interface WorklistBridge {
  href: string;
  label: string;
  detail: string;
}

/** The link into the Worklist simulator of pacsadministration.com does not exist in Dicommunication. */
export function buildWorklistBridge(_parsed: Hl7ParsedMessage): WorklistBridge | null {
  return null;
}
