import { HL7_SAMPLES } from '../data/hl7/samples';
import type { Hl7Lang } from '../data/hl7/types';
import { getHl7UiCopy } from '../data/hl7/ui-copy';
import { ackErrorCodeFor, buildAck, type AckCode } from './hl7/ack';
import { splitHl7Batch } from './hl7/batch';
import { componentLabel, fieldType } from './hl7/datatypes';
import { diffHl7 } from './hl7/diff';
import { hl7ToFhir, type MapRow } from './hl7/to-fhir';
import { buildOrr } from './hl7/orr';
import { buildOruShell, type OruResultStatus } from './hl7/oru-shell';
import { decodeHl7Escapes, parseHl7, type Hl7Field, type Hl7ParsedMessage, type Hl7ParseIssue } from './hl7/parser';
import {
  isPersistOptIn,
  loadPersistedMessage,
  savePersistedMessage,
  setPersistOptIn,
} from './hl7/persist';
import { buildRelatedTemplates } from './hl7/related';
import { HL7_SCRUB_KEPT, scrubHl7 } from './hl7/scrub';
import { deleteSnippet, getSnippet, listSnippets, saveSnippet } from './hl7/snippets';
import { validateHl7 } from './hl7/validate';
import { holdModal } from './shared/modal';
import { askScrubOnPaste } from './shared/scrub-prompt';
import { renderCappedIssues, wireIssueToggle } from './shared/issues';
import { wireDetailsMenus } from './shared/menu';
import { wireTablistKeys } from './shared/tabs';
import { buildWorklistBridge } from './hl7/worklist-bridge';
import { FHIR_HANDOFF_KEY, SEND_HANDOFF_KEY } from './shared/handoff';
import { buildCsv, csvDelimiter, csvFilename, downloadCsv, downloadJson, jsonFilename } from './csv-download';
import { detectPastedFormat, importInspectText, type ImportErrorCode } from './inspect-import';
import { initThemeChoice, initThemePreference, syncThemeChoice } from './theme-preference';

function resolveLang(root: HTMLElement): Hl7Lang {
  const raw = root.dataset.hl7Lang;
  if (raw === 'en') return raw;
  return 'en';
}

function $(sel: string, root: ParentNode = document): HTMLElement | null {
  return root.querySelector(sel);
}

