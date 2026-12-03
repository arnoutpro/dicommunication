import { ANALYZER_SHARED_COPY } from '../analyzer-shared-copy';
import type { Hl7Lang } from './types';

export interface Hl7UiCopy {
  trustLine: string;
  trustMore: string;
  snippetsAndRemember: string;
  exportMenu: string;
  compareWith: string;
  nextMessages: string;
  stubNote: string;
  scrubUndo: string;
  scrubUndone: string;
  wrongFormatFhir: string;
  wrongFormatHl7: string;
  openFhirAnalyzer: string;
  openHl7Analyzer: string;
  brand: string;
  phiPill: string;
  phiPillTitle: string;
  privacyTitle: string;
  privacyLead: string;
  privacyHowTitle: string;
  privacyHowBody: string;
  privacyBenefitsTitle: string;
  privacyBenefit1: string;
  privacyBenefit2: string;
  privacyBenefit3: string;
  privacyLimitsTitle: string;
  privacyLimit1: string;
  privacyLimit2: string;
  privacyLimit3: string;
  privacyLimit4: string;
  privacyPolicyLink: string;
  compare: string;
  help: string;
  config: string;
  about: string;
  worklist: string;
  admin: string;
  fhir: string;
  panelMessage: string;
  panelMessageSub: string;
  panelInspect: string;
  panelRespond: string;
  panelRespondSub: string;
  loadSample: string;
  load: string;
  parse: string;
  scrub: string;
  clear: string;
  remember: string;
  hintParse: string;
  showEmpty: string;
  inspectOverview: string;
  inspectStructure: string;
  inspectFhir: string;
  fhirLead: string;
  fhirTzLabel: string;
  fhirTzHint: string;
  fhirV2Col: string;
  fhirValueCol: string;
  fhirTargetCol: string;
  fhirNotMapped: string;
  fhirCopy: string;
  fhirOpen: string;
  fhirOutLabel: string;
  inspectSearch: string;
  inspectSearchPlaceholder: string;
  inspectTagCol: string;
  inspectDescCol: string;
  inspectValueCol: string;
  inspectFlatEmpty: string;
  inspectFlatHint: string;
  exportCsv: string;
  exportCsvTitle: string;
  exportCsvEmpty: string;
  exportJson: string;
  exportJsonTitle: string;
  importFile: string;
  importFileTitle: string;
  importOkCsv: string;
  importOkJson: string;
  importOkRaw: string;
  importEmpty: string;
  importUnrecognized: string;
  importWrongFhir: string;
  importWrongHl7: string;
  importRebuildFailed: string;
  backOriginal: string;
  orrLabel: string;
  orrDesc: string;
  oruLabel: string;
  oruDesc: string;
  workflowLabel: string;
  orrAccept: string;
  orrReject: string;
  oruShell: string;
  oruStatus: string;
  relatedLabel: string;
  relatedEmpty: string;
  responseRaw: string;
  copy: string;
  responseHint: string;
  ackLabel: string;
  ackCode: string;
  ackError: string;
  copyAck: string;
  inspectAck: string;
  compareTitle: string;
  compareSub: string;
  runCompare: string;
  close: string;
  msgA: string;
  msgB: string;
  loadA: string;
  loadB: string;
  snippets: string;
  saveSnippet: string;
  loadSnippet: string;
  deleteSnippet: string;
  snippetNamePrompt: string;
  helpTitle: string;
  helpAckTitle: string;
  helpAckBody: string;
  helpMllpTitle: string;
  helpMllpBody: string;
  helpPhiTitle: string;
  helpPhiBody: string;
  helpOriginalTitle: string;
  helpOriginalBody: string;
  helpWorkflowTitle: string;
  helpWorkflowBody: string;
  helpCompareTitle: string;
  helpCompareBody: string;
  configTitle: string;
  configSubtitle: string;
  configDisplay: string;
  configLanguage: string;
  configTheme: string;
  configRemember: string;
  configActions: string;
  configLinks: string;
  configAbout: string;
  configWorklist: string;
  configAdmin: string;
  configFhir: string;
  configHome: string;
  batchLabel: string;
  bridgeDefault: string;
  appTitle: string;
  appDescription: string;
}

