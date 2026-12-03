import { ANALYZER_SHARED_COPY } from '../analyzer-shared-copy';
import type { FhirLang } from './types';

export interface FhirUiCopy {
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
  hl7: string;
  panelMessage: string;
  panelMessageSub: string;
  panelInspect: string;
  panelRespond: string;
  panelRespondSub: string;
  loadSample: string;
  load: string;
  parse: string;
  format: string;
  scrub: string;
  clear: string;
  remember: string;
  hintParse: string;
  showEmpty: string;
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
  backBundle: string;
  inspectEntry: string;
  highlightsLabel: string;
  inspectOverview: string;
  inspectStructure: string;
  inspectSearch: string;
  inspectSearchPlaceholder: string;
  inspectPathCol: string;
  inspectDescCol: string;
  inspectValueCol: string;
  inspectFlatEmpty: string;
  inspectFlatHint: string;
  relatedLabel: string;
  relatedEmpty: string;
  responseRaw: string;
  copy: string;
  responseHint: string;
  outcomeLabel: string;
  outcomeEmpty: string;
  outcomeSeverity: string;
  outcomeCode: string;
  outcomeDiagnostics: string;
  outcomeExpression: string;
  copyOutcome: string;
  inspectOutcome: string;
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
  helpParseTitle: string;
  helpParseBody: string;
  helpTreeTitle: string;
  helpTreeBody: string;
  helpPhiTitle: string;
  helpPhiBody: string;
  helpOutcomeTitle: string;
  helpOutcomeBody: string;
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
  configHl7: string;
  configHome: string;
  bundleEntries: string;
  appTitle: string;
  appDescription: string;
  emptyTree: string;
  metaType: string;
  metaId: string;
  metaUpdated: string;
}

const en: FhirUiCopy = {
  ...ANALYZER_SHARED_COPY,
  brand: 'FHIR Message Analyzer',
  privacyLead:
    'The FHIR Message Analyzer is client-side only. It runs in this browser. Your paste, imports, and exports are not sent to the Dicommunication server or to any other server.',
  privacyBenefit1: 'PHI and production-like resources never leave this computer unless you copy, download, or screenshot them yourself.',
  privacyBenefit2: 'No account, no upload, and no server-side log of the JSON you pasted.',
  privacyBenefit3: 'Once the page is loaded, you can keep working even if the network drops.',
  privacyLimit1: 'We cannot recover a resource you clear or close. There is no cloud backup.',
  privacyLimit4: 'Very large Bundles are limited by this device’s memory. This is an educational analyzer, not a certified clinical FHIR server.',
  about: 'About',
  worklist: 'Worklist',
  admin: 'Admin',
  hl7: 'HL7',
  panelRespondSub: 'Related stubs & OperationOutcome builder',
  format: 'Format',
  hintParse: 'Pasting parses right away · Ctrl/⌘ + Enter re-parses after edits · Format pretty-prints JSON or converts FHIR XML; nothing else changes your paste · Import opens JSON or CSV · Related templates never overwrite this field',
  exportCsvTitle: 'Download visible Overview rows as CSV (opens in Excel or Sheets)',
  exportCsvEmpty: 'Parse a resource first',
  exportJsonTitle: 'Download visible Overview rows as JSON (includes the FHIR resource)',
  importFileTitle: 'Open JSON or CSV from this computer — nothing is uploaded',
  importOkCsv: 'Imported from CSV',
  importOkJson: 'Imported from JSON',
  importOkRaw: 'Imported FHIR file',
  importUnrecognized: 'Could not read this file as FHIR JSON or CSV',
  importRebuildFailed: 'Could not rebuild a FHIR resource from this table',
  backBundle: 'Back to Bundle',
  inspectEntry: 'Inspect',
  highlightsLabel: 'Key facts',
  inspectSearchPlaceholder: 'Filter by path, label, or value…',
  inspectPathCol: 'Path',
  inspectValueCol: 'Value',
  inspectFlatHint: 'A flat list of important paths — easier than digging through nested JSON.',
  relatedEmpty: 'Parse a resource to see companion stubs.',
  responseRaw: 'Response / related JSON',
  responseHint: 'Pick a related template to see its JSON here.',
  outcomeLabel: 'OperationOutcome builder',
  outcomeEmpty: 'Paste or load a resource to build an OperationOutcome for it.',
  outcomeSeverity: 'Severity',
  outcomeCode: 'Code',
  outcomeDiagnostics: 'Diagnostics',
  outcomeExpression: 'Expression (optional)',
  copyOutcome: 'Copy outcome',
  inspectOutcome: 'Inspect outcome',
  compareSub: 'Path-level diff — catch identifier and reference mismatches.',
  helpParseTitle: 'Parse',
  helpParseBody:
    'Paste a FHIR R4 JSON resource or Bundle. Format pretty-prints JSON or converts common FHIR XML. Import opens a JSON or Inspect CSV file from this computer. The analyzer shows structure, meta, highlights, and educational validation hints. Nothing is uploaded.',
  helpTreeTitle: 'Inspect',
  helpTreeBody:
    'Overview shows key facts and a flat, searchable path list (easiest for most pastes). Structure shows the nested JSON tree when you need to dig deeper. Show empty lists null and blank paths in both views. Export CSV and Export JSON download the visible Overview rows; JSON also includes the FHIR resource. Import rebuilds from that JSON or CSV.',
  helpPhiTitle: 'PHI scrub',
  helpPhiBody:
    'Nothing is uploaded. Use How it works under the message box (or Client-side only in Config) for the details, benefits, and limits. Scrub replaces names, identifiers, phones, and addresses with synthetic values for safer screenshots. Prefer synthetic data; this is not a formal de-ID algorithm.',
  helpOutcomeTitle: 'OperationOutcome',
  helpOutcomeBody:
    'A minimal OperationOutcome, the FHIR analogue of an ACK, built live from the pasted resource. When the resource has errors it starts as an error outcome naming the first problem; information is only allowed for a clean resource and always uses the informational code. Use Inspect outcome to open it in the tree.',
  helpCompareTitle: 'Compare',
  helpCompareBody:
    'Use Compare… next to Copy outcome (or in Config) for a side-by-side path diff of changed, removed and added values — useful for reference and identifier mismatches. FHIR XML is read as JSON.',
  configHl7: 'HL7 Message Analyzer',
  bundleEntries: 'Bundle entries',
  appTitle: 'FHIR Message Analyzer | PACS Administration',
  appDescription:
    'Paste FHIR R4 JSON, scan Overview (key facts + searchable paths), get soft validation hints, scrub PHI, and build OperationOutcome stubs — entirely in your browser.',
  emptyTree: 'Nothing to parse yet.',
  metaType: 'resourceType',
  metaId: 'id',
  metaUpdated: 'lastUpdated',
};

const COPY: Record<FhirLang, FhirUiCopy> = { en };

export function getFhirUiCopy(lang: FhirLang = 'en'): FhirUiCopy {
  return COPY[lang] ?? COPY.en;
}
