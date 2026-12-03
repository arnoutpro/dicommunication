import { createSnippetStore, type StoredSnippet } from '../shared/snippets';

export type Hl7Snippet = StoredSnippet;

export const { listSnippets, saveSnippet, deleteSnippet, getSnippet } =
  createSnippetStore<Hl7Snippet>('hl7-workbench-snippets-v1');