function escapeHtml(s: string): string {
  return s
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function formatEr7Display(message: string): string {
  return message.replace(/\r\n/g, '\n').replace(/\r/g, '\n');
}

async function copyText(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
}

function inspectRows(parsed: Hl7ParsedMessage, showEmpty: boolean): string[][] {
  const rows: string[][] = [];
  for (const seg of parsed.segments) {
    const fields = showEmpty
      ? seg.fields
      : seg.fields.filter((field) => field.raw.trim().length > 0);
    for (const field of fields) {
      rows.push([
        String(seg.index + 1),
        seg.id,
        seg.name,
        `${seg.id}-${field.index}`,
        field.label,
        field.raw,
      ]);
    }
  }
  return rows;
}

/** Filter inspectRows() tuples by HL7 tag, label, or value for the Overview search box. */
function filterInspectRows(rows: string[][], query: string): string[][] {
  const q = query.trim().toLowerCase();
  if (!q) return rows;
  return rows.filter(
    ([, , , tag, label, value]) =>
      tag.toLowerCase().includes(q) || label.toLowerCase().includes(q) || value.toLowerCase().includes(q),
  );
}

function renderFlatList(
  rows: string[][],
  host: HTMLElement,
  query: string,
  emptyMessage: string,
  noMatchMessage: string,
): string[][] {
  if (!rows.length) {
    host.innerHTML = `<tr><td colspan="3" class="az-empty">${escapeHtml(emptyMessage)}</td></tr>`;
    return rows;
  }
  const filtered = filterInspectRows(rows, query);
  if (!filtered.length) {
    host.innerHTML = `<tr><td colspan="3" class="az-empty">${escapeHtml(noMatchMessage)}</td></tr>`;
    return filtered;
  }
  host.innerHTML = filtered
    .map(([, , , tag, label, value]) => {
      const display = value || '—';
      const emptyClass = value.trim() ? '' : ' is-empty';
      return `<tr class="az-flat-row${emptyClass}">
        <td class="az-col-tag"><code>${escapeHtml(tag)}</code></td>
        <td class="az-col-desc">${escapeHtml(label)}</td>
        <td class="az-col-value" title="${escapeHtml(display)}">${escapeHtml(display)}</td>
      </tr>`;
    })
    .join('');
  return filtered;
}

type InspectTab = 'overview' | 'structure' | 'fhir';

/** As FHIR table: mapped rows first, then a group of fields that went nowhere. */
function renderMapRows(rows: MapRow[], unmapped: MapRow[], notMappedLabel: string): string {
  const row = (r: MapRow, mapped: boolean) => `
    <tr class="az-map-row${mapped ? '' : ' is-unmapped'}">
      <td class="az-col-tag"><code>${escapeHtml(r.v2)}</code></td>
      <td class="az-col-value" title="${escapeHtml(r.value)}">${escapeHtml(r.value || '—')}</td>
      <td class="az-map-target">${
        !mapped ? '' : r.fhir.startsWith('(') ? `<span class="az-map-role">${escapeHtml(r.fhir.slice(1, -1))}</span>` : `<code>${escapeHtml(r.fhir)}</code>`
      }${
        r.note ? `<span class="az-map-note">${escapeHtml(r.note)}</span>` : ''
      }</td>
    </tr>`;
  const head = unmapped.length
    ? `<tr class="az-map-group"><th scope="rowgroup" colspan="3">${escapeHtml(notMappedLabel)} · ${unmapped.length}</th></tr>`
    : '';
  return rows.map((r) => row(r, true)).join('') + head + unmapped.map((r) => row(r, false)).join('');
}

/** Value cell in Structure; adds the decoded text when the value holds escape sequences. */
function valueCell(value: string, decoded: string | null): string {
  const display = value || '—';
  const decodedLine = decoded === null
    ? ''
    : `<span class="az-decoded"><span class="az-decoded-label">Decoded</span>${escapeHtml(decoded.replace(/\r\n?/g, '\n'))}</span>`;
  return `<td class="az-col-value" title="${escapeHtml(display)}">${escapeHtml(display)}${decodedLine}</td>`;
}

/**
 * Sub-rows under a field in Structure: one per component (PID-5.1 Family Name),
 * and one per repetition when the field repeats (PID-3[2].1). Empty components
 * are left out unless Show empty is on. MSH-1/2 hold the separators, so never split.
 */
function componentRows(
  parsed: Hl7ParsedMessage,
  segmentId: string,
  field: Hl7Field,
  type: string,
  showEmpty: boolean,
): string {
  if (segmentId === 'MSH' && field.index <= 2) return '';
  const repeated = field.repeats.length > 1;
  const hasComponents = field.repeats.some((rep) => rep.length > 1);
  if (!repeated && !hasComponents) return '';

  const rows: string[] = [];
  const row = (tag: string, label: string, value: string) => {
    rows.push(`
          <tr class="az-comp-row${value ? '' : ' is-empty'}">
            <td class="az-col-tag"><code>${escapeHtml(tag)}</code></td>
            <td class="az-col-desc">${escapeHtml(label)}</td>
            ${valueCell(value, decodeHl7Escapes(value, parsed.encoding, parsed.fieldSeparator))}
          </tr>`);
  };

  field.repeats.forEach((components, r) => {
    const base = `${segmentId}-${field.index}${repeated ? `[${r + 1}]` : ''}`;
    if (components.length <= 1) {
      const value = components[0]?.raw ?? '';
      if (repeated && (value || showEmpty)) row(base, `Repetition ${r + 1}`, value);
      return;
    }
    components.forEach((component, c) => {
      if (!component.raw && !showEmpty) return;
      row(`${base}.${c + 1}`, componentLabel(type, c + 1), component.raw);
    });
  });
  return rows.join('');
}

function renderTree(parsed: Hl7ParsedMessage, host: HTMLElement, showEmpty: boolean): void {
  const parts: string[] = [];
  for (const seg of parsed.segments) {
    const visibleFields = showEmpty
      ? seg.fields
      : seg.fields.filter((field) => field.raw.trim().length > 0);

    const hiddenCount = seg.fields.length - visibleFields.length;
    const obxValueType = seg.id === 'OBX' ? seg.fields.find((f) => f.index === 2)?.raw ?? '' : '';
    const rows = visibleFields
      .map((field) => {
        const tag = `${seg.id}-${field.index}`;
        const type = fieldType(seg.id, field.index, obxValueType);
        const typeChip = type ? ` <span class="az-dtype" title="HL7 data type">${escapeHtml(type)}</span>` : '';
        const subRows = componentRows(parsed, seg.id, field, type, showEmpty);
        // A split field decodes per component; decoding the whole field would mix escaped and real delimiters.
        const decoded =
          subRows || (seg.id === 'MSH' && field.index <= 2)
            ? null
            : decodeHl7Escapes(field.raw, parsed.encoding, parsed.fieldSeparator);
        return `
          <tr>
            <td class="az-col-tag"><code>${escapeHtml(tag)}</code></td>
            <td class="az-col-desc">${escapeHtml(field.label)}${typeChip}</td>
            ${valueCell(field.raw, decoded)}
          </tr>${subRows}`;
      })
      .join('');

    parts.push(`
      <details class="az-seg-card" open role="listitem">
        <summary>
          <span class="az-seg-id">${escapeHtml(seg.id)}</span>
          <span class="az-seg-name">${escapeHtml(seg.name)}</span>
          <span class="az-status-pill">#${seg.index + 1}</span>
          ${
            !showEmpty && hiddenCount > 0
              ? `<span class="az-empty-count">${hiddenCount} empty hidden</span>`
              : ''
          }
        </summary>
        <div class="az-table-wrap">
          <table class="az-field-table">
            <thead>
              <tr>
                <th scope="col">HL7 tag</th>
                <th scope="col">Description</th>
                <th scope="col">Value</th>
              </tr>
            </thead>
            <tbody>
              ${
                rows ||
                `<tr><td colspan="3" class="az-empty">${
                  hiddenCount > 0
                    ? 'All fields empty — enable “Show empty” to list them.'
                    : 'No fields'
                }</td></tr>`
              }
            </tbody>
          </table>
        </div>
      </details>
    `);
  }
  host.innerHTML = parts.join('') || '<p class="az-empty">No segments parsed.</p>';
}

function renderIssues(issueList: Hl7ParseIssue[], host: HTMLElement): void {
  if (!issueList.length) {
    host.innerHTML = '';
    host.hidden = true;
    return;
  }
  host.hidden = false;
  const order = { error: 0, warning: 1, info: 2 } as const;
  const sorted = [...issueList].sort((a, b) => order[a.severity] - order[b.severity]);
  const row = (i: Hl7ParseIssue) =>
    `<div class="az-issue az-issue--${i.severity}"><span class="az-issue-sev">${i.severity}</span>${escapeHtml(i.message)}</div>`;
  host.innerHTML = renderCappedIssues(sorted.map(row), sorted.filter((i) => i.severity === 'error').length);
}

function renderRelated(
  parsed: Hl7ParsedMessage,
  host: HTMLElement,
  onInspect: (msg: string, label: string) => void,
  errors: Hl7ParseIssue[] = [],
): void {
  const templates = buildRelatedTemplates(parsed, { errors }).filter((t) => t.role !== 'this');
  if (!templates.length) {
    host.innerHTML = '<p class="az-empty">No related templates for this message type.</p>';
    return;
  }
  host.innerHTML = templates
    .map(
      (t) => `
      <button type="button" class="az-related-card" data-related-id="${escapeHtml(t.id)}" data-role="${t.role}">
        <div class="az-related-top">
          <span class="az-related-title">${escapeHtml(t.title)}</span>
          <span class="az-status-pill">${escapeHtml(t.role)}</span>
        </div>
        <span class="az-related-desc">${escapeHtml(t.description)}</span>
      </button>`,
    )
    .join('');

  host.querySelectorAll<HTMLButtonElement>('[data-related-id]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const id = btn.dataset.relatedId;
      const match = templates.find((t) => t.id === id);
      if (match) onInspect(match.message, match.title);
    });
  });
}

function setMeta(parsed: Hl7ParsedMessage | null, root: HTMLElement, inspectLabel = 'Inspect'): void {
  const summary = $('[data-hl7-summary]', root);
  const typeEl = $('[data-hl7-type]', root);
  const controlEl = $('[data-hl7-control]', root);
  const versionEl = $('[data-hl7-version]', root);
  const topbar = $('[data-hl7-topbar-panel]', root);
  if (!parsed) {
    if (summary) {
      summary.textContent = 'Paste an HL7 v2 message or load a sample.';
      summary.title = '';
    }
    if (typeEl) typeEl.textContent = '—';
    if (controlEl) controlEl.textContent = '—';
    if (versionEl) versionEl.textContent = '—';
    if (topbar) topbar.textContent = inspectLabel;
    return;
  }
  const typeKey = [parsed.meta.messageType, parsed.meta.triggerEvent].filter(Boolean).join('^') || '—';
  if (summary) {
    summary.textContent = parsed.meta.summary;
    // The line is truncated to one row; the tooltip carries the full summary.
    summary.title = parsed.meta.summary;
  }
  if (typeEl) typeEl.textContent = typeKey;
  if (controlEl) controlEl.textContent = parsed.meta.controlId || '—';
  if (versionEl) versionEl.textContent = parsed.meta.version || '—';
  if (topbar) topbar.textContent = typeKey === '—' ? inspectLabel : typeKey;
}

