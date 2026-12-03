import { FHIR_SAMPLES } from '../data/fhir/samples';
import type { FhirLang } from '../data/fhir/types';
import { getFhirUiCopy } from '../data/fhir/ui-copy';
import { extractHighlights, labelForPath, resourceTypeLabel } from './fhir/dictionary';
import { diffFhir } from './fhir/diff';
import { FHIR_HANDOFF_KEY, takeHandoff } from './shared/handoff';
import { flattenFhirPaths, visibleFlatRows, type FhirFlatRow } from './fhir/flatten';
import { resolveReferences, type RefResolution } from './fhir/references';
import { buildCsv, csvDelimiter, csvFilename, downloadCsv, downloadJson, jsonFilename } from './csv-download';
import { detectPastedFormat, importInspectText, type ImportErrorCode } from './inspect-import';
import { buildOperationOutcome, type OutcomeSeverity } from './fhir/outcome';
import {
  fhirJsonText,
  normalizeFhirPaste,
  parseFhir,
  prettyPrintFhir,
  type FhirParsedMessage,
  type FhirTreeNode,
} from './fhir/parser';
import {
  isPersistOptIn,
  loadPersistedMessage,
  savePersistedMessage,
  setPersistOptIn,
} from './fhir/persist';
import { buildRelatedTemplates } from './fhir/related';
import { FHIR_SCRUB_KEPT, scrubFhir } from './fhir/scrub';
import { deleteSnippet, getSnippet, listSnippets, saveSnippet } from './fhir/snippets';
import { validateFhir } from './fhir/validate';
import { holdModal } from './shared/modal';
import { askScrubOnPaste } from './shared/scrub-prompt';
import { renderCappedIssues, wireIssueToggle } from './shared/issues';
import { wireDetailsMenus } from './shared/menu';
import { wireTablistKeys } from './shared/tabs';
import { initThemeChoice, initThemePreference, syncThemeChoice } from './theme-preference';


