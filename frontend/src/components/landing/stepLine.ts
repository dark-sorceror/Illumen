// Which of the story's steps the reader is on, and where to scroll to read
// one, as pure arithmetic over where the steps and the figure are on screen
// (useActiveStep measures them). It imports nothing, so a test can run it.

/** The nav the figure pins under, in px. */
export const NAV = 68;

/** Beside the steps, the figure pins no nearer the window's top than this:
 * the nav and a gap under it. */
export const PIN_TOP = 88;

/** Where the figure pins over the steps (a phone), a step switches on when
 * its top reaches this far below the figure's bottom, as a share of the
 * screen's height. A fixed distance, so that when the figure grows, the line
 * moves exactly as far as the steps under it do, and the step chosen stays
 * chosen. */
export const UNDER = 0.18;

/** A step already reached stays reached this many px past its line, and one
 * not reached yet needs this many px more: rounding can't flip it. */
export const HYSTERESIS = 4;

/** Where a figure `figure` px tall pins beside the steps, from the window's
 * top: in the middle of the window under the nav, and never nearer the
 * window's top than PIN_TOP, which is where a window not much taller than
 * the figure pins it. StorySection.module.css's .stage top, as arithmetic. */
export function pinAt(vh: number, figure: number): number {
  return Math.max(PIN_TOP, NAV + (vh - NAV - figure) / 2);
}

/** The line across the screen a step's words have to reach. Beside the
 * figure (`pinnedBottom` null), the middle of the figure where it pins,
 * `figure` px tall. Over the steps, a fixed distance under the bottom of the
 * pinned figure, `pinnedBottom`. */
export function readingLine(vh: number, pinnedBottom: number | null, figure: number): number {
  if (pinnedBottom === null) return Math.min(vh, pinAt(vh, figure) + figure / 2);
  // This is a virtual trigger for the step placeholders, which can sit
  // below the viewport. Clamping it to the viewport would stop it moving
  // with a growing card and could make the active step oscillate.
  return Math.max(0, pinnedBottom) + UNDER * vh;
}

/** The step on screen, from 0: the last whose words have reached the line.
 * `tops` and `heights` are the steps' boxes on screen; `figure` is the
 * figure's height; `current` is the step chosen last, or null before the
 * first choice. Under a pinned figure a step's top counts; beside it, a
 * step's middle, so a step switches on as its middle reaches the figure's. */
export function pickStep(o: {
  tops: number[];
  heights: number[];
  vh: number;
  pinnedBottom: number | null;
  figure: number;
  current: number | null;
}): number {
  const line = readingLine(o.vh, o.pinnedBottom, o.figure);
  const byTop = o.pinnedBottom !== null;
  let n = 0;
  o.tops.forEach((top, i) => {
    const slack = o.current !== null && i <= o.current ? HYSTERESIS : -HYSTERESIS;
    if (top + (byTop ? 0 : o.heights[i] / 2) <= line + slack) n = i;
  });
  return n;
}

/** Where to scroll the page so one step is the one read: its words a
 * quarter of a step past the line, so a nudge back doesn't undo it, and
 * never above where the figure pins. The first step (`first`), read until
 * the second reaches the line, lands right where the figure pins, with all
 * of the figure in view however far down the window it pins. `top` and
 * `height` are the step's box on screen now, `scrollTop` the page's scroll
 * now, `storyTop` the story's top on screen now, `pinTop` how far down the
 * figure pins and `figure` its height. `pinnedBottom` is the bottom a figure
 * pinned over the steps will have once pinned (`pinTop` plus its height), or
 * null where it sits beside them. */
export function landAt(o: {
  top: number;
  height: number;
  vh: number;
  pinnedBottom: number | null;
  figure: number;
  storyTop: number;
  pinTop: number;
  scrollTop: number;
  first: boolean;
}): number {
  const pins = o.scrollTop + o.storyTop - o.pinTop;
  if (o.first) return Math.max(0, Math.round(pins));
  const line = readingLine(o.vh, o.pinnedBottom, o.figure);
  const at = o.top + (o.pinnedBottom === null ? o.height / 2 : 0);
  const y = o.scrollTop + at - (line - o.height / 4);
  return Math.max(0, Math.round(Math.max(y, pins)));
}
