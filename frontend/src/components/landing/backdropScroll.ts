/** Layout coordinates exclude CSS translates, including the copy's own. */
function layoutTopWithin(element: HTMLElement, ancestor: HTMLElement): number | null {
  let top = 0;
  let current: HTMLElement | null = element;
  while (current && current !== ancestor) {
    top += current.offsetTop;
    current = current.offsetParent as HTMLElement | null;
  }
  return current === ancestor ? top : null;
}

/** Measure placement on layout changes. The sticky stage supplies all scrolling. */
export function observeStoryBackdrop(backdrop: HTMLElement, section: HTMLElement) {
  const win = section.ownerDocument.defaultView;
  const stage = section.querySelector<HTMLElement>("[data-story-stage]");
  if (!win || !stage) return () => {};
  const scroller = section.closest<HTMLElement>("[data-scroller]");
  const nav = scroller?.querySelector<HTMLElement>("header");
  const openingTitle = section.querySelector<HTMLElement>("#how-it-works-title");
  const stepTitle = section.querySelector<HTMLElement>("[data-story-step-title]");
  const copy = section.querySelector<HTMLElement>("[data-story-copy]");
  let previousTop: number | undefined;
  let previousLeft: number | undefined;
  let previousCopyShift: number | undefined;
  const measure = () => {
    const style = win.getComputedStyle(stage);
    const sticky = style.position === "sticky";
    // offsetTop ignores the applied translate, so this cannot feed back
    // into its own measurement. The card and scroll runway retain their size.
    const stepTop = stepTitle ? layoutTopWithin(stepTitle, stage) : null;
    const copyShift = sticky && openingTitle && stepTop !== null
      ? (parseFloat(style.getPropertyValue("--story-intro-drop")) || 0) + openingTitle.offsetTop - stepTop
      : 0;
    if (copyShift !== previousCopyShift) {
      previousCopyShift = copyShift;
      section.style.setProperty("--story-copy-shift", `${copyShift}px`);
    }
    const stageBox = stage.getBoundingClientRect();
    const rootTop = scroller?.getBoundingClientRect().top ?? 0;
    const pinTop = rootTop + (parseFloat(style.top) || 0);
    const fieldTop = nav?.getBoundingClientRect().bottom ?? win.innerHeight - backdrop.offsetHeight;
    const top = sticky ? fieldTop - pinTop : 0;
    const left = -stageBox.left;
    if (top !== previousTop) {
      previousTop = top;
      backdrop.style.setProperty("--backdrop-top", `${top}px`);
    }
    if (left !== previousLeft) {
      previousLeft = left;
      backdrop.style.setProperty("--backdrop-left", `${left}px`);
    }
  };
  measure();
  win.addEventListener("resize", measure);
  const resize = typeof win.ResizeObserver === "undefined" ? null : new win.ResizeObserver(measure);
  resize?.observe(stage);
  if (copy) resize?.observe(copy);
  return () => {
    win.removeEventListener("resize", measure);
    resize?.disconnect();
  };
}