function resolveLang(root: HTMLElement): FhirLang {
  const raw = root.dataset.fhirLang;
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

async function copyText(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
}

function nodeIsEmpty(node: FhirTreeNode): boolean {
  if (node.type === 'null') return true;
  if (node.type === 'value' && (!node.value || node.value === 'null')) return true;
  if (node.type === 'array' && node.value === 'Array(0)') return true;
  if (node.type === 'object' && node.value === '{0}') return true;
  return false;
}

function isLeafNode(node: FhirTreeNode): boolean {
  return node.type === 'value' || node.type === 'null' || !node.children?.length;
}

function renderLeafRow(node: FhirTreeNode): string {
  const label = labelForPath(node.path);
  return `
    <tr>
      <td class="az-col-tag"><code>${escapeHtml(node.path || node.key)}</code></td>
      <td class="az-col-desc">${escapeHtml(label || '—')}</td>
      <td class="az-col-value" title="${escapeHtml(node.value)}">${escapeHtml(node.value)}</td>
    </tr>`;
}

function renderLeafCard(node: FhirTreeNode): string {
  const label = labelForPath(node.path);
  return `
    <div class="az-leaf-row" role="listitem">
      <code class="az-leaf-path">${escapeHtml(node.path || node.key)}</code>
      <span class="az-leaf-desc">${escapeHtml(label || '—')}</span>
      <span class="az-leaf-value" title="${escapeHtml(node.value)}">${escapeHtml(node.value)}</span>
    </div>`;
}

function renderNode(node: FhirTreeNode, showEmpty: boolean, depth = 0): string {
  if (!showEmpty && nodeIsEmpty(node) && depth > 0) return '';

  if (isLeafNode(node)) {
    return renderLeafCard(node);
  }

  const label = labelForPath(node.path);
  const children = (node.children || []).filter((c) => showEmpty || !nodeIsEmpty(c) || depth === 0);
  const leaves = children.filter((c) => isLeafNode(c));
  const nested = children.filter((c) => !isLeafNode(c));

  const leafTable =
    leaves.length > 0
      ? `<div class="az-table-wrap">
          <table class="az-field-table">
            <thead>
              <tr>
                <th scope="col">Path</th>
                <th scope="col">Description</th>
                <th scope="col">Value</th>
              </tr>
            </thead>
            <tbody>
              ${leaves.map(renderLeafRow).join('')}
            </tbody>
          </table>
        </div>`
      : '';

  const nestedHtml =
    nested.length > 0
      ? `<div class="az-nested">${nested.map((c) => renderNode(c, showEmpty, depth + 1)).join('')}</div>`
      : '';

  return `
    <details class="az-seg-card" ${depth < 2 ? 'open' : ''} role="listitem">
      <summary>
        <span class="az-seg-id">${escapeHtml(node.key)}</span>
        <span class="az-seg-name">${escapeHtml(label || node.type)}</span>
        <span class="az-status-pill">${escapeHtml(node.value)}</span>
      </summary>
      <div class="az-seg-body">
        ${leafTable}
        ${nestedHtml}
      </div>
    </details>`;
}

function renderTree(parsed: FhirParsedMessage, host: HTMLElement, showEmpty: boolean, emptyLabel: string): void {
  if (!parsed.tree.length) {
    host.innerHTML = `<p class="az-empty">${escapeHtml(emptyLabel)}</p>`;
    return;
  }
  const parts = parsed.tree.map((n) => renderNode(n, showEmpty)).filter(Boolean);
  host.innerHTML = parts.join('') || `<p class="az-empty">${escapeHtml(emptyLabel)}</p>`;
}

function renderIssues(issues: ReturnType<typeof validateFhir>, host: HTMLElement): void {
  if (!issues.length) {
    host.hidden = true;
    host.innerHTML = '';
    return;
  }
  host.hidden = false;
  const rows = issues.map((issue) => {
      const cls =
        issue.severity === 'error'
          ? 'az-issue az-issue--error'
          : issue.severity === 'warning'
            ? 'az-issue az-issue--warning'
            : 'az-issue az-issue--info';
      const path = issue.path ? `<code>${escapeHtml(issue.path)}</code> · ` : '';
      // Say the severity in words too, so it doesn't rely on colour.
      return `<div class="${cls}"><span class="az-issue-sev">${issue.severity}</span>${path}${escapeHtml(issue.message)}</div>`;
    });
  host.innerHTML = renderCappedIssues(rows, issues.filter((i) => i.severity === 'error').length);
}

export function initFhirWorkbench(root: HTMLElement): void {
  // Dicommunication: where the HL7 analyzer lives (empty when it is not there).
  const hl7Url = root.dataset.hl7Url || '';
  const lang = resolveLang(root);
  const ui = getFhirUiCopy(lang);

  const viewerRoot = document.getElementById('fhir-viewer-root') ?? root;

  const input = $<HTMLTextAreaElement>('[data-fhir-input]', root);
  const statusEl = $('[data-fhir-status]', root);
  const summaryEl = $('[data-fhir-summary]', root);
  const treeHost = $('[data-fhir-tree]', root);
  const flatBody = $('[data-fhir-flat-body]', root);
  const flatFilter = $<HTMLInputElement>('[data-fhir-flat-filter]', root);
  const exportCsvBtn = $<HTMLButtonElement>('[data-fhir-export-csv]', root);
  const exportJsonBtn = $<HTMLButtonElement>('[data-fhir-export-json]', root);
  const importBtn = $<HTMLButtonElement>('[data-fhir-import]', root);
  const importFile = $<HTMLInputElement>('[data-fhir-import-file]', root);
  const overviewPanel = $('[data-fhir-inspect-overview]', root);
  const structurePanel = $('[data-fhir-inspect-structure]', root);
  const issuesHost = $('[data-fhir-issues]', root);
  const typeEl = $('[data-fhir-type]', root);
  const idEl = $('[data-fhir-id]', root);
  const updatedEl = $('[data-fhir-updated]', root);
  const samplesSelect = $<HTMLSelectElement>('[data-fhir-samples]', root);
  const snippetsSelect = $<HTMLSelectElement>('[data-fhir-snippets]', root);
  const showEmptyCb = $<HTMLInputElement>('[data-fhir-show-empty]', root);
  const persistCb = $<HTMLInputElement>('[data-fhir-persist]', root);
  const persistConfigCb = $<HTMLInputElement>('[data-fhir-persist-config]', root);
  const relatedHost = $('[data-fhir-related]', root);
  const respondRaw = $<HTMLTextAreaElement>('[data-fhir-respond-raw]', root);
  const respondLabel = $('[data-fhir-respond-label]', root);
  const copyRespondBtn = $<HTMLButtonElement>('[data-fhir-copy-respond]', root);
  const outcomeOut = $<HTMLTextAreaElement>('[data-fhir-outcome-out]', root);
  const backOriginalBtn = $<HTMLButtonElement>('[data-fhir-back-original]', root);
  const backBundleBtn = $<HTMLButtonElement>('[data-fhir-back-bundle]', root);
  const inspectingBanner = $('[data-fhir-inspecting-banner]', root);
  const inspectingLabel = $('[data-fhir-inspecting-label]', root);
  const highlightsHost = $('[data-fhir-highlights]', root);
  const topbarPanel = $('[data-fhir-topbar-panel]', root);
  const bundleBlock = $('[data-fhir-bundle]', root);
  const bundleList = $('[data-fhir-bundle-list]', root);

  let originalMessage = '';
  let bundleSourceMessage = '';
  let currentParsed: FhirParsedMessage | null = null;
  let flatRows: FhirFlatRow[] = [];
  let refNotes = new Map<string, RefResolution>();
  let inspectTab: 'overview' | 'structure' = 'overview';
  let inspectingRelated = false;
  let inspectingBundleEntry = false;
  let selectedBundleEntry = -1;
  let lastRespond = '';

  function setStatus(text: string): void {
    if (statusEl) statusEl.textContent = text;
  }

  function syncPersistUi(enabled: boolean): void {
    if (persistCb) persistCb.checked = enabled;
    if (persistConfigCb) persistConfigCb.checked = enabled;
  }

  function refreshSnippets(): void {
    if (!snippetsSelect) return;
    const items = listSnippets();
    snippetsSelect.innerHTML = `<option value="" disabled selected>${escapeHtml(ui.loadSnippet)}</option>`;
    for (const s of items) {
      const opt = document.createElement('option');
      opt.value = s.id;
      opt.textContent = s.name;
      snippetsSelect.appendChild(opt);
    }
  }

  function populateSamples(): void {
    if (!samplesSelect) return;
    samplesSelect.innerHTML = `<option value="" disabled selected>${escapeHtml(ui.loadSample)}</option>`;
    for (const s of FHIR_SAMPLES) {
      const opt = document.createElement('option');
      opt.value = s.id;
      opt.textContent = s.label;
      samplesSelect.appendChild(opt);
    }
  }

  function renderHighlights(json: unknown): void {
    if (!highlightsHost) return;
    const items = extractHighlights(json);
    if (!items.length) {
      highlightsHost.hidden = true;
      highlightsHost.innerHTML = '';
      return;
    }
    highlightsHost.hidden = false;
    highlightsHost.innerHTML = `
      <p class="az-section-label">${escapeHtml(ui.highlightsLabel)}</p>
      <div class="az-highlight-grid">
        ${items
          .map(
            (h) => `<div class="az-highlight-card">
              <span class="az-highlight-label">${escapeHtml(h.label)}</span>
              <span class="az-highlight-value" title="${escapeHtml(h.value)}">${escapeHtml(h.value)}</span>
            </div>`,
          )
          .join('')}
      </div>`;
  }

  function renderFlatList(): void {
    if (!flatBody) return;
    if (!flatRows.length) {
      flatBody.innerHTML = `<tr><td colspan="3" class="az-empty">${escapeHtml(ui.emptyTree)}</td></tr>`;
      if (exportCsvBtn) exportCsvBtn.disabled = true;
      return;
    }
    const filtered = visibleFlatRows(flatRows, flatFilter?.value || '', Boolean(showEmptyCb?.checked));
    if (!filtered.length) {
      flatBody.innerHTML = `<tr><td colspan="3" class="az-empty">${escapeHtml(ui.inspectFlatEmpty)}</td></tr>`;
      if (exportCsvBtn) exportCsvBtn.disabled = true;
      return;
    }
    if (exportCsvBtn) exportCsvBtn.disabled = false;
    flatBody.innerHTML = filtered
      .map((row) => {
        const kindClass = row.kind === 'reference' ? ' is-ref' : row.kind === 'empty' ? ' is-empty' : '';
        const ref = row.kind === 'reference' ? refNotes.get(row.path) : undefined;
        const refNote = ref
          ? `<span class="az-ref-note az-ref-note--${ref.kind}">${ref.kind === 'entry' || ref.kind === 'contained' ? '→ ' : ''}${escapeHtml(ref.note)}</span>`
          : '';
        return `<tr class="az-flat-row${kindClass}">
          <td class="az-col-tag"><code>${escapeHtml(row.path)}</code></td>
          <td class="az-col-desc">${escapeHtml(row.label || '—')}</td>
          <td class="az-col-value" title="${escapeHtml(row.value)}">${escapeHtml(row.value)}${refNote}</td>
        </tr>`;
      })
      .join('');
  }

  function setInspectTab(tab: 'overview' | 'structure'): void {
    inspectTab = tab;
    const isOverview = tab === 'overview';
    overviewPanel?.classList.toggle('hidden', !isOverview);
    structurePanel?.classList.toggle('hidden', isOverview);
    root.querySelectorAll<HTMLButtonElement>('[data-fhir-inspect-tab]').forEach((btn) => {
      const active = btn.dataset.fhirInspectTab === tab;
      btn.classList.toggle('is-active', active);
      btn.setAttribute('aria-selected', active ? 'true' : 'false');
      btn.tabIndex = active ? 0 : -1;
    });
    if (!isOverview && currentParsed && treeHost) {
      renderTree(currentParsed, treeHost, Boolean(showEmptyCb?.checked), ui.emptyTree);
    }
  }

  function renderBundleEntries(parsed: FhirParsedMessage): void {
    if (!bundleBlock || !bundleList) return;
    const entries = parsed.bundleEntries;
    if (parsed.summary.resourceType !== 'Bundle' || entries.length === 0) {
      bundleBlock.hidden = true;
      bundleList.innerHTML = '';
      return;
    }
    bundleBlock.hidden = false;
    bundleList.innerHTML = entries
      .map((e) => {
        const meta = [e.method, e.searchMode, e.fullUrl || e.id].filter(Boolean).join(' · ');
        const active = selectedBundleEntry === e.index ? ' is-active' : '';
        return `<button type="button" class="az-batch-item${active}" data-fhir-entry-index="${e.index}" title="${escapeHtml(meta)}">
          <span class="fhir-batch-id">${escapeHtml(e.resourceType)}</span>
          <span class="az-batch-preview">${escapeHtml(e.method ? `${e.method} · ${e.id}` : e.id)}</span>
        </button>`;
      })
      .join('');
  }

  function renderRelated(parsed: FhirParsedMessage): void {
    if (!relatedHost) return;
    const hasErrors = validateFhir(parsed).some((i) => i.severity === 'error');
    const templates = buildRelatedTemplates(parsed, { hasErrors });
    if (!templates.length) {
      relatedHost.innerHTML = `<p class="az-empty">${escapeHtml(ui.relatedEmpty)}</p>`;
      return;
    }
    relatedHost.innerHTML = templates
      .map(
        (t) => `
        <button type="button" class="az-related-card" data-fhir-related-id="${escapeHtml(t.id)}" data-role="${escapeHtml(t.role)}">
          <div class="az-related-top">
            <span class="az-related-title">${escapeHtml(t.label)}</span>
            <span class="az-status-pill">${escapeHtml(t.role)}</span>
          </div>
          <span class="az-related-desc">${escapeHtml(t.description)}</span>
        </button>`,
      )
      .join('');

    relatedHost.querySelectorAll<HTMLButtonElement>('[data-fhir-related-id]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const id = btn.dataset.fhirRelatedId;
        const tpl = templates.find((t) => t.id === id);
        if (!tpl) return;
        lastRespond = tpl.message;
        if (respondRaw) respondRaw.value = tpl.message;
        if (respondLabel) respondLabel.textContent = tpl.label;
        if (copyRespondBtn) copyRespondBtn.disabled = false;
      });
    });
  }

  function applyParsed(parsed: FhirParsedMessage, opts?: { related?: boolean; bundleEntry?: boolean }): void {
    currentParsed = parsed;
    inspectingRelated = Boolean(opts?.related);
    inspectingBundleEntry = Boolean(opts?.bundleEntry);
    if (exportJsonBtn) exportJsonBtn.disabled = !parsed.json || typeof parsed.json !== 'object';
    if (backOriginalBtn) backOriginalBtn.classList.toggle('hidden', !inspectingRelated);
    if (backBundleBtn) backBundleBtn.classList.toggle('hidden', !inspectingBundleEntry);
    if (inspectingBanner) {
      inspectingBanner.classList.toggle('hidden', !inspectingRelated && !inspectingBundleEntry);
    }
    if (inspectingLabel) {
      inspectingLabel.textContent = inspectingBundleEntry
        ? `Inspecting Bundle.entry — ${parsed.summary.resourceType}`
        : 'Inspecting related / outcome message';
    }

    flatRows = flattenFhirPaths(parsed.json);
    refNotes = resolveReferences(parsed.json).byPath;
    renderFlatList();
    if (inspectTab === 'structure' && treeHost) {
      renderTree(parsed, treeHost, Boolean(showEmptyCb?.checked), ui.emptyTree);
    }
    const validated = validateFhir(parsed);
    if (issuesHost) renderIssues(validated, issuesHost);
    renderHighlights(parsed.json);

    if (typeEl) typeEl.textContent = parsed.summary.resourceType;
    if (idEl) idEl.textContent = parsed.summary.id;
    if (updatedEl) updatedEl.textContent = parsed.summary.lastUpdated;

    const label = resourceTypeLabel(parsed.summary.resourceType);
    const bundleHint =
      parsed.summary.resourceType === 'Bundle' && parsed.summary.bundleType !== '—'
        ? ` · ${parsed.summary.bundleType} · ${parsed.summary.entryCount} ${parsed.summary.entryCount === 1 ? 'entry' : 'entries'}`
        : '';
    if (summaryEl) {
      summaryEl.textContent =
        parsed.summary.resourceType !== '—'
          ? `${parsed.summary.resourceType} — ${label}${bundleHint}`
          : ui.emptyTree;
      summaryEl.title = summaryEl.textContent;
    }

    // Show bundle chips from the outer Bundle when drilling into an entry
    if (inspectingBundleEntry && bundleSourceMessage) {
      const outer = parseFhir(bundleSourceMessage);
      renderBundleEntries(outer);
    } else {
      renderBundleEntries(parsed);
    }

    if (!inspectingRelated && !inspectingBundleEntry) renderRelated(parsed);

    // Same wording as HL7: what was read, and how many errors it has.
    const errors = validated.filter((i) => i.severity === 'error').length;
    const errorText = errors === 1 ? '1 error' : `${errors} errors`;
    const type = parsed.summary.resourceType !== '—' ? parsed.summary.resourceType : '';
    if (!parsed.json || !type) setStatus(`Couldn’t read this as FHIR · ${errors ? errorText : 'no resourceType'}`);
    else setStatus(`Parsed ${type}${parsed.fromXml ? ' (from XML)' : ''}${errors ? ` · ${errorText}` : ''}`);
  }

  /** Empty every Inspect / Respond view but leave the Message field alone. */
  function resetInspect(): void {
    bundleSourceMessage = '';
    currentParsed = null;
    inspectingRelated = false;
    inspectingBundleEntry = false;
    selectedBundleEntry = -1;
    flatRows = [];
    refNotes = new Map();
    if (flatFilter) flatFilter.value = '';
    renderFlatList();
    if (treeHost) treeHost.innerHTML = `<p class="az-empty">${escapeHtml(ui.emptyTree)}</p>`;
    if (issuesHost) {
      issuesHost.hidden = true;
      issuesHost.innerHTML = '';
    }
    if (highlightsHost) {
      highlightsHost.hidden = true;
      highlightsHost.innerHTML = '';
    }
    if (typeEl) typeEl.textContent = '—';
    if (idEl) idEl.textContent = '—';
    if (updatedEl) updatedEl.textContent = '—';
    if (summaryEl) summaryEl.textContent = ui.emptyTree;
    if (relatedHost) relatedHost.innerHTML = `<p class="az-empty">${escapeHtml(ui.relatedEmpty)}</p>`;
    if (respondRaw) respondRaw.value = '';
    if (outcomeOut) outcomeOut.value = '';
    if (bundleBlock) bundleBlock.hidden = true;
    if (backBundleBtn) backBundleBtn.classList.add('hidden');
    if (backOriginalBtn) backOriginalBtn.classList.add('hidden');
    if (inspectingBanner) inspectingBanner.classList.add('hidden');
    if (exportJsonBtn) exportJsonBtn.disabled = true;
    clearOutcome();
  }

  const outcomeGuard = $('[data-fhir-outcome-guard]', root);
  const copyOutcomeBtn = $<HTMLButtonElement>('[data-fhir-copy-outcome]', root);
  const useOutcomeBtn = $<HTMLButtonElement>('[data-fhir-use-outcome]', root);

  function setOutcomeGuard(text: string): void {
    if (outcomeGuard) {
      outcomeGuard.textContent = text;
      outcomeGuard.hidden = !text;
    }
  }

  const outcomeSeveritySel = $('[data-fhir-outcome-severity]', root) as HTMLSelectElement | null;
  const outcomeCodeSel = $('[data-fhir-outcome-code]', root) as HTMLSelectElement | null;
  const outcomeDiagInput = $('[data-fhir-outcome-diagnostics]', root) as HTMLInputElement | null;
  const outcomeExprInput = $('[data-fhir-outcome-expression]', root) as HTMLInputElement | null;
  const outcomeFor = $('[data-fhir-outcome-for]', root);
  const outcomeBlock = $('[data-fhir-outcome-block]', root);
  /** Once the user edits the builder, a re-parse no longer overwrites their choices. */
  let outcomeTouched = false;

  /** information means "informational"; error and fatal can't claim "not an error". */
  function syncOutcomeCodes(): void {
    if (!outcomeSeveritySel || !outcomeCodeSel) return;
    const severity = outcomeSeveritySel.value;
    for (const opt of Array.from(outcomeCodeSel.options)) {
      opt.disabled =
        severity === 'information'
          ? opt.value !== 'informational'
          : (severity === 'error' || severity === 'fatal') && opt.value === 'informational';
    }
    if (outcomeCodeSel.selectedOptions[0]?.disabled) {
      outcomeCodeSel.value = severity === 'information' ? 'informational' : 'processing';
    }
    if (outcomeDiagInput) {
      outcomeDiagInput.placeholder = severity === 'information' ? 'Resource accepted (stub)' : 'Describe what failed';
    }
  }

  /** IssueType that best fits one of this analyzer's own error messages. */
  function issueTypeFor(message: string): string {
    if (/is required/.test(message)) return 'required';
    if (/is not a valid .+ code/.test(message)) return 'code-invalid';
    if (/is not a valid FHIR (date|dateTime|instant)/.test(message)) return 'value';
    return 'invalid';
  }

  /** New original: suggest an error outcome naming the first problem, or an informational accept. */
  function defaultOutcomeFor(parsed: FhirParsedMessage): void {
    if (outcomeTouched || !outcomeSeveritySel || !outcomeCodeSel) return;
    const first = parsed.json ? validateFhir(parsed).find((i) => i.severity === 'error') : undefined;
    outcomeSeveritySel.value = first ? 'error' : 'information';
    syncOutcomeCodes();
    outcomeCodeSel.value = first ? issueTypeFor(first.message) : 'informational';
    if (outcomeDiagInput) outcomeDiagInput.value = first?.message ?? '';
    if (outcomeExprInput) outcomeExprInput.value = first?.path ?? '';
  }

  /**
   * Rebuild the OperationOutcome for the original paste, refusing outcomes that would
   * mislead the sender: none for invalid JSON, no "information" for a resource with errors.
   */
  function refreshOutcome(): void {
    if (!outcomeOut) return;
    const text = originalMessage.trim();
    let blocked = '';
    let out = '';
    if (text) {
      const original = parseFhir(text);
      const severity = (outcomeSeveritySel?.value as OutcomeSeverity) || 'information';
      const errors = original.json ? validateFhir(original).filter((i) => i.severity === 'error') : [];
      if (!original.json) {
        blocked = 'No outcome to build: the Message field isn’t valid FHIR JSON yet.';
      } else if (original.summary.resourceType === '—') {
        blocked = 'No outcome to build: the Message field has no resourceType, so it isn’t a FHIR resource yet.';
      } else if (severity === 'information' && errors.length) {
        const count = errors.length === 1 ? 'an error' : `${errors.length} errors`;
        blocked = `An information outcome tells the sender the resource was accepted, but it has ${count}. Use error or fatal.`;
      } else {
        out = buildOperationOutcome({
          severity,
          code: outcomeCodeSel?.value || 'informational',
          diagnostics:
            outcomeDiagInput?.value ||
            (severity === 'information' ? 'Resource accepted (stub)' : 'Resource rejected (stub)'),
          expression: outcomeExprInput?.value || '',
          // The form describes the first problem; every other error gets its own issue[] entry.
          extraIssues:
            severity === 'information'
              ? []
              : errors.slice(1).map((e) => ({
                  severity,
                  code: issueTypeFor(e.message),
                  diagnostics: e.message,
                  expression: e.path,
                })),
        });
      }
    }
    outcomeOut.value = out;
    outcomeBlock?.toggleAttribute('data-empty', !text);
    setOutcomeGuard(blocked);
    syncOutcomeButtons();
    if (outcomeFor) {
      const original = out ? parseFhir(text) : null;
      const s = original?.summary;
      let count = 0;
      try {
        count = (JSON.parse(out).issue as unknown[]).length;
      } catch {
        count = 0;
      }
      const issuesText = count > 1 ? ` · ${count} issues` : '';
      outcomeFor.textContent = s ? `Answers ${s.resourceType}${s.id && s.id !== '—' ? `/${s.id}` : ''}${issuesText}` : '';
      outcomeFor.hidden = !outcomeFor.textContent;
    }
  }

  function syncOutcomeButtons(): void {
    const empty = !outcomeOut?.value;
    if (copyOutcomeBtn) copyOutcomeBtn.disabled = empty;
    if (useOutcomeBtn) useOutcomeBtn.disabled = empty;
  }

  /** A new original makes an outcome built for the previous one misleading. */
  function clearOutcome(): void {
    if (outcomeOut) outcomeOut.value = '';
    outcomeBlock?.setAttribute('data-empty', '');
    setOutcomeGuard('');
    syncOutcomeButtons();
  }

  const scrubUndoBtn = $('[data-fhir-scrub-undo]', root);
  let preScrubValue: string | null = null;
  function setScrubUndo(value: string | null): void {
    preScrubValue = value;
    scrubUndoBtn?.classList.toggle('hidden', value === null);
  }

  /** Parse the Message field as-is: the paste is never rewritten (Format is the only thing that does). */
  function parseCurrent(fromInput = true): void {
    if (!input) return;
    let newOriginal = false;
    const raw = input.value;
    if (fromInput && !inspectingRelated && !inspectingBundleEntry) {
      newOriginal = raw !== originalMessage;
      originalMessage = raw;
      savePersistedMessage(raw);
    }
    if (detectPastedFormat(raw) === 'hl7') {
      // Not FHIR at all: one clear pointer to the right tool instead of a raw JSON error.
      currentParsed = null;
      inspectingRelated = false;
      inspectingBundleEntry = false;
      resetInspect();
      if (issuesHost) {
        issuesHost.hidden = false;
        issuesHost.innerHTML = `<div class="az-issue az-issue--warning">${escapeHtml(ui.wrongFormatHl7)}${
          hl7Url ? `<a class="az-issue-link" href="${escapeHtml(hl7Url)}">${escapeHtml(ui.openHl7Analyzer)} →</a>` : ''
        }</div>`;
      }
      setStatus(ui.wrongFormatHl7);
      return;
    }
    selectedBundleEntry = -1;
    inspectingBundleEntry = false;
    const parsed = parseFhir(raw);
    applyParsed(parsed, { related: inspectingRelated });
    if (fromInput && !inspectingRelated) {
      if (newOriginal) {
        // A different resource: forget edits to the previous outcome and drop the
        // related JSON built for it, so neither can be copied as a reply to this one.
        outcomeTouched = false;
        defaultOutcomeFor(parsed);
        lastRespond = '';
        if (respondRaw) respondRaw.value = '';
        if (respondLabel) respondLabel.textContent = ui.responseHint;
        if (copyRespondBtn) copyRespondBtn.disabled = true;
      }
      refreshOutcome();
    }
  }

  function inspectBundleEntry(index: number): void {
    if (!currentParsed && !bundleSourceMessage) return;
    const source = bundleSourceMessage || originalMessage || input?.value || '';
    const outer = parseFhir(source);
    const entry = outer.bundleEntries.find((e) => e.index === index);
    if (!entry) return;
    bundleSourceMessage = source;
    selectedBundleEntry = index;
    const message = prettyPrintFhir(entry.resource);
    lastRespond = message;
    if (respondRaw) respondRaw.value = message;
    if (respondLabel) respondLabel.textContent = `${entry.resourceType}/${entry.id} · entry[${index}]`;
    if (copyRespondBtn) copyRespondBtn.disabled = false;
    const parsed = parseFhir(message);
    applyParsed(parsed, { bundleEntry: true });
  }

  function backToBundle(): void {
    if (!input) return;
    const source = bundleSourceMessage || originalMessage;
    if (!source) return;
    input.value = source;
    inspectingBundleEntry = false;
    selectedBundleEntry = -1;
    bundleSourceMessage = '';
    parseCurrent(true);
  }

  /** Inspect a generated/related message. The Message field keeps the original paste. */
  function inspectRelatedMessage(message: string): void {
    selectedBundleEntry = -1;
    inspectingBundleEntry = false;
    const parsed = parseFhir(message);
    applyParsed(parsed, { related: true });
  }

  function backToOriginal(): void {
    if (!input) return;
    inspectingRelated = false;
    inspectingBundleEntry = false;
    selectedBundleEntry = -1;
    bundleSourceMessage = '';
    parseCurrent(true);
  }

  // Wire samples
  populateSamples();
  refreshSnippets();
  syncPersistUi(isPersistOptIn());

  $('[data-fhir-load-sample]', root)?.addEventListener('click', () => {
    const id = samplesSelect?.value;
    const sample = FHIR_SAMPLES.find((s) => s.id === id);
    if (!sample || !input) return;
    input.value = sample.message;
    inspectingRelated = false;
    inspectingBundleEntry = false;
    bundleSourceMessage = '';
    parseCurrent(true);
  });

  $('[data-fhir-parse]', root)?.addEventListener('click', () => {
    inspectingRelated = false;
    inspectingBundleEntry = false;
    bundleSourceMessage = '';
    parseCurrent(true);
  });

  $('[data-fhir-format]', root)?.addEventListener('click', () => {
    if (!input) return;
    const normalized = normalizeFhirPaste(input.value);
    if (!normalized) {
      setStatus('Nothing to format');
      return;
    }
    input.value = normalized.text;
    inspectingRelated = false;
    inspectingBundleEntry = false;
    bundleSourceMessage = '';
    parseCurrent(true);
    setStatus(normalized.fromXml ? 'Converted XML → JSON' : 'Formatted');
  });

  /** Scrub the Message field in place; false when there was nothing to scrub. */
  function scrubInput(): boolean {
    if (!input) return false;
    const before = input.value;
    const result = scrubFhir(before);
    if (!result.changed) {
      setStatus('Nothing to scrub');
      return false;
    }
    input.value = result.message;
    inspectingRelated = false;
    inspectingBundleEntry = false;
    bundleSourceMessage = '';
    parseCurrent(true);
    setScrubUndo(before);
    setStatus(`Scrubbed ${result.scrubbed.join(', ')}. Kept: ${FHIR_SCRUB_KEPT}. Review before sharing.`);
    return true;
  }
  $('[data-fhir-scrub]', root)?.addEventListener('click', () => void scrubInput());

  $('[data-fhir-scrub-undo]', root)?.addEventListener('click', () => {
    if (!input || preScrubValue === null) return;
    input.value = preScrubValue;
    setScrubUndo(null);
    inspectingRelated = false;
    inspectingBundleEntry = false;
    bundleSourceMessage = '';
    parseCurrent(true);
    setStatus(ui.scrubUndone);
  });
  // Typing after a scrub makes the saved original stale; don't offer to restore over new edits.
  input?.addEventListener('input', () => setScrubUndo(null));

  $('[data-fhir-clear]', root)?.addEventListener('click', () => {
    if (!input) return;
    input.value = '';
    originalMessage = '';
    resetInspect();
    // Like HL7: Clear also empties Compare, so an old paste doesn't linger there.
    const diffAEl = $<HTMLTextAreaElement>('[data-fhir-diff-a]', root);
    const diffBEl = $<HTMLTextAreaElement>('[data-fhir-diff-b]', root);
    if (diffAEl) diffAEl.value = '';
    if (diffBEl) diffBEl.value = '';
    for (const sel of ['[data-fhir-diff-summary]', '[data-fhir-diff-results]']) {
      const el = $(sel, root);
      if (el) {
        el.hidden = true;
        el.innerHTML = '';
      }
    }
    setStatus('');
    savePersistedMessage('');
  });

  input?.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
      e.preventDefault();
      inspectingRelated = false;
      inspectingBundleEntry = false;
      bundleSourceMessage = '';
      parseCurrent(true);
    }
  });

  // Auto-parse shortly after paste, once the visitor has said whether to scrub patient data.
  input?.addEventListener('paste', () => {
    window.setTimeout(async () => {
      if (!input?.value.trim()) return;
      // Only ask when the paste actually carries patient identification.
      const found = scrubFhir(input.value);
      if (found.changed && (await askScrubOnPaste(found.scrubbed.map((k) => k.charAt(0).toUpperCase() + k.slice(1)))) && scrubInput()) return;
      inspectingRelated = false;
      inspectingBundleEntry = false;
      bundleSourceMessage = '';
      parseCurrent(true);
    }, 0);
  });

  showEmptyCb?.addEventListener('change', () => {
    renderFlatList();
    if (inspectTab === 'structure' && currentParsed && treeHost) {
      renderTree(currentParsed, treeHost, Boolean(showEmptyCb.checked), ui.emptyTree);
    }
  });

  const inspectTabs = Array.from(root.querySelectorAll<HTMLButtonElement>('[data-fhir-inspect-tab]'));
  inspectTabs.forEach((btn) => {
    btn.tabIndex = btn.getAttribute('aria-selected') === 'true' ? 0 : -1;
    btn.addEventListener('click', () => {
      const tab = btn.dataset.fhirInspectTab;
      if (tab === 'overview' || tab === 'structure') setInspectTab(tab);
    });
  });
  wireTablistKeys(inspectTabs);
  wireDetailsMenus(root);
  wireIssueToggle(issuesHost);

  flatFilter?.addEventListener('input', () => renderFlatList());

  exportCsvBtn?.addEventListener('click', () => {
    const filtered = visibleFlatRows(flatRows, flatFilter?.value || '', Boolean(showEmptyCb?.checked));
    if (!currentParsed || !filtered.length) {
      setStatus(ui.exportCsvEmpty);
      return;
    }
    const delimiter = csvDelimiter(lang);
    const csv = buildCsv(
      ['Path', 'Meaning', 'Value'],
      filtered.map((row) => [row.path, row.label, row.value]),
      delimiter,
    );
    downloadCsv(csvFilename([currentParsed.summary.resourceType, currentParsed.summary.id], 'overview'), csv);
    setStatus('CSV downloaded');
  });

  exportJsonBtn?.addEventListener('click', () => {
    if (!currentParsed?.json || typeof currentParsed.json !== 'object') {
      setStatus(ui.exportCsvEmpty);
      return;
    }
    const filtered = visibleFlatRows(flatRows, flatFilter?.value || '', Boolean(showEmptyCb?.checked));
    downloadJson(jsonFilename([currentParsed.summary.resourceType, currentParsed.summary.id], 'inspect'), {
      kind: 'fhir-inspect',
      resource: currentParsed.json,
      rows: filtered.map((row) => ({
        Path: row.path,
        Meaning: row.label,
        Value: row.value,
      })),
    });
    setStatus('JSON downloaded');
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
    if (!file || !input) return;
    void file.text().then((text) => {
      let result = importInspectText(text, 'fhir');
      if (!result.ok && result.code === 'unrecognized') {
        const normalized = normalizeFhirPaste(text);
        if (normalized) {
          result = { ok: true, kind: 'json', message: normalized.text };
        }
      }
      if (!result.ok) {
        setStatus(importErrorText(result.code));
        return;
      }
      input.value = result.message;
      inspectingRelated = false;
      inspectingBundleEntry = false;
      bundleSourceMessage = '';
      parseCurrent(true);
      setStatus(result.kind === 'csv' ? ui.importOkCsv : result.kind === 'json' ? ui.importOkJson : ui.importOkRaw);
    });
  });

  setInspectTab('overview');

  backOriginalBtn?.addEventListener('click', backToOriginal);
  backBundleBtn?.addEventListener('click', backToBundle);

  function onPersistToggle(enabled: boolean): void {
    setPersistOptIn(enabled);
    syncPersistUi(enabled);
    if (enabled && input) savePersistedMessage(input.value);
  }
  persistCb?.addEventListener('change', () => onPersistToggle(Boolean(persistCb.checked)));
  persistConfigCb?.addEventListener('change', () => onPersistToggle(Boolean(persistConfigCb.checked)));

  $('[data-fhir-snippet-save]', root)?.addEventListener('click', () => {
    if (!input?.value.trim()) return;
    const name = window.prompt(ui.snippetNamePrompt);
    if (!name) return;
    saveSnippet(name, input.value);
    refreshSnippets();
    setStatus('Snippet saved');
  });

  snippetsSelect?.addEventListener('change', () => {
    const id = snippetsSelect.value;
    const snip = getSnippet(id);
    if (!snip || !input) return;
    input.value = snip.message;
    inspectingRelated = false;
    parseCurrent(true);
  });

  $('[data-fhir-snippet-delete]', root)?.addEventListener('click', () => {
    const id = snippetsSelect?.value;
    if (!id) return;
    deleteSnippet(id);
    refreshSnippets();
  });

  bundleList?.addEventListener('click', (e) => {
    const btn = (e.target as HTMLElement).closest<HTMLButtonElement>('[data-fhir-entry-index]');
    if (!btn) return;
    const idx = Number(btn.dataset.fhirEntryIndex);
    if (Number.isNaN(idx)) return;
    inspectBundleEntry(idx);
  });

  copyRespondBtn?.addEventListener('click', async () => {
    if (!respondRaw?.value) return;
    const ok = await copyText(respondRaw.value);
    setStatus(ok ? 'Copied' : 'Copy failed');
  });

  outcomeSeveritySel?.addEventListener('change', () => {
    outcomeTouched = true;
    syncOutcomeCodes();
    refreshOutcome();
  });
  [outcomeCodeSel, outcomeDiagInput, outcomeExprInput].forEach((el) =>
    el?.addEventListener(el instanceof HTMLSelectElement ? 'change' : 'input', () => {
      outcomeTouched = true;
      refreshOutcome();
    }),
  );

  $('[data-fhir-copy-outcome]', root)?.addEventListener('click', async () => {
    const text = outcomeOut?.value || '';
    if (!text) return;
    const ok = await copyText(text);
    setStatus(ok ? 'Copied' : 'Copy failed');
  });

  $('[data-fhir-use-outcome]', root)?.addEventListener('click', () => {
    const text = outcomeOut?.value || '';
    if (!text) return;
    inspectRelatedMessage(text);
  });

  // Compare overlay
  const compareOverlay = $('[data-fhir-compare]', root);
  const diffA = $<HTMLTextAreaElement>('[data-fhir-diff-a]', root);
  const diffB = $<HTMLTextAreaElement>('[data-fhir-diff-b]', root);
  const diffSummary = $('[data-fhir-diff-summary]', root);
  const diffResults = $('[data-fhir-diff-results]', root);

  /** Release functions for open modal overlays (restores inert state and focus). */
  const modalRelease = new Map<HTMLElement, () => void>();

  /** Show or hide an overlay as a real modal: background inert, focus returned on close. */
  function setModal(overlay: HTMLElement, open: boolean): void {
    const wasOpen = !overlay.hidden;
    if (open && !wasOpen) {
      modalRelease.set(overlay, holdModal(overlay, () => $('[data-fhir-config-open]', viewerRoot)));
    }
    overlay.hidden = !open;
    overlay.setAttribute('aria-hidden', open ? 'false' : 'true');
    if (!open && wasOpen) {
      modalRelease.get(overlay)?.();
      modalRelease.delete(overlay);
    }
  }

  function openCompare(open: boolean): void {
    if (!compareOverlay) return;
    const opening = open && compareOverlay.hidden;
    setModal(compareOverlay, open);
    viewerRoot
      .querySelectorAll('[data-fhir-compare-open]')
      .forEach((btn) => btn.setAttribute('aria-expanded', open ? 'true' : 'false'));
    if (opening) {
      // Same as HL7: start from the original and the latest reply, focus A for pasting.
      if (diffA && !diffA.value.trim()) {
        // Compare works on JSON; show an XML paste as the JSON the analyzer read.
        const original = originalMessage || input?.value || '';
        diffA.value = fhirJsonText(original) ?? original;
      }
      // The reply you built is what you want to check against the original.
      if (diffB && !diffB.value.trim()) diffB.value = outcomeOut?.value || lastRespond || '';
      window.setTimeout(() => diffA?.focus(), 0);
      // Both sides pre-filled: show the result straight away instead of an empty box.
      if (diffA?.value.trim() && diffB?.value.trim()) {
        window.setTimeout(() => $('[data-fhir-diff-run]', root)?.click(), 0);
      }
    }
  }

  viewerRoot.querySelectorAll('[data-fhir-compare-open]').forEach((btn) =>
    btn.addEventListener('click', () => {
      openConfig(false);
      openCompare(true);
    }),
  );
  $('[data-fhir-compare-close]', root)?.addEventListener('click', () => openCompare(false));

  $('[data-fhir-diff-load-original]', root)?.addEventListener('click', () => {
    if (diffA) diffA.value = originalMessage || input?.value || '';
  });
  $('[data-fhir-diff-load-response]', root)?.addEventListener('click', () => {
    if (diffB) diffB.value = lastRespond || respondRaw?.value || '';
  });
  $('[data-fhir-diff-run]', root)?.addEventListener('click', () => {
    // Read both sides the way the analyzer does (JSON, or FHIR XML converted to JSON).
    const a = fhirJsonText(diffA?.value || '');
    const b = fhirJsonText(diffB?.value || '');
    if (!a || !b) {
      if (diffSummary) {
        diffSummary.hidden = false;
        diffSummary.innerHTML = `<div class="az-issue az-issue--warning">Couldn’t read ${!a && !b ? 'A or B' : !a ? 'A' : 'B'} as FHIR JSON or XML. Check both pastes.</div>`;
      }
      if (diffResults) diffResults.hidden = true;
      setStatus('Compare needs two FHIR resources');
      return;
    }
    const result = diffFhir(a, b);
    if (diffSummary) {
      diffSummary.hidden = false;
      // Same wording as the HL7 Compare.
      diffSummary.innerHTML = `
        <div class="az-diff-stats">
          <span>${result.changed} changed</span>
          <span>${result.removed} only in A</span>
          <span>${result.added} only in B</span>
          <span>${result.same} unchanged</span>
        </div>`;
    }
    if (diffResults) {
      diffResults.hidden = false;
      if (!result.rows.length) {
        diffResults.innerHTML = `<p class="az-empty">No differences (or both empty / identical).</p>`;
      } else {
        diffResults.innerHTML = `
          <table class="az-field-table">
            <thead><tr><th>Path</th><th>Kind</th><th>A</th><th>B</th></tr></thead>
            <tbody>
              ${result.rows
                .slice(0, 200)
                .map(
                  (r) => `<tr class="az-diff-${r.kind}">
                    <td><code>${escapeHtml(r.path)}</code></td>
                    <td>${escapeHtml(r.kind)}</td>
                    <td title="${escapeHtml(r.a)}">${escapeHtml(r.a)}</td>
                    <td title="${escapeHtml(r.b)}">${escapeHtml(r.b)}</td>
                  </tr>`,
                )
                .join('')}
            </tbody>
          </table>`;
      }
    }
  });

  // Help panel
  const helpPanel = $('[data-fhir-help]', root);
  function openHelp(open: boolean): void {
    if (!helpPanel) return;
    helpPanel.hidden = !open;
    helpPanel.setAttribute('aria-hidden', open ? 'false' : 'true');
    viewerRoot
      .querySelectorAll('[data-fhir-help-toggle]')
      .forEach((btn) => btn.setAttribute('aria-expanded', open ? 'true' : 'false'));
  }
  viewerRoot.querySelectorAll('[data-fhir-help-toggle]').forEach((btn) =>
    btn.addEventListener('click', () => {
      const opening = Boolean(helpPanel?.hidden);
      if (opening) openConfig(false);
      openHelp(opening);
    }),
  );
  $('[data-fhir-help-close]', root)?.addEventListener('click', () => openHelp(false));

  const privacyOverlay = $('[data-fhir-privacy]', root);
  const privacyOpenBtns = Array.from(
    viewerRoot.querySelectorAll<HTMLButtonElement>('[data-fhir-privacy-open]'),
  );
  const privacyCloseBtn = $<HTMLButtonElement>('[data-fhir-privacy-close]', root);
  function openPrivacy(open: boolean): void {
    if (!privacyOverlay) return;
    if (open) {
      openConfig(false);
      openHelp(false);
      openCompare(false);
    }
    setModal(privacyOverlay, open);
    privacyOpenBtns.forEach((btn) => btn.setAttribute('aria-expanded', open ? 'true' : 'false'));
    if (open) window.setTimeout(() => privacyCloseBtn?.focus(), 0);
  }
  privacyOpenBtns.forEach((btn) =>
    btn.addEventListener('click', () => openPrivacy(true)),
  );
  privacyCloseBtn?.addEventListener('click', () => openPrivacy(false));
  $('[data-fhir-privacy-dismiss]', root)?.addEventListener('click', () => openPrivacy(false));
  document.addEventListener('keydown', (e) => {
    if (e.key !== 'Escape') return;
    if (!privacyOverlay?.hidden) {
      openPrivacy(false);
      return;
    }
    if (!compareOverlay?.hidden) {
      openCompare(false);
      return;
    }
    if (!helpPanel?.hidden) {
      openHelp(false);
      return;
    }
    if (document.body.classList.contains('az-config-open')) {
      openConfig(false);
    }
  });

  // Config drawer (shared wl-config classes)
  const configDrawer = document.getElementById('fhir-config-drawer');
  const configBackdrop = document.getElementById('fhir-config-backdrop');
  const configOpenBtn = $('[data-fhir-config-open]', viewerRoot);
  if (configDrawer) configDrawer.inert = true;
  function openConfig(open: boolean): void {
    const wasOpen = Boolean(configDrawer?.classList.contains('is-open'));
    configDrawer?.classList.toggle('is-open', open);
    configBackdrop?.classList.toggle('is-visible', open);
    configDrawer?.setAttribute('aria-hidden', open ? 'false' : 'true');
    configBackdrop?.setAttribute('aria-hidden', open ? 'false' : 'true');
    if (configDrawer) configDrawer.inert = !open;
    configOpenBtn?.setAttribute('aria-expanded', open ? 'true' : 'false');
    document.body.classList.toggle('az-config-open', open);
    if (open) {
      window.setTimeout(() => configDrawer?.querySelector<HTMLElement>('.wl-config-close')?.focus(), 0);
    } else if (wasOpen && configDrawer?.contains(document.activeElement)) {
      configOpenBtn?.focus();
    }
  }
  root.querySelectorAll('[data-fhir-config-open]').forEach((el) => {
    el.addEventListener('click', () => openConfig(true));
  });
  document.querySelectorAll('[data-fhir-config-close]').forEach((el) => {
    el.addEventListener('click', () => openConfig(false));
  });

  // Theme
  initThemePreference({
    onApplied: () => syncThemeChoice(),
  });
  initThemeChoice();

  // Topbar panel name on scroll focus — keep Inspect as default label
  if (topbarPanel) topbarPanel.textContent = ui.panelInspect;

  syncOutcomeButtons();

  // Restore persisted; a Bundle handed over from the HL7 analyzer wins.
  const handedOver = takeHandoff(FHIR_HANDOFF_KEY);
  const persisted = handedOver ?? loadPersistedMessage();
  if (persisted && input) {
    input.value = persisted;
    parseCurrent(true);
  }
}
