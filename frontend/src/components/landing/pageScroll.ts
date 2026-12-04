/** Observe the page rather than nested demo scrollers; measure once a frame. */
export function observePageScroll(element: HTMLElement, measure: () => void) {
  const win = element.ownerDocument.defaultView;
  if (!win) return () => {};
  const source = element.closest<HTMLElement>("[data-scroller]") ?? win;
  let frame: number | null = null;
  const schedule = () => {
    if (frame !== null) return;
    frame = win.requestAnimationFrame(() => { frame = null; measure(); });
  };
  const scroll = (event: Event) => {
    if (event.target === source || (source === win && event.target === element.ownerDocument)) schedule();
  };
  source.addEventListener("scroll", scroll, { passive: true });
  win.addEventListener("resize", schedule);
  return () => {
    if (frame !== null) win.cancelAnimationFrame(frame);
    source.removeEventListener("scroll", scroll);
    win.removeEventListener("resize", schedule);
  };
}
