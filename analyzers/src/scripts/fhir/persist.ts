import { createMessagePersistence } from '../shared/persist';

export const { isPersistOptIn, setPersistOptIn, loadPersistedMessage, savePersistedMessage } =
  createMessagePersistence('fhir-workbench');
