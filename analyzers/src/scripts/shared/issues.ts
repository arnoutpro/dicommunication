/**
 * Keep the table in view: show every error plus three other issues, and fold the
 * rest behind a "Show N more" toggle (wired once with wireIssueToggle).
 */
export function renderCappedIssues(rows: string[], errorCount: number): string {
  const limit = errorCount + 3;
  if (rows.length <= limit + 1) return rows.join('');
  const rest = rows.slice(limit);
  return `${rows.slice(0, limit).join('')}<div class="az-issues-more" hidden>${rest.join('')}</div><button type="button" class="az-issues-toggle" aria-expanded="false">Show ${rest.length} more</button>`;
}

/** Handle the "Show N more" toggle; the list itself is re-rendered on every parse. */
export function wireIssueToggle(host: HTMLElement | null): void {
  host?.addEventListener('click', (e) => {
    const toggle = (e.target as HTMLElement).closest<HTMLButtonElement>('.az-issues-toggle');
    const more = host.querySelector<HTMLElement>('.az-issues-more');
    if (!toggle || !more) return;
    more.hidden = !more.hidden;
    toggle.setAttribute('aria-expanded', String(!more.hidden));
    toggle.textContent = more.hidden ? `Show ${more.childElementCount} more` : 'Show fewer';
  });
}
