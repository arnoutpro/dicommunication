import { createMessagePersistence } from '../shared/persist';

export const { isPersistOptIn, setPersistOptIn, loadPersistedMessage, savePersistedMessage } =
  createMessagePersistence('hl7-workbench');
