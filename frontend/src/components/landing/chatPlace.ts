// Where the reader is in the hero app's chat. When the chat's column changes
// width (the Context panel sliding in beside it, or the window resizing),
// its words rewrap and every message moves; this is what puts the reader
// back: at the end if they were at the end, else on the same message at the
// top of the view, as far into it as they were.

/** The scroller, in pixels: how far down it is, how tall its view is, and
 * how tall what it scrolls is. */
export type View = { top: number; height: number; full: number };

/** One message: where it starts in what the scroller scrolls, and how tall
 * it is. */
export type Block = { top: number; height: number };

/** At the end, or on the `index`th message: how far below the view's top it
 * starts (`below`), or what share of it is above the view's top (`into`). */
export type Place = { end: true } | { end: false; index: number; below: number; into: number };

/** This close to the end, in pixels, still counts as at the end. */
export const NEAR_END = 8;

/** Where the reader is: at the end, or on the first message that isn't
 * wholly above the view. A message with no height (one that isn't shown)
 * is never the one. */
export function placeOf(view: View, blocks: Block[]): Place {
  if (view.full - view.height - view.top <= NEAR_END) return { end: true };
  const index = blocks.findIndex((b) => b.height > 0 && b.top + b.height > view.top);
  if (index < 0) return { end: true };
  const b = blocks[index];
  return {
    end: false,
    index,
    below: Math.max(0, b.top - view.top),
    into: b.top < view.top ? (view.top - b.top) / b.height : 0,
  };
}

/** How far down to scroll to put the reader back at `place`, with the
 * scroller as it is now and `block`, the same message measured now. Null if
 * that message has gone, so the scroll is left as it is. */
export function scrollFor(place: Place, view: Omit<View, "top">, block: Block | null): number | null {
  const most = Math.max(0, view.full - view.height);
  if (place.end) return most;
  if (!block) return null;
  const top = block.top + place.into * block.height - place.below;
  return Math.min(most, Math.max(0, top));
}

/** Reader intent survives layout changes. In particular, measuring a newly
 * shorter viewport must not turn a previously pinned end into a mid-chat anchor. */
export class ChatScroll {
  place: Place | null = { end: true };
  followingEnd = true;
  userAway = false;
  private moving: "end" | "anchor" | null = null;

  toEnd() {
    this.place = { end: true };
    this.followingEnd = true;
    this.userAway = false;
    this.moving = "end";
  }

  elsewhere(automatic = false) {
    this.place = null;
    this.followingEnd = false;
    if (!automatic) this.userAway = true;
    this.moving = "anchor";
  }

  userInput() {
    this.place = null;
    this.followingEnd = false;
    this.userAway = true;
    this.moving = null;
  }

  observe(view: View, blocks: Block[]) {
    const actual = placeOf(view, blocks);
    // A scripted trip to the summary starts near the bottom too. Do not
    // mistake its first frames for settling there or for a user scroll.
    if (this.moving === "anchor") {
      this.place = actual;
      this.followingEnd = false;
      return;
    }
    // Smooth programmatic scrolling produces intermediate positions. They
    // are not evidence that the reader chose to leave the newest message.
    if (this.moving === "end" && !this.userAway && !actual.end) return;
    if (this.followingEnd && !actual.end && this.moving === null) this.userAway = true;
    this.place = actual;
    this.followingEnd = actual.end;
    if (actual.end) {
      this.userAway = false;
      this.moving = null;
    }
  }

  resize(view: Omit<View, "top">, anchor: Block | null): number | null {
    if (this.followingEnd) return scrollFor({ end: true }, view, null);
    if (this.moving === "anchor" && this.place?.end) return null;
    return this.place ? scrollFor(this.place, view, anchor) : null;
  }

  canFollow() { return !this.userAway; }
}
