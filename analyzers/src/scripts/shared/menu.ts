/**
 * Small <details> menus (e.g. Export): close on a choice, on Escape and on a click
 * outside, so an open menu never lingers over the table.
 */
export function wireDetailsMenus(scope: ParentNode): void {
  const menus = Array.from(scope.querySelectorAll<HTMLDetailsElement>('details.az-menu'));
  if (!menus.length) return;

  for (const menu of menus) {
    menu.querySelectorAll('.az-menu-list button').forEach((btn) => {
      btn.addEventListener('click', () => {
        menu.open = false;
      });
    });
    menu.addEventListener('keydown', (e) => {
      if (e.key !== 'Escape' || !menu.open) return;
      e.stopPropagation();
      menu.open = false;
      menu.querySelector<HTMLElement>('summary')?.focus();
    });
  }

  document.addEventListener('click', (e) => {
    for (const menu of menus) {
      if (menu.open && !menu.contains(e.target as Node)) menu.open = false;
    }
  });
}
