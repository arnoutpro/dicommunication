/* Dicommunication: changed from pacsadministration.com. See analyzers/README.md. */
/**
 * Dicommunication keeps no patient data, not even in the browser: a pasted message exists only on the page.
 * The opt-in "remember last message" of the original is switched off here.
 */
export function createMessagePersistence(_prefix: string) {
  return {
    isPersistOptIn: (): boolean => false,
    setPersistOptIn: (_enabled: boolean): void => {},
    loadPersistedMessage: (): string | null => null,
    savePersistedMessage: (_message: string): void => {},
  };
}
