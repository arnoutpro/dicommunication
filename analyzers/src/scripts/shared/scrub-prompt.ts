import { ANALYZER_SHARED_COPY as copy } from '../../data/analyzer-shared-copy';

let pending: Promise<boolean> | null = null;

/**
 * Ask whether to scrub patient identification after a paste or upload. Resolves true for Yes,
 * false for No. Scrubbing is the default: the primary button has focus, and Escape (closing the
 * dialog without choosing) scrubs too. `fields` lists what was found. A second paste while the
 * question is open gets the same answer instead of stacking another dialog. `storage` is an
 * optional extra block saying where the pasted data is (not) kept, for tools that can vouch for it.
 */
export function askScrubOnPaste(fields: string[] = [], storage?: { title: string; body: string }): Promise<boolean> {
  if (pending) return pending;

  const dialog = document.createElement('dialog');
  dialog.className = 'az-scrub-prompt';
  dialog.setAttribute('aria-labelledby', 'az-scrub-prompt-title');
  dialog.setAttribute('aria-describedby', 'az-scrub-prompt-body');
  dialog.innerHTML = `
    <h2 class="az-scrub-prompt-title" id="az-scrub-prompt-title"></h2>
    <p class="az-scrub-prompt-body" id="az-scrub-prompt-body"></p>
    <ul class="az-scrub-prompt-fields" data-fields hidden></ul>
    <p class="az-scrub-prompt-note" data-note hidden></p>
    <div class="az-scrub-prompt-warning" role="note">
      <strong data-warning-title></strong>
      <span data-warning></span>
    </div>
    <div class="az-scrub-prompt-warning" role="note" data-storage hidden>
      <strong data-storage-title></strong>
      <span data-storage-body></span>
    </div>
    <div class="az-scrub-prompt-actions">
      <button type="button" class="az-action-btn" data-answer="no"></button>
      <button type="button" class="az-action-btn az-action-btn-primary" data-answer="yes"></button>
    </div>`;
  const text = (sel: string, value: string) => {
    dialog.querySelector(sel)!.textContent = value;
  };
  text('.az-scrub-prompt-title', copy.scrubPromptTitle);
  text('.az-scrub-prompt-body', copy.scrubPromptBody);
  text('[data-warning-title]', copy.scrubPromptWarningTitle);
  text('[data-warning]', copy.scrubPromptWarning);
  text('[data-answer="yes"]', copy.scrubPromptYes);
  text('[data-answer="no"]', copy.scrubPromptNo);
  if (storage) {
    text('[data-storage-title]', storage.title);
    text('[data-storage-body]', storage.body);
    dialog.querySelector<HTMLElement>('[data-storage]')!.hidden = false;
  }
  const note = dialog.querySelector<HTMLElement>('[data-note]')!;
  note.textContent = copy.scrubPromptNote;
  note.hidden = false;
  if (fields.length) {
    const list = dialog.querySelector<HTMLElement>('[data-fields]')!;
    for (const field of fields) {
      const li = document.createElement('li');
      li.textContent = field;
      list.append(li);
    }
    list.hidden = false;
  }

  const opener = document.activeElement instanceof HTMLElement ? document.activeElement : null;
  pending = new Promise<boolean>((resolve) => {
    let answer = false;
    dialog.addEventListener('click', (e) => {
      const btn = (e.target as HTMLElement).closest<HTMLElement>('[data-answer]');
      if (!btn) return;
      answer = btn.dataset.answer === 'yes';
      dialog.close();
    });
    // Escape fires `cancel` before `close`; it answers the same way the default option would.
    dialog.addEventListener('cancel', () => {
      answer = true;
    });
    dialog.addEventListener('close', () => {
      dialog.remove();
      pending = null;
      opener?.isConnected && opener.focus();
      resolve(answer);
    });
  });
  document.body.append(dialog);
  dialog.showModal();
  dialog.querySelector<HTMLElement>('[data-answer="yes"]')?.focus();
  return pending;
}
