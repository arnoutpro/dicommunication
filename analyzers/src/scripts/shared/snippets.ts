/* Dicommunication: changed from pacsadministration.com. See analyzers/README.md. */
export interface StoredSnippet {
  id: string;
  name: string;
  message: string;
  savedAt: number;
}

/**
 * Saved snippets kept messages in the browser's local storage. Dicommunication keeps no patient data, so the
 * snippet list is always empty and nothing can be saved.
 */
export function createSnippetStore<T extends StoredSnippet = StoredSnippet>(_storageKey: string) {
  return {
    listSnippets: (): T[] => [],
    saveSnippet: (_name: string, _message: string): T | null => null,
    deleteSnippet: (_id: string): void => {},
    getSnippet: (_id: string): T | null => null,
  };
}