const en: Hl7UiCopy = {
  ...ANALYZER_SHARED_COPY,
  brand: 'HL7 Message Analyzer',
  inspectFhir: 'As FHIR',
  fhirLead:
    'This message as a FHIR R4 transaction Bundle, following the HL7 v2-to-FHIR Implementation Guide. The table shows where each field went, and why the rest went nowhere.',
  fhirTzLabel: 'Sender’s UTC offset',
  fhirTzHint: 'FHIR needs a time zone on every time. v2 times without one are kept as dates only until you set the sender’s offset.',
  fhirV2Col: 'HL7 v2',
  fhirValueCol: 'Value',
  fhirTargetCol: 'FHIR',
  fhirNotMapped: 'Not mapped',
  fhirCopy: 'Copy FHIR',
  fhirOpen: 'Open in FHIR analyzer',
  fhirOutLabel: 'FHIR transaction Bundle',
  privacyLead:
    'The HL7 Message Analyzer is client-side only. It runs in this browser. Your paste, imports, and exports are not sent to the Dicommunication server or to any other server.',
  privacyBenefit1: 'PHI and production-like messages never leave this computer unless you copy, download, or screenshot them yourself.',
  privacyBenefit2: 'No account, no upload, and no server-side log of the message you pasted.',
  privacyBenefit3: 'Once the page is loaded, you can keep working even if the network drops.',
  privacyLimit1: 'We cannot recover a message you clear or close. There is no cloud backup.',
  privacyLimit4: 'Very large files are limited by this device’s memory. This is an educational analyzer, not a certified clinical interface engine.',
  about: 'About',
  worklist: 'Worklist',
  admin: 'Admin',
  fhir: 'FHIR',
  panelRespondSub: 'Workflow stubs, related templates, ACK builder',
  hintParse: 'Pasting parses right away · Ctrl/⌘ + Enter re-parses after edits · Import opens CSV or JSON from this computer · Related templates never overwrite this field',
  inspectSearchPlaceholder: 'Filter by tag, label, or value…',
  inspectTagCol: 'HL7 tag',
  inspectValueCol: 'Value',
  inspectFlatHint: 'A flat list of every field — easier to scan and search than the segment tree.',
  exportCsvTitle: 'Download visible Inspect rows as CSV (opens in Excel or Sheets)',
  exportCsvEmpty: 'Parse a message first',
  exportJsonTitle: 'Download visible Inspect rows as JSON (includes the original HL7)',
  importFileTitle: 'Open CSV or JSON from this computer — nothing is uploaded',
  importOkCsv: 'Imported from CSV',
  importOkJson: 'Imported from JSON',
  importOkRaw: 'Imported HL7 file',
  importUnrecognized: 'Could not read this file as HL7, CSV, or JSON',
  importRebuildFailed: 'Could not rebuild an HL7 message from this table',
  orrLabel: 'ORR',
  orrDesc: 'Order response — accept or reject the order (after the ACK).',
  oruLabel: 'ORU',
  oruDesc: 'Observation/result — the report message (shell with placeholder text only).',
  workflowLabel: 'Workflow builders',
  orrAccept: 'ORR accept',
  orrReject: 'ORR reject',
  oruShell: 'ORU shell',
  oruStatus: 'ORU status',
  relatedEmpty: 'Related templates appear after a valid parse.',
  responseRaw: 'Response message (raw)',
  responseHint: 'Select a related template, workflow stub, or Inspect ACK to view its raw HL7 here.',
  ackLabel: 'ACK builder',
  ackCode: 'Code',
  ackError: 'Error text',
  copyAck: 'Copy ACK',
  inspectAck: 'Inspect ACK',
  compareSub: 'Side-by-side field diff — catches control-ID and PID mismatches',
  helpAckTitle: 'ACK control IDs',
  helpAckBody:
    'When you acknowledge a message, MSA-2 must echo the inbound MSH-10 (Message Control ID). The ACK builder does this automatically. AA = accept, AE = application error, AR = reject.',
  helpMllpTitle: 'MLLP framing',
  helpMllpBody:
    'Wire logs often wrap ER7 with MLLP: start block 0x0B, end block 0x1C + 0x0D. Paste the whole frame — the analyzer strips framing before parse.',
  helpPhiTitle: 'PHI',
  helpPhiBody:
    'Nothing is uploaded. Use How it works under the message box (or Client-side only in Config) for the details, benefits, and limits. Use Scrub PHI before screenshots — it replaces common name, MRN, accession, and address fields with synthetic values. Always review the result.',
  helpOriginalTitle: 'Original message',
  helpOriginalBody:
    'The Message panel always keeps your original paste. Related templates and Inspect ACK only change what is shown in Inspect — use Back to original anytime. Export CSV / JSON downloads the visible Inspect fields. Import uses those table Values (edit PID-5 in rows, not the raw snapshot) — nothing is uploaded.',
  helpWorkflowTitle: 'ORM → ORR → ORU',
  helpWorkflowBody:
    'ORM = order. ORR = order response (accept/reject). ORU = observation/result (the report). Stubs copy the patient and order IDs from the original and leave anything it lacks blank; OBX text is always [[edit report text]]. ORR accept is refused for an order with errors, like an AA ACK.',
  helpCompareTitle: 'Compare & batch',
  helpCompareBody:
    'Use Compare… next to Copy ACK (or in Config). Comparing a message with its ACK first checks the reply: MSA-2 against MSH-10, MSH-11, version and swapped applications. Multi-message logs and MLLP wire logs show a batch picker under Message.',
  configFhir: 'FHIR Message Analyzer',
  batchLabel: 'Several messages in this paste. Pick one to inspect',
  bridgeDefault: 'Open similar order in Worklist',
  appTitle: 'HL7 Message Analyzer — App | PACS Administration',
  appDescription:
    'Free HL7 Message Analyzer: paste HL7 v2 / ER7, inspect segments and fields, validate, scrub PHI, compare messages, and build AA/AE/AR ACK, ORR, and ORU stubs — entirely in your browser.',
};

const COPY: Record<Hl7Lang, Hl7UiCopy> = { en };

export function getHl7UiCopy(lang: Hl7Lang = 'en'): Hl7UiCopy {
  return COPY[lang] ?? COPY.en;
}
