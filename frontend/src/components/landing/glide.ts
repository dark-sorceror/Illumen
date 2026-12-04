// Where an in-page link should land: just under the sticky nav, with a
// little air; the logo's "#top" goes to the very top.
export function glideY(targetTop: number | null, scrollY: number, navHeight: number, gap = 12): number {
  if (targetTop === null) return 0;
  return Math.max(0, Math.round(targetTop + scrollY - navHeight - gap));
}

/** Center a preview in the usable viewport. On a short window, keep its
 * title bar visible below the nav rather than cropping the top of it. */
export function demoGlideY(targetTop: number, scrollY: number, navHeight: number, viewportHeight: number, targetHeight: number): number {
  const inset = Math.max(12, (viewportHeight - navHeight - targetHeight) / 2);
  return Math.max(0, Math.round(targetTop + scrollY - navHeight - inset));
}

// The id a link points at on this page: "top" for "#" or "#top", the id for
// "#name", and null for anything that leaves the page.
export function inPageId(href: string | null): string | null {
  if (!href || !href.startsWith("#")) return null;
  const id = href.slice(1);
  return id === "" ? "top" : id;
}