export function initHl7Workbench(root: HTMLElement): void {
  const lang = resolveLang(root);
  const ui = getHl7UiCopy(lang);

  const viewerRoot = document.getElementById('hl7-viewer-root') ?? root;
  // Dicommunication: where the FHIR analyzer and the HL7 send page live (empty when the FHIR analyzer is not there).
  const fhirUrl = root.dataset.fhirUrl || '';
  const sendUrl = root.dataset.sendUrl || '';

  const input = $('[data-hl7-input]', root) as HTMLTextAreaElement | null;
  const tree = $('[data-hl7-tree]', root);
  const flatBody = $('[data-hl7-flat-body]', root);
  const flatFilter = $('[data-hl7-flat-filter]', root) as HTMLInputElement | null;
  const overviewPanel = $('[data-hl7-inspect-overview]', root);
  const structurePanel = $('[data-hl7-inspect-structure]', root);
  const fhirPanel = $('[data-hl7-inspect-fhir]', root);
  const fhirReason = $('[data-hl7-fhir-reason]', root);
  const fhirBody = $('[data-hl7-fhir-body]', root);
  const fhirSummary = $('[data-hl7-fhir-summary]', root);
  const fhirRows = $('[data-hl7-fhir-rows]', root);
  const fhirOut = $<HTMLTextAreaElement>('[data-hl7-fhir-out]', root);
  const fhirTz = $<HTMLInputElement>('[data-hl7-fhir-tz]', root);
  const issues = $('[data-hl7-issues]', root);
  const related = $('[data-hl7-related]', root);
  const ackOut = $('[data-hl7-ack-out]', root) as HTMLTextAreaElement | null;
  const sampleSelect = $('[data-hl7-samples]', root) as HTMLSelectElement | null;
  const snippetSelect = $('[data-hl7-snippets]', root) as HTMLSelectElement | null;
  const status = $('[data-hl7-status]', root);
  const ackCode = $('[data-hl7-ack-code]', root) as HTMLSelectElement | null;
  const ackError = $('[data-hl7-ack-error]', root) as HTMLInputElement | null;
  const helpPanel = $('[data-hl7-help]', root);
  const backBtn = $('[data-hl7-back-original]', root);
  const banner = $('[data-hl7-inspecting-banner]', root);
  const bannerLabel = $('[data-hl7-inspecting-label]', root);
  const showEmptyToggle = $('[data-hl7-show-empty]', root) as HTMLInputElement | null;
  const exportCsvBtn = $('[data-hl7-export-csv]', root) as HTMLButtonElement | null;
  const exportJsonBtn = $('[data-hl7-export-json]', root) as HTMLButtonElement | null;
  const importBtn = $('[data-hl7-import]', root) as HTMLButtonElement | null;
  const importFile = $('[data-hl7-import-file]', root) as HTMLInputElement | null;
  const respondRaw = $('[data-hl7-respond-raw]', root) as HTMLTextAreaElement | null;
  const respondLabel = $('[data-hl7-respond-label]', root);
  const copyRespondBtn = $('[data-hl7-copy-respond]', root) as HTMLButtonElement | null;
  const workflow = $('[data-hl7-workflow]', root);
  const oruStatus = $('[data-hl7-oru-status]', root) as HTMLSelectElement | null;
  const bridge = $('[data-hl7-bridge]', root);
  const bridgeLink = $('[data-hl7-bridge-link]', root) as HTMLAnchorElement | null;
  const bridgeTitle = $('[data-hl7-bridge-title]', root);
  const bridgeDetail = $('[data-hl7-bridge-detail]', root);
  const batchHost = $('[data-hl7-batch]', root);
  const batchList = $('[data-hl7-batch-list]', root);
  const persistToggle = $('[data-hl7-persist]', root) as HTMLInputElement | null;
  const persistConfig = document.querySelector(
    '[data-hl7-persist-config]',
  ) as HTMLInputElement | null;
  const compareOverlay = $('[data-hl7-compare]', root);
  const compareOpenBtns = Array.from(viewerRoot.querySelectorAll<HTMLElement>('[data-hl7-compare-open]'));
  const privacyOverlay = $('[data-hl7-privacy]', root);
  const privacyOpenBtns = Array.from(
    viewerRoot.querySelectorAll<HTMLButtonElement>('[data-hl7-privacy-open]'),
  );
  /** Release functions for open modal overlays (restores inert state and focus). */
  const modalRelease = new Map<HTMLElement, () => void>();
  const privacyCloseBtn = $('[data-hl7-privacy-close]', root) as HTMLButtonElement | null;
  const diffA = $('[data-hl7-diff-a]', root) as HTMLTextAreaElement | null;
  const diffB = $('[data-hl7-diff-b]', root) as HTMLTextAreaElement | null;
  const diffSummary = $('[data-hl7-diff-summary]', root);
  const diffResults = $('[data-hl7-diff-results]', root);

  const drawer = document.getElementById('hl7-config-drawer');
  const backdrop = document.getElementById('hl7-config-backdrop');

  if (!input || !tree || !related || !ackOut) return;

  let originalParsed: Hl7ParsedMessage | null = null;
  /** Validation errors of the original, computed once per parse (validateHl7 isn't idempotent). */
  let originalErrors: Hl7ParseIssue[] = [];
  let ackCodeTouched = false;
  let ackErrorTouched = false;
  let preScrubValue: string | null = null;
  let originalRaw = '';
  let inspectingParsed: Hl7ParsedMessage | null = null;
  let inspectingRaw = '';
  let inspectingLabel = 'Original';
  let viewingOriginal = true;
  let showEmptyFields = false;
  let inspectTab: InspectTab = 'overview';
  let selectedBatchIndex = 0;

  const scrubUndoBtn = $('[data-hl7-scrub-undo]', root);
  const setScrubUndo = (value: string | null) => {
    preScrubValue = value;
    scrubUndoBtn?.classList.toggle('hidden', value === null);
  };

  // Status stays until the next action replaces it, so it can't be missed mid-typing.
  const flash = (msg: string) => {
    if (!status) return;
    status.textContent = msg;
  };

  const configOpenBtn = $('[data-hl7-config-open]', viewerRoot) as HTMLButtonElement | null;
  if (drawer) drawer.inert = true;

  const openConfig = () => {
    syncThemeChoice();
    drawer?.classList.add('is-open');
    drawer?.setAttribute('aria-hidden', 'false');
    if (drawer) drawer.inert = false;
    backdrop?.classList.add('is-visible');
    backdrop?.setAttribute('aria-hidden', 'false');
    configOpenBtn?.setAttribute('aria-expanded', 'true');
    document.body.classList.add('az-config-open');
    window.setTimeout(() => ($('.wl-config-close', drawer ?? root) as HTMLElement | null)?.focus(), 0);
  };

  const closeConfig = () => {
    const wasOpen = drawer?.classList.contains('is-open');
    drawer?.classList.remove('is-open');
    drawer?.setAttribute('aria-hidden', 'true');
    if (drawer) drawer.inert = true;
    backdrop?.classList.remove('is-visible');
    backdrop?.setAttribute('aria-hidden', 'true');
    configOpenBtn?.setAttribute('aria-expanded', 'false');
    document.body.classList.remove('az-config-open');
    if (wasOpen && drawer?.contains(document.activeElement)) configOpenBtn?.focus();
  };

  /** Show or hide an overlay as a real modal: background inert, focus returned on close. */
  const setModal = (overlay: HTMLElement, open: boolean) => {
    const wasOpen = !overlay.hidden;
    if (open && !wasOpen) modalRelease.set(overlay, holdModal(overlay, () => configOpenBtn));
    overlay.hidden = !open;
    overlay.setAttribute('aria-hidden', open ? 'false' : 'true');
    if (!open && wasOpen) {
      modalRelease.get(overlay)?.();
      modalRelease.delete(overlay);
    }
  };

  const setPrivacyOpen = (open: boolean) => {
    if (!privacyOverlay) return;
    setModal(privacyOverlay, open);
    privacyOpenBtns.forEach((btn) => btn.setAttribute('aria-expanded', open ? 'true' : 'false'));
    if (open) window.setTimeout(() => privacyCloseBtn?.focus(), 0);
  };

  const setHelpOpen = (open: boolean) => {
    if (!helpPanel) return;
    helpPanel.hidden = !open;
    helpPanel.setAttribute('aria-hidden', open ? 'false' : 'true');
    viewerRoot
      .querySelectorAll('[data-hl7-help-toggle]')
      .forEach((btn) => btn.setAttribute('aria-expanded', open ? 'true' : 'false'));
  };

  const setCompareOpen = (open: boolean, { seed = false } = {}) => {
    if (!compareOverlay) return;
    setModal(compareOverlay, open);
    compareOpenBtns.forEach((btn) => btn.setAttribute('aria-expanded', open ? 'true' : 'false'));
    document.body.classList.toggle('az-compare-open', open);

    if (open && seed) {
      if (diffA && !diffA.value.trim()) {
        diffA.value = formatEr7Display(originalRaw || input.value);
      }
      if (diffB && !diffB.value.trim()) {
        // The reply you built is what you want to check against the original.
        const src = ackOut.value || respondRaw?.value;
        if (src) diffB.value = src;
      }
      // Prefer focusing A for paste workflows
      window.setTimeout(() => diffA?.focus(), 0);
      // Both sides pre-filled: show the result straight away instead of an empty box.
      if (diffA?.value.trim() && diffB?.value.trim()) window.setTimeout(() => runDiff(), 0);
    }

    const topbar = $('[data-hl7-topbar-panel]', root);
    if (open && topbar) topbar.textContent = ui.compare;
    else if (!open) setMeta(inspectingParsed, root, ui.panelInspect);
  };

  const refreshSnippetSelect = () => {
    if (!snippetSelect) return;
    const current = snippetSelect.value;
    snippetSelect.innerHTML = '';
    const placeholder = document.createElement('option');
    placeholder.value = '';
    placeholder.disabled = true;
    placeholder.selected = true;
    placeholder.textContent = ui.loadSnippet;
    snippetSelect.appendChild(placeholder);
    for (const snip of listSnippets()) {
      const opt = document.createElement('option');
      opt.value = snip.id;
      opt.textContent = snip.name;
      snippetSelect.appendChild(opt);
    }
    if (current && [...snippetSelect.options].some((o) => o.value === current)) {
      snippetSelect.value = current;
      placeholder.selected = false;
    }
  };

  const syncPersistToggles = (enabled: boolean) => {
    if (persistToggle) persistToggle.checked = enabled;
    if (persistConfig) persistConfig.checked = enabled;
  };

  const applyPersistPreference = (enabled: boolean) => {
    setPersistOptIn(enabled);
    syncPersistToggles(enabled);
    if (enabled) savePersistedMessage(input.value);
    flash(enabled ? 'Will remember last message locally' : 'Local remember off');
  };

  const ackGuard = $('[data-hl7-ack-guard]', root);
  const copyAckBtn = $('[data-hl7-copy-ack]', root) as HTMLButtonElement | null;
  const useAckBtn = $('[data-hl7-use-ack]', root) as HTMLButtonElement | null;
  const ackFor = $('[data-hl7-ack-for]', root);

  /**
   * Rebuild the ACK, refusing the replies that would mislead a receiver: no ACK at all
   * without an MSH-10 to echo, and no AA accept for a message that has errors.
   */
  const refreshAck = () => {
    const source = originalParsed;
    let blocked = '';
    if (!source) {
      ackOut.value = '';
    } else {
      const code = (ackCode?.value as AckCode) || 'AA';
      if (!source.segments.some((seg) => seg.id === 'MSH') || !source.meta.controlId) {
        blocked = 'No ACK possible: this message has no MSH-10 control ID to acknowledge. Fix the MSH segment first.';
      } else if (code === 'AA' && originalErrors.length) {
        const count = originalErrors.length === 1 ? 'an error' : `${originalErrors.length} errors`;
        blocked = `An AA accept would be wrong: this message has ${count}. Use AE or AR, or fix the message first.`;
      }
      const errorText = ackError?.value?.trim() || undefined;
      ackOut.value = blocked
        ? ''
        : formatEr7Display(
            buildAck(source, {
              code,
              errorText: code === 'AA' ? undefined : errorText || 'Application error',
              errorCode: originalErrors[0] ? ackErrorCodeFor(originalErrors[0].message) : '207',
            }),
          );
    }
    if (ackGuard) {
      ackGuard.textContent = blocked;
      ackGuard.hidden = !blocked;
    }
    if (copyAckBtn) copyAckBtn.disabled = !ackOut.value;
    if (useAckBtn) useAckBtn.disabled = !ackOut.value;
    if (ackFor) {
      const type = [source?.meta.messageType, source?.meta.triggerEvent].filter(Boolean).join('^');
      ackFor.textContent = ackOut.value && source ? `Answers ${type || 'message'} · MSH-10 ${source.meta.controlId}` : '';
      ackFor.hidden = !ackFor.textContent;
    }
  };

  /** New original: suggest AR with the first error when the message is broken, AA otherwise. */
  const defaultAckForOriginal = () => {
    if (ackCode && !ackCodeTouched) ackCode.value = originalErrors.length ? 'AR' : 'AA';
    if (ackError && !ackErrorTouched) ackError.value = originalErrors[0]?.message ?? '';
  };

  const updateRespondRaw = () => {
    if (!respondRaw) return;
    if (viewingOriginal || !inspectingRaw) {
      respondRaw.value = '';
      if (respondLabel) {
        respondLabel.textContent = ui.responseHint;
      }
      if (copyRespondBtn) copyRespondBtn.disabled = true;
      return;
    }
    respondRaw.value = formatEr7Display(inspectingRaw);
    if (respondLabel) respondLabel.textContent = inspectingLabel;
    if (copyRespondBtn) copyRespondBtn.disabled = false;
  };

  const updateWorkflowVisibility = () => {
    if (!workflow) return;
    const type = originalParsed?.meta.messageType || '';
    const show = type === 'ORM' || type === 'ORU';
    workflow.hidden = !show;
  };

  const updateBridge = (parsed: Hl7ParsedMessage | null) => {
    if (!bridge || !bridgeLink) return;
    const source = parsed || originalParsed;
    if (!source) {
      bridge.hidden = true;
      return;
    }
    const info = buildWorklistBridge(source);
    if (!info) {
      bridge.hidden = true;
      return;
    }
    bridge.hidden = false;
    bridgeLink.href = info.href;
    if (bridgeTitle) bridgeTitle.textContent = info.label;
    if (bridgeDetail) bridgeDetail.textContent = info.detail;
  };

  const updateInspectChrome = () => {
    if (viewingOriginal) {
      backBtn?.classList.add('hidden');
      banner?.classList.add('hidden');
    } else {
      backBtn?.classList.remove('hidden');
      banner?.classList.remove('hidden');
      if (bannerLabel) {
        bannerLabel.textContent = `Inspecting: ${inspectingLabel} — original stays left · raw reply on the right`;
      }
    }
    updateRespondRaw();
  };

  const updateFlatList = () => {
    if (!flatBody) return;
    const rows = inspectingParsed ? inspectRows(inspectingParsed, showEmptyFields) : [];
    const filtered = renderFlatList(rows, flatBody, flatFilter?.value || '', 'Nothing to parse yet.', ui.inspectFlatEmpty);
    if (exportCsvBtn) exportCsvBtn.disabled = !inspectingParsed || filtered.length === 0;
  };

  const renderFhir = () => {
    if (!fhirReason || !fhirBody || !fhirRows || !fhirOut || !fhirSummary) return;
    const conversion = inspectingParsed ? hl7ToFhir(inspectingParsed, { tzOffset: fhirTz?.value ?? '' }) : null;
    if (!conversion?.supported || !conversion.bundle) {
      fhirReason.textContent = conversion?.reason ?? 'Nothing to convert yet.';
      fhirReason.hidden = false;
      fhirBody.hidden = true;
      fhirOut.value = '';
      return;
    }
    fhirReason.hidden = true;
    fhirBody.hidden = false;
    const counts = new Map<string, number>();
    for (const r of conversion.resources) counts.set(r, (counts.get(r) ?? 0) + 1);
    const made = [...counts].map(([r, n]) => (n > 1 ? `${n} × ${r}` : r)).join(', ');
    fhirSummary.textContent = `${conversion.typeKey} → ${made} · ${conversion.rows.length} fields mapped, ${conversion.unmapped.length} not mapped`;
    fhirRows.innerHTML = renderMapRows(conversion.rows, conversion.unmapped, ui.fhirNotMapped);
    fhirOut.value = JSON.stringify(conversion.bundle, null, 2);
  };

  const setInspectTab = (tab: InspectTab) => {
    inspectTab = tab;
    const isOverview = tab === 'overview';
    overviewPanel?.classList.toggle('hidden', !isOverview);
    structurePanel?.classList.toggle('hidden', tab !== 'structure');
    fhirPanel?.classList.toggle('hidden', tab !== 'fhir');
    root.querySelectorAll<HTMLButtonElement>('[data-hl7-inspect-tab]').forEach((btn) => {
      const active = btn.dataset.hl7InspectTab === tab;
      btn.classList.toggle('is-active', active);
      btn.setAttribute('aria-selected', active ? 'true' : 'false');
      btn.tabIndex = active ? 0 : -1;
    });
    if (tab === 'structure' && inspectingParsed) {
      renderTree(inspectingParsed, tree, showEmptyFields);
    }
    if (tab === 'fhir') renderFhir();
  };

  const showInspection = (
    parsed: Hl7ParsedMessage | null,
    label: string,
    isOriginal: boolean,
    rawOverride?: string,
  ) => {
    inspectingParsed = parsed;
    inspectingLabel = label;
    viewingOriginal = isOriginal;
    inspectingRaw = isOriginal ? '' : rawOverride || parsed?.raw || '';
    setMeta(parsed, root, ui.panelInspect);
    updateInspectChrome();
    updateBridge(isOriginal ? parsed : originalParsed);

    if (!parsed) {
      tree.innerHTML = '<p class="az-empty">Nothing to parse yet.</p>';
      updateFlatList();
      if (inspectTab === 'fhir') renderFhir();
      if (exportJsonBtn) exportJsonBtn.disabled = true;
      if (issues) {
        issues.hidden = true;
        issues.innerHTML = '';
      }
      return;
    }

    const validated = validateHl7(parsed);
    parsed.issues = validated;
    updateFlatList();
    if (inspectTab === 'structure') renderTree(parsed, tree, showEmptyFields);
    if (inspectTab === 'fhir') renderFhir();
    if (exportJsonBtn) exportJsonBtn.disabled = false;
    if (issues) renderIssues(validated, issues);
  };

  showEmptyToggle?.addEventListener('change', () => {
    showEmptyFields = Boolean(showEmptyToggle.checked);
    updateFlatList();
    if (inspectingParsed && inspectTab === 'structure') {
      renderTree(inspectingParsed, tree, showEmptyFields);
    }
  });

  const inspectTabs = Array.from(root.querySelectorAll<HTMLButtonElement>('[data-hl7-inspect-tab]'));
  inspectTabs.forEach((btn) => {
    btn.tabIndex = btn.getAttribute('aria-selected') === 'true' ? 0 : -1;
    btn.addEventListener('click', () => {
      const tab = btn.dataset.hl7InspectTab;
      if (tab === 'overview' || tab === 'structure' || tab === 'fhir') setInspectTab(tab);
    });
  });

  fhirTz?.addEventListener('input', () => renderFhir());
  $('[data-hl7-fhir-copy]', root)?.addEventListener('click', async () => {
    if (!fhirOut?.value) return;
    const ok = await copyText(fhirOut.value);
    flash(ok ? 'FHIR Bundle copied' : 'Copy failed');
  });
  $('[data-hl7-fhir-open]', root)?.addEventListener('click', () => {
    if (!fhirOut?.value || !fhirUrl) return;
    // Same tab, same browser: sessionStorage carries the Bundle without a URL or a server.
    try {
      sessionStorage.setItem(FHIR_HANDOFF_KEY, fhirOut.value);
    } catch {
      flash('Couldn’t hand the Bundle over in this browser; copy it instead.');
      return;
    }
    window.location.href = fhirUrl;
  });
  // Dicommunication: hand a message (the pasted one, the ACK or the reply) over to the HL7 send page.
  root.querySelectorAll<HTMLElement>('[data-hl7-send-from]').forEach((button) => {
    button.addEventListener('click', () => {
      const source = button.dataset.hl7SendFrom;
      const field = source === 'ack' ? ackOut : source === 'respond' ? respondRaw : input;
      const text = field?.value.trim() ?? '';
      if (!text || !sendUrl) {
        flash('Nothing to send yet');
        return;
      }
      try {
        sessionStorage.setItem(SEND_HANDOFF_KEY, text);
      } catch {
        flash('Couldn’t hand the message over in this browser; copy it instead.');
        return;
      }
      window.location.href = sendUrl;
    });
  });
  wireTablistKeys(inspectTabs);
  wireDetailsMenus(root);
  wireIssueToggle(issues);

  flatFilter?.addEventListener('input', () => updateFlatList());

  const inspectExportRows = () => {
    if (!inspectingParsed) return null;
    const rows = filterInspectRows(inspectRows(inspectingParsed, showEmptyFields), flatFilter?.value || '');
    if (!rows.length) return null;
    return rows;
  };

  const inspectExportNameParts = () => {
    const { messageType, triggerEvent, controlId } = inspectingParsed!.meta;
    const typePart = [messageType, triggerEvent].filter((part) => part && part !== '—').join('_');
    return [typePart, controlId];
  };

  exportCsvBtn?.addEventListener('click', () => {
    const rows = inspectExportRows();
    if (!inspectingParsed || !rows) {
      flash(ui.exportCsvEmpty);
      return;
    }
    const delimiter = csvDelimiter(lang);
    const csv = buildCsv(
      ['SegmentIndex', 'Segment', 'SegmentName', 'HL7Tag', 'Description', 'Value'],
      rows,
      delimiter,
    );
    downloadCsv(csvFilename(inspectExportNameParts(), 'inspect'), csv);
    flash('CSV downloaded');
  });

  exportJsonBtn?.addEventListener('click', () => {
    const rows = inspectExportRows();
    if (!inspectingParsed || !rows) {
      flash(ui.exportCsvEmpty);
      return;
    }
    downloadJson(jsonFilename(inspectExportNameParts(), 'inspect'), {
      kind: 'hl7-inspect',
      raw: inspectingParsed.raw,
      rows: rows.map(([segmentIndex, segment, segmentName, hl7Tag, description, value]) => ({
        SegmentIndex: segmentIndex,
        Segment: segment,
        SegmentName: segmentName,
        HL7Tag: hl7Tag,
        Description: description,
        Value: value,
      })),
    });
    flash('JSON downloaded');
  });

  const importErrorText = (code: ImportErrorCode): string => {
    if (code === 'empty') return ui.importEmpty;
    if (code === 'wrong-tool-fhir') return ui.importWrongFhir;
    if (code === 'wrong-tool-hl7') return ui.importWrongHl7;
    if (code === 'rebuild-failed') return ui.importRebuildFailed;
    return ui.importUnrecognized;
  };

  importBtn?.addEventListener('click', () => importFile?.click());
  importFile?.addEventListener('change', () => {
    const file = importFile.files?.[0];
    importFile.value = '';
    if (!file) return;
    void file.text().then((text) => {
      const result = importInspectText(text, 'hl7');
      if (!result.ok) {
        flash(importErrorText(result.code));
        return;
      }
      setOriginalFromRaw(result.message, { syncInput: true });
      flash(result.kind === 'csv' ? ui.importOkCsv : result.kind === 'json' ? ui.importOkJson : ui.importOkRaw);
    });
  });

  const inspectGenerated = (msg: string, label: string) => {
    const parsed = parseHl7(msg);
    if (!parsed) {
      flash(`Could not parse ${label}`);
      return;
    }
    showInspection(parsed, label, false, msg);
    flash(`Inspecting ${label}`);
  };

  const renderOriginalRelated = () => {
    // No MSH-10 means no real reply is possible; don't offer "Typical reply — ACK (AA)".
    if (!originalParsed || !originalParsed.meta.controlId) {
      related.innerHTML = `<p class="az-empty">${escapeHtml(ui.relatedEmpty)}</p>`;
      return;
    }
    renderRelated(originalParsed, related, (msg, label) => inspectGenerated(msg, label), originalErrors);
  };

  const renderBatchPicker = (raw: string) => {
    if (!batchHost || !batchList) return;
    const items = splitHl7Batch(raw);
    if (items.length <= 1) {
      batchHost.hidden = true;
      batchList.innerHTML = '';
      selectedBatchIndex = 0;
      return;
    }
    batchHost.hidden = false;
    batchList.innerHTML = items
      .map(
        (item) => `
        <button type="button" class="az-batch-item${item.index === selectedBatchIndex ? ' is-active' : ''}" data-batch-index="${item.index}">
          <span class="az-batch-meta">#${item.index + 1} · ${escapeHtml(item.messageType)} · ${escapeHtml(item.controlId)}</span>
          <span class="az-batch-preview">${escapeHtml(item.preview)}</span>
        </button>`,
      )
      .join('');

    batchList.querySelectorAll<HTMLButtonElement>('[data-batch-index]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const idx = Number(btn.dataset.batchIndex);
        const match = items.find((i) => i.index === idx);
        if (!match) return;
        selectedBatchIndex = idx;
        setOriginalFromRaw(match.raw, { syncInput: false, fromBatch: true });
        flash(`Selected message ${idx + 1} of ${items.length}`);
        renderBatchPicker(raw);
      });
    });
  };

  /** Parse/replace the original message field and reset inspection to it. */
  const setOriginalFromRaw = (
    raw: string,
    { syncInput = false, fromBatch = false, persist = true } = {},
  ) => {
    if (syncInput) input.value = formatEr7Display(raw);
    setScrubUndo(null);

    if (detectPastedFormat(raw) === 'fhir') {
      // Not HL7 at all: one clear pointer to the right tool instead of a pile of MSH errors.
      renderBatchPicker('');
      originalRaw = raw;
      originalParsed = null;
      originalErrors = [];
      refreshAck();
      renderOriginalRelated();
      updateWorkflowVisibility();
      showInspection(null, 'Original', true);
      if (issues) {
        issues.hidden = false;
        issues.innerHTML = `<div class="az-issue az-issue--warning">${escapeHtml(ui.wrongFormatFhir)}${
          fhirUrl ? `<a class="az-issue-link" href="${escapeHtml(fhirUrl)}">${escapeHtml(ui.openFhirAnalyzer)} →</a>` : ''
        }</div>`;
      }
      flash(ui.wrongFormatFhir);
      if (persist) savePersistedMessage(input.value);
      return;
    }

    if (!fromBatch) {
      const batch = splitHl7Batch(raw);
      if (batch.length > 1) {
        selectedBatchIndex = 0;
        renderBatchPicker(raw);
        raw = batch[0]?.raw || raw;
      } else {
        renderBatchPicker(raw);
      }
    }

    // A different message: forget edits made to the previous message's ACK, so its
    // code and error text can't leak into a reply for this one.
    if (raw !== originalRaw) {
      ackCodeTouched = false;
      ackErrorTouched = false;
    }
    originalRaw = raw;
    const parsed = parseHl7(raw);
    originalParsed = parsed;
    originalErrors = parsed ? validateHl7(parsed).filter((i) => i.severity === 'error') : [];
    defaultAckForOriginal();
    refreshAck();
    renderOriginalRelated();
    updateWorkflowVisibility();
    showInspection(parsed, 'Original', true);
    if (persist) savePersistedMessage(input.value);
    if (parsed) {
      const type = [parsed.meta.messageType, parsed.meta.triggerEvent].filter(Boolean).join('^');
      const n = originalErrors.length;
      const errors = n === 1 ? '1 error' : `${n} errors`;
      if (!type) flash(`Couldn’t read this as HL7 · ${errors}`);
      else flash(n ? `Parsed ${type} · ${errors}` : `Parsed ${type}`);
    } else {
      flash('');
    }
  };

  if (sampleSelect) {
    for (const sample of HL7_SAMPLES) {
      const opt = document.createElement('option');
      opt.value = sample.id;
      opt.textContent = sample.label;
      sampleSelect.appendChild(opt);
    }
  }

  $('[data-hl7-parse]', root)?.addEventListener('click', () => setOriginalFromRaw(input.value));
  // Parse as soon as something is pasted, like the FHIR analyzer; Parse re-reads after edits.
  // A paste first asks whether to scrub patient data; the answer decides what gets parsed.
  input.addEventListener('paste', () => {
    window.setTimeout(async () => {
      if (!input.value.trim()) return;
      // Only ask when the paste actually carries patient identification.
      const found = scrubHl7(input.value).notes.filter((n) => n.startsWith('Scrubbed ')).map((n) => n.replace(/^Scrubbed /, ''));
      if (!found.length || !(await askScrubOnPaste([...new Set(found)]))) {
        setOriginalFromRaw(input.value);
        return;
      }
      if (!scrubInput()) setOriginalFromRaw(input.value);
    }, 0);
  });
  $('[data-hl7-clear]', root)?.addEventListener('click', () => {
    input.value = '';
    setOriginalFromRaw('');
    if (diffA) diffA.value = '';
    if (diffB) diffB.value = '';
    if (diffSummary) {
      diffSummary.hidden = true;
      diffSummary.innerHTML = '';
    }
    if (diffResults) {
      diffResults.hidden = true;
      diffResults.innerHTML = '';
    }
    flash('Cleared');
  });

  $('[data-hl7-load-sample]', root)?.addEventListener('click', () => {
    const id = sampleSelect?.value;
    const sample = HL7_SAMPLES.find((s) => s.id === id) ?? HL7_SAMPLES[0];
    if (!sample) return;
    setOriginalFromRaw(sample.message, { syncInput: true });
    flash(`Loaded ${sample.label}`);
  });

  /** Scrub the Message field in place; false when there was nothing to scrub. */
  const scrubInput = (): boolean => {
    const before = input.value;
    const result = scrubHl7(before);
    if (!result.changed) {
      flash('Nothing to scrub');
      return false;
    }
    setOriginalFromRaw(result.message, { syncInput: true });
    setScrubUndo(before);
    const fields = result.notes
      .filter((n) => n.startsWith('Scrubbed '))
      .map((n) => n.replace(/^Scrubbed /, '').split(' ')[0]);
    flash(`Scrubbed ${fields.join(', ')}. Kept: ${HL7_SCRUB_KEPT}. Review before sharing.`);
    return true;
  };
  $('[data-hl7-scrub]', root)?.addEventListener('click', () => void scrubInput());

  $('[data-hl7-scrub-undo]', root)?.addEventListener('click', () => {
    if (preScrubValue === null) return;
    setOriginalFromRaw(preScrubValue, { syncInput: true });
    flash(ui.scrubUndone);
  });
  // Typing after a scrub makes the saved original stale; don't offer to restore over new edits.
  input.addEventListener('input', () => setScrubUndo(null));

  const buildAndInspectOrr = (disposition: 'accept' | 'reject') => {
    if (!originalParsed || originalParsed.meta.messageType !== 'ORM') {
      flash('ORR builder needs an ORM original');
      return;
    }
    if (disposition === 'accept' && originalErrors.length) {
      // Same rule as the ACK builder: never accept a message that has errors.
      flash(`Can't accept an order with ${originalErrors.length === 1 ? 'an error' : `${originalErrors.length} errors`}. Use ORR reject, or fix the order first.`);
      return;
    }
    const msg = buildOrr(originalParsed, {
      disposition,
      note: disposition === 'reject' ? 'Order rejected (stub)' : undefined,
    });
    inspectGenerated(msg, disposition === 'accept' ? 'ORR accept stub' : 'ORR reject stub');
  };

  $('[data-hl7-build-orr-accept]', root)?.addEventListener('click', () => buildAndInspectOrr('accept'));
  $('[data-hl7-build-orr-reject]', root)?.addEventListener('click', () => buildAndInspectOrr('reject'));
  $('[data-hl7-build-oru]', root)?.addEventListener('click', () => {
    if (!originalParsed || !['ORM', 'ORU'].includes(originalParsed.meta.messageType)) {
      flash('ORU shell needs an ORM or ORU original');
      return;
    }
    const statusCode = (oruStatus?.value as OruResultStatus) || 'F';
    const msg = buildOruShell(originalParsed, { resultStatus: statusCode });
    inspectGenerated(msg, `ORU shell (${statusCode})`);
  });

  const runDiff = () => {
    if (!diffA || !diffB || !diffSummary || !diffResults) return;
    const result = diffHl7(diffA.value, diffB.value);
    if (!result) {
      diffSummary.hidden = false;
      diffSummary.innerHTML = '<p class="az-empty">Could not parse one or both messages.</p>';
      diffResults.hidden = true;
      diffResults.innerHTML = '';
      flash('Diff failed — check both pastes');
      return;
    }
    const { summary, metaHints, rows, replyChecks } = result;
    diffSummary.hidden = false;
    // When B answers A (or the other way round), lead with whether the reply matches.
    const checksHtml = replyChecks
      ? `<div class="az-reply-checks" role="list" aria-label="Reply check">
          <p class="az-section-label">Does the ACK answer the original?</p>
          ${replyChecks
            .map(
              (c) => `<div class="az-issue az-issue--${c.ok ? 'info' : 'error'}" role="listitem"><span class="az-issue-sev">${c.ok ? 'matches' : 'mismatch'}</span>${escapeHtml(c.label)} · ${escapeHtml(c.detail)}</div>`,
            )
            .join('')}
        </div>`
      : '';
    diffSummary.innerHTML = `
      ${checksHtml}
      <div class="az-diff-stats">
        <span>${summary.changed} changed</span>
        <span>${summary.onlyA} only in A</span>
        <span>${summary.onlyB} only in B</span>
        <span>${summary.same} unchanged (key fields)</span>
      </div>
      ${metaHints.map((h) => `<div class="az-issue az-issue--warning"><span class="az-issue-sev">diff</span>${escapeHtml(h)}</div>`).join('')}
    `;
    const interesting = rows.filter((r) => r.kind !== 'same').slice(0, 40);
    const sameWatch = rows.filter((r) => r.kind === 'same').slice(0, 8);
    const show = [...interesting, ...sameWatch];
    diffResults.hidden = false;
    const kindText = { changed: 'changed', 'only-a': 'only in A', 'only-b': 'only in B', same: 'unchanged' } as const;
    const table = show.length
      ? `<table class="az-diff-table">
          <thead><tr><th>HL7 tag</th><th>Change</th><th>Description</th><th>A</th><th>B</th></tr></thead>
          <tbody>
            ${show
              .map(
                (r) => `<tr class="hl7-diff-row az-diff-row--${r.kind}">
                  <td class="az-diff-col-tag"><code>${escapeHtml(r.key)}</code></td>
                  <td>${kindText[r.kind]}</td>
                  <td class="az-diff-col-desc">${escapeHtml(r.label)}</td>
                  <td title="${escapeHtml(r.a)}">${escapeHtml(r.a)}</td>
                  <td title="${escapeHtml(r.b)}">${escapeHtml(r.b)}</td>
                </tr>`,
              )
              .join('')}
          </tbody>
        </table>`
      : '<p class="az-empty">No field differences in the watched set.</p>';
    // Comparing an order with its ACK: the field-by-field diff is mostly noise, so fold it.
    diffResults.innerHTML = replyChecks
      ? `<details class="az-more"><summary>Field-by-field diff (${show.length} rows)</summary>${table}</details>`
      : table;
    flash(
      metaHints.length
        ? metaHints[0] || 'Diff complete'
        : `Diff: ${summary.changed} changed`,
    );
  };

  $('[data-hl7-diff-run]', root)?.addEventListener('click', runDiff);
  $('[data-hl7-diff-load-original]', root)?.addEventListener('click', () => {
    if (!diffA) return;
    diffA.value = formatEr7Display(originalRaw || input.value);
    flash('Loaded original into A');
  });
  $('[data-hl7-diff-load-response]', root)?.addEventListener('click', () => {
    if (!diffB) return;
    const src = respondRaw?.value || ackOut.value;
    if (!src) {
      flash('No response message yet — generate ACK or pick a related template first');
      return;
    }
    diffB.value = src;
    flash('Loaded response into B');
  });

  compareOpenBtns.forEach((btn) =>
    btn.addEventListener('click', () => {
      const opening = Boolean(compareOverlay?.hidden);
      if (opening) {
        closeConfig();
        setHelpOpen(false);
      }
      setCompareOpen(opening, { seed: opening });
    }),
  );
  $('[data-hl7-compare-close]', root)?.addEventListener('click', () => setCompareOpen(false));

  const saveCurrentSnippet = () => {
    const name = window.prompt(ui.snippetNamePrompt);
    if (!name) return;
    const saved = saveSnippet(name, input.value);
    if (!saved) {
      flash('Nothing to save');
      return;
    }
    refreshSnippetSelect();
    if (snippetSelect) snippetSelect.value = saved.id;
    flash(`${ui.saveSnippet}: ${saved.name}`);
  };

  $('[data-hl7-snippet-save]', root)?.addEventListener('click', saveCurrentSnippet);

  snippetSelect?.addEventListener('change', () => {
    const id = snippetSelect.value;
    if (!id) return;
    const snip = getSnippet(id);
    if (!snip) return;
    setOriginalFromRaw(snip.message, { syncInput: true });
    flash(`${ui.load}: ${snip.name}`);
  });

  $('[data-hl7-snippet-delete]', root)?.addEventListener('click', () => {
    const id = snippetSelect?.value;
    if (!id) {
      flash('Select a snippet first');
      return;
    }
    deleteSnippet(id);
    refreshSnippetSelect();
    flash(ui.deleteSnippet);
  });

  backBtn?.addEventListener('click', () => {
    if (!originalParsed) {
      setOriginalFromRaw(input.value);
      return;
    }
    showInspection(originalParsed, 'Original', true);
    flash(ui.backOriginal);
  });

  viewerRoot.querySelectorAll('[data-hl7-help-toggle]').forEach((btn) =>
    btn.addEventListener('click', () => {
      const opening = helpPanel?.hidden ?? true;
      if (opening) {
        closeConfig();
        setCompareOpen(false);
      }
      setHelpOpen(opening);
    }),
  );
  $('[data-hl7-help-close]', root)?.addEventListener('click', () => setHelpOpen(false));

  privacyOpenBtns.forEach((btn) => btn.addEventListener('click', () => {
    closeConfig();
    setHelpOpen(false);
    setCompareOpen(false);
    setPrivacyOpen(true);
  }));
  privacyCloseBtn?.addEventListener('click', () => setPrivacyOpen(false));
  $('[data-hl7-privacy-dismiss]', root)?.addEventListener('click', () => setPrivacyOpen(false));

  viewerRoot.querySelectorAll('[data-hl7-config-open]').forEach((el) => {
    el.addEventListener('click', openConfig);
  });
  viewerRoot.querySelectorAll('[data-hl7-config-close]').forEach((el) => {
    el.addEventListener('click', closeConfig);
  });

  document.addEventListener('keydown', (e) => {
    if (e.key !== 'Escape') return;
    if (!privacyOverlay?.hidden) {
      setPrivacyOpen(false);
      return;
    }
    if (helpPanel && !helpPanel.hidden) {
      setHelpOpen(false);
      return;
    }
    if (!compareOverlay?.hidden) {
      setCompareOpen(false);
      return;
    }
    if (document.body.classList.contains('az-config-open')) {
      closeConfig();
    }
  });

  ackCode?.addEventListener('change', () => {
    ackCodeTouched = true;
    refreshAck();
  });
  ackError?.addEventListener('input', () => {
    ackErrorTouched = true;
    refreshAck();
  });

  $('[data-hl7-copy-ack]', root)?.addEventListener('click', async () => {
    if (!ackOut.value) return;
    const ok = await copyText(ackOut.value.replace(/\n/g, '\r'));
    flash(ok ? 'ACK copied' : 'Copy failed');
  });

  $('[data-hl7-use-ack]', root)?.addEventListener('click', () => {
    if (!ackOut.value) return;
    inspectGenerated(ackOut.value, 'Generated ACK');
  });

  copyRespondBtn?.addEventListener('click', async () => {
    if (!respondRaw?.value) return;
    const ok = await copyText(respondRaw.value.replace(/\n/g, '\r'));
    flash(ok ? 'Response message copied' : 'Copy failed');
  });

  persistToggle?.addEventListener('change', () => {
    applyPersistPreference(Boolean(persistToggle.checked));
  });
  persistConfig?.addEventListener('change', () => {
    applyPersistPreference(Boolean(persistConfig.checked));
  });

  input.addEventListener('keydown', (e) => {
    if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') {
      e.preventDefault();
      setOriginalFromRaw(input.value);
    }
  });

  input.addEventListener('blur', () => {
    if (isPersistOptIn()) savePersistedMessage(input.value);
  });

  initThemePreference({
    onApplied: () => syncThemeChoice(),
  });
  initThemeChoice();
  setHelpOpen(false);
  setCompareOpen(false);
  refreshSnippetSelect();

  const optedIn = isPersistOptIn();
  syncPersistToggles(optedIn);
  const persisted = optedIn ? loadPersistedMessage() : null;
  const boot = persisted?.trim() ? persisted : HL7_SAMPLES[0]?.message || '';
  if (boot) {
    setOriginalFromRaw(boot, { syncInput: true, persist: false });
    if (persisted?.trim()) flash('Restored last message from this browser');
  }
}

declare global {
  interface Window {
    initHl7Workbench?: typeof initHl7Workbench;
  }
}

window.initHl7Workbench = initHl7Workbench;
