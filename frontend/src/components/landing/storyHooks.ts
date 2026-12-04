"use client";

import { type RefObject, useLayoutEffect, useState } from "react";
import { reducedMotion } from "./motion";

/** A line drawn on the card, in its own px: the path, and the dot it ends
 * on. */
export type Wire = { d: string; x: number; y: number };

const round = (n: number) => Math.round(n * 10) / 10;

/** The line from the answer's quoted words (`from`) up to the same words
 * in the card (`to`): it leaves the top of one and lands, in an S, on the
 * bottom of the other, with a dot. Each end keeps to the part of its words
 * that shows, where a narrow card cuts them short. Measured on the card
 * once `on`, after `wait` ms (rows may still be folding into place), at
 * once with reduced motion, and again as the card changes size. */
export function useQuoteWire(
  card: RefObject<HTMLElement | null>,
  from: RefObject<HTMLElement | null>,
  to: RefObject<HTMLElement | null>,
  on: boolean,
  wait: number,
): Wire | null {
  const [wire, setWire] = useState<Wire | null>(null);

  useLayoutEffect(() => {
    if (!on) {
      setWire(null);
      return;
    }
    let ready = false;
    const measure = () => {
      ready = true;
      const c = card.current?.getBoundingClientRect();
      const a = from.current;
      const b = to.current;
      if (!c || !a || !b) {
        setWire(null);
        return;
      }
      const end = (el: HTMLElement) => {
        const box = el.getBoundingClientRect();
        const room = el.parentElement?.getBoundingClientRect() ?? box;
        const left = Math.max(box.left, room.left);
        const right = Math.min(box.right, room.right - 6);
        return { x: (left + Math.max(left, right)) / 2 - c.left, top: box.top - c.top, bottom: box.bottom - c.top };
      };
      const s = end(a);
      const e = end(b);
      const sy = round(s.top - 3);
      const ey = round(e.bottom + 2);
      const mid = round((sy + ey) / 2);
      const sx = round(s.x);
      const ex = round(e.x);
      setWire({ d: `M ${sx} ${sy} C ${sx} ${mid}, ${ex} ${mid}, ${ex} ${ey}`, x: ex, y: ey });
    };
    const later = wait > 0 && !reducedMotion();
    const timer = later ? window.setTimeout(measure, wait) : 0;
    if (!later) measure();
    const el = card.current;
    // A ResizeObserver reports the card's size the moment it starts
    // watching: that first report waits for the measure above.
    const watch =
      el && typeof ResizeObserver !== "undefined" ? new ResizeObserver(() => ready && measure()) : null;
    if (el) watch?.observe(el);
    return () => {
      window.clearTimeout(timer);
      watch?.disconnect();
    };
  }, [card, from, to, on, wait]);

  return wire;
}
