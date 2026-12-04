import { type Block, ChatScroll, NEAR_END } from "./chatPlace";
import { createChatGlide } from "./chatGlide";

/** Browser wiring for the chat. Layout scroll events are not reader input. */
export function connectChatViewport(scroller: HTMLElement, position = new ChatScroll()) {
  const win = scroller.ownerDocument.defaultView;
  const col = scroller.firstElementChild;
  if (!win || !col) return null;
  let anchor: Element | null = null;
  let setTo: number | null = null;
  let layoutFrame: number | null = null;
  let readerInput = false;
  let scrollbarDrag = false;
  const visible = () => scroller.clientWidth > 0 && scroller.clientHeight > 0;
  const view = () => ({ top: scroller.scrollTop, height: scroller.clientHeight, full: scroller.scrollHeight });
  const geometry = () => `${scroller.clientWidth}:${scroller.clientHeight}:${scroller.scrollHeight}`;
  let measured = geometry();
  const origin = () => scroller.getBoundingClientRect().top + scroller.clientTop - scroller.scrollTop;
  const blockOf = (el: Element, from: number): Block => {
    const box = el.getBoundingClientRect();
    return { top: box.top - from, height: box.height };
  };
  const remember = () => {
    const from = origin();
    const messages = [...col.children];
    position.observe(view(), messages.map(el => blockOf(el, from)));
    anchor = position.place && !position.place.end ? messages[position.place.index] : null;
    measured = geometry();
  };
  const write = (top: number) => { scroller.scrollTop = top; setTo = scroller.scrollTop; };
  const glide = createChatGlide({
    top: () => scroller.scrollTop,
    max: () => Math.max(0, scroller.scrollHeight - scroller.clientHeight),
    write, visible,
    reduced: () => win.matchMedia("(prefers-reduced-motion: reduce)").matches,
    now: () => win.performance.now(),
    // Window methods must retain their receiver (Safari enforces this).
    frame: callback => win.requestAnimationFrame(callback),
    cancel: id => win.cancelAnimationFrame(id),
    settled: () => { if (visible()) remember(); },
  });
  const end = () => {
    readerInput = false;
    glide.to(() => scroller.scrollHeight - scroller.clientHeight);
  };
  const layout = () => {
    layoutFrame = null;
    if (!visible()) { glide.stop(); return; }
    measured = geometry();
    if (position.followingEnd) { end(); return; }
    if (glide.running()) return;
    const block = anchor?.isConnected ? blockOf(anchor, origin()) : null;
    const top = position.resize(view(), block);
    if (top !== null && Math.abs(top - scroller.scrollTop) >= 0.5) write(top);
  };
  const scheduleLayout = () => {
    if (layoutFrame === null) layoutFrame = win.requestAnimationFrame(layout);
  };
  // Never write layout from inside ResizeObserver delivery. Coalesce changes
  // from the composer, transcript and drawer into the next animation frame.
  const observer = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(scheduleLayout);
  const onScroll = () => {
    if (!visible()) return;
    // Input precedes the browser's actual scroll. Capture its resulting
    // position before classifying any layout-driven events.
    if (readerInput || scrollbarDrag) {
      readerInput = false;
      setTo = null;
      remember();
      return;
    }
    // Browsers also emit scroll when content shrinks and clamps scrollTop.
    // That must not cancel end following or a running visit to the summary.
    if (geometry() !== measured) { scheduleLayout(); return; }
    if (glide.running()) return;
    const own = setTo !== null && Math.abs(scroller.scrollTop - setTo) < 1;
    setTo = null;
    if (!own) {
      // A late browser adjustment is not a decision to stop following.
      if (position.followingEnd) scheduleLayout();
      else remember();
    }
  };
  const readBack = () => {
    glide.stop(); setTo = null;
    readerInput = true;
    position.userInput();
    remember();
  };
  const atEnd = () => scroller.scrollHeight - scroller.clientHeight - scroller.scrollTop <= NEAR_END;
  const onWheel = (event: WheelEvent) => { if (event.deltaY < 0 || (!position.followingEnd && !atEnd())) readBack(); };
  let touchY: number | null = null;
  const onTouchStart = (event: TouchEvent) => { touchY = event.touches[0]?.clientY ?? null; };
  const onTouch = (event: TouchEvent) => {
    const y = event.touches[0]?.clientY ?? null;
    if ((y !== null && (touchY === null || y > touchY)) || (!position.followingEnd && !atEnd())) readBack();
    touchY = y;
  };
  const onKey = (event: KeyboardEvent) => {
    const key = ["ArrowUp", "ArrowDown", "PageUp", "PageDown", "Home", "End", " "].includes(event.key);
    const up = ["ArrowUp", "PageUp", "Home"].includes(event.key) || (event.key === " " && event.shiftKey);
    if (key && (up || (!position.followingEnd && !atEnd()))) readBack();
  };
  const onPointer = (event: PointerEvent) => {
    if (event.pointerType === "mouse" && event.clientX >= scroller.getBoundingClientRect().right - 12) {
      scrollbarDrag = true;
      readBack();
    }
  };
  const onPointerUp = () => { scrollbarDrag = false; };
  const onMotionEnd = () => { if (geometry() !== measured) scheduleLayout(); };
  observer?.observe(scroller);
  observer?.observe(col);
  scroller.addEventListener("scroll", onScroll, { passive: true });
  scroller.addEventListener("wheel", onWheel, { passive: true });
  scroller.addEventListener("touchstart", onTouchStart, { passive: true });
  scroller.addEventListener("touchmove", onTouch, { passive: true });
  scroller.addEventListener("keydown", onKey);
  scroller.addEventListener("pointerdown", onPointer);
  win.addEventListener("pointerup", onPointerUp);
  win.addEventListener("pointercancel", onPointerUp);
  col.addEventListener("animationend", onMotionEnd);
  col.addEventListener("transitionend", onMotionEnd);
  win.addEventListener("resize", scheduleLayout);
  return {
    toEnd() { position.toEnd(); end(); },
    toElement(el: HTMLElement, gap: number, automatic = false) {
      position.elsewhere(automatic);
      glide.to(() => el.isConnected ? blockOf(el, origin()).top - gap : scroller.scrollTop);
    },
    dispose() {
      glide.stop();
      if (layoutFrame !== null) win.cancelAnimationFrame(layoutFrame);
      observer?.disconnect();
      win.removeEventListener("resize", scheduleLayout);
      win.removeEventListener("pointerup", onPointerUp);
      win.removeEventListener("pointercancel", onPointerUp);
      col.removeEventListener("animationend", onMotionEnd);
      col.removeEventListener("transitionend", onMotionEnd);
      scroller.removeEventListener("scroll", onScroll);
      scroller.removeEventListener("wheel", onWheel);
      scroller.removeEventListener("touchstart", onTouchStart);
      scroller.removeEventListener("touchmove", onTouch);
      scroller.removeEventListener("keydown", onKey);
      scroller.removeEventListener("pointerdown", onPointer);
    },
  };
}
