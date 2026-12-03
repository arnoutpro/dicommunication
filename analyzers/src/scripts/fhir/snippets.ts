import { createSnippetStore, type StoredSnippet } from '../shared/snippets';

export type FhirSnippet = StoredSnippet;

export const { listSnippets, saveSnippet, deleteSnippet, getSnippet } =
  createSnippetStore<FhirSnippet>('fhir-workbench-snippets-v1');
