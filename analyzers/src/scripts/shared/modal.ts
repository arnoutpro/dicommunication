/**
 * Make a custom overlay behave like a modal dialog: everything outside it becomes
 * inert (no Tab or screen-reader escape), and focus goes back to whatever opened it.
 *
 * Returns a release function. Call it when the overlay closes; it only un-inerts the
 * elements it made inert, so a closed drawer stays inert.
 */
export function holdModal(dialog: HTMLElement, fallbackFocus?: () => HTMLElement | null): () => void {
  const opener = document.activeElement instanceof HTMLElement ? document.activeElement : null;
  const madeInert: HTMLElement[] = [];

  let node: HTMLElement = dialog;
  while (node.parentElement && node !== document.body) {
    for (const sibling of Array.from(node.parentElement.children)) {
      if (sibling !== node && sibling instanceof HTMLElement && !sibling.inert) {
        sibling.inert = true;
        madeInert.push(sibling);
      }
    }
    node = node.parentElement;
  }

  return () => {
    for (const el of madeInert) el.inert = false;
    // The opener may have gone away with its container (a closed drawer, say).
    const openerUsable = opener && opener.isConnected && !opener.closest('[inert], [hidden]');
    (openerUsable ? opener : fallbackFocus?.())?.focus();
  };
}
