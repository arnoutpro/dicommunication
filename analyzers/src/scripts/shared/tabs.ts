/**
 * Keyboard support for a WAI-ARIA tablist whose tabs already switch on click:
 * Left/Right move between tabs (wrapping), Home/End jump to the ends.
 * The caller keeps tabIndex roving (0 on the selected tab, -1 on the rest).
 */
export function wireTablistKeys(tabs: HTMLButtonElement[]): void {
  const n = tabs.length;
  tabs.forEach((tab, i) => {
    tab.addEventListener('keydown', (e) => {
      const next =
        e.key === 'ArrowRight' ? (i + 1) % n
        : e.key === 'ArrowLeft' ? (i - 1 + n) % n
        : e.key === 'Home' ? 0
        : e.key === 'End' ? n - 1
        : -1;
      if (next < 0) return;
      e.preventDefault();
      tabs[next]?.focus();
      tabs[next]?.click();
    });
  });
}
