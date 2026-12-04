import { type RefObject, useEffect } from "react";
import { type Block, type Mark, opaque, type Piece, selectionBlocks } from "./cellSelection";
import styles from "./TerminalDrawing.module.css";

// Text selected in the terminal drawing shows as a terminal shows it: whole
// cells in one solid block, each cell's colours swapped (cellSelection.ts
// works out the rectangles). The rectangles are drawn under the text, each
// in its text's colour, and the sheet's ::selection rule turns the selected
// letters black and takes the browser's own highlight away. The real text
// stays selected, so copying copies it.
//
// The root's `data-cells` says what the sheet needs to know: set once this
// runs, "drawn" while rectangles show (the prompt's field then leaves its
// own highlight to them), and "field" when they cover the prompt's field,
// whose letters, caret and rules turn black too. A drawing the selection
// wholly covers (the banner's mascot) gets `data-inverted` and turns black.
//
// Each layer (`.tSel`) sits in the box whose lines it draws (the log, the
// rest of the transcript, the plugin's note while it floats, the pane), so
// it scrolls and clips with that box, and that box's lines run across its
// content box. It draws a frame after the selection, the text or a size
// changes, and the text and size watchers only ask while something shows.

/** Where a text's lines are drawn, or null for text that isn't seen. */
type Place = { layer: HTMLElement } | null;

const LAYER = `.${styles.tSel}`;

/** Draws the selection in the terminal whose root is `rootRef`. `probeRef`
 * is an element a hundred columns wide in the terminal's font. */
export function useCellSelection(
  rootRef: RefObject<HTMLElement | null>,
  probeRef: RefObject<HTMLElement | null>,
) {
  useEffect(() => {
    const mounted = rootRef.current;
    if (!mounted) return;
    const root: HTMLElement = mounted;
    let frame = 0;
    let drawn = false;

    const layers = () => [...root.querySelectorAll<HTMLElement>(LAYER)];

    /** Says on the root whether rectangles show and cover the prompt's
     * field, and marks the drawings they invert; each only when it changes. */
    function say(now: boolean, field = false, inverted: ReadonlySet<Element> = new Set()) {
      drawn = now;
      const state = [now && "drawn", field && "field"].filter(Boolean).join(" ");
      if (root.getAttribute("data-cells") !== state) root.setAttribute("data-cells", state);
      for (const el of root.querySelectorAll("[data-inverted]")) if (!inverted.has(el)) el.removeAttribute("data-inverted");
      for (const el of inverted) if (!el.hasAttribute("data-inverted")) el.setAttribute("data-inverted", "");
    }

    function clear() {
      for (const layer of layers()) layer.replaceChildren();
      say(false);
    }

    /** The layer that draws the lines of what's in `el`: the nearest box
     * with a layer of its own that is positioned (laid flat in a narrow
     * transcript, the note's lines are the transcript's). Text that can't be
     * selected, or is clipped to nothing for a screen reader, has none. */
    function placeOf(el: Element, seen: Map<Element, Place>): Place {
      const known = seen.get(el);
      if (known !== undefined) return known;
      let place: Place = null;
      const up = el.parentElement;
      if (el !== root && up) {
        const cs = getComputedStyle(el);
        const unseen =
          (cs.userSelect || cs.webkitUserSelect) === "none" ||
          (cs.overflow === "hidden" && el.clientWidth <= 1 && el.clientHeight <= 1);
        const own = unseen ? null : el.querySelector<HTMLElement>(`:scope > ${LAYER}`);
        if (own && cs.position !== "static") place = { layer: own };
        else if (!unseen) place = placeOf(up, seen);
      }
      seen.set(el, place);
      return place;
    }

    function draw() {
      frame = 0;
      const sel = document.getSelection();
      const ranges: Range[] = [];
      for (let i = 0; sel && !sel.isCollapsed && i < sel.rangeCount; i++) {
        const r = sel.getRangeAt(i);
        if (!r.collapsed && r.intersectsNode(root)) ranges.push(r);
      }
      if (!ranges.length) {
        if (drawn) clear();
        return;
      }

      // One column's width per px of font size, from the hundred columns.
      const probe = probeRef.current;
      const hundred = probe?.getBoundingClientRect().width ?? 0;
      const perPx = probe && hundred > 0 ? hundred / 100 / parseFloat(getComputedStyle(probe).fontSize) : 0.6;

      const seen = new Map<Element, Place>();
      const origins = new Map<HTMLElement, DOMRect>();
      const origin = (layer: HTMLElement) => {
        let at = origins.get(layer);
        if (!at) origins.set(layer, (at = layer.getBoundingClientRect()));
        return at;
      };
      const pieces = new Map<HTMLElement, Piece[]>();
      let first: HTMLElement | null = null;
      let last: HTMLElement | null = null;

      const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
      for (let node = walk.nextNode(); node; node = walk.nextNode()) {
        const text = node;
        const el = text.parentElement;
        const r = el ? ranges.find((x) => x.intersectsNode(text)) : undefined;
        const place = el && r ? placeOf(el, seen) : null;
        if (!el || !r || !place) continue;
        // Just the selected part of this text.
        const part = document.createRange();
        part.selectNodeContents(text);
        if (r.compareBoundaryPoints(Range.START_TO_START, part) > 0) part.setStart(r.startContainer, r.startOffset);
        if (r.compareBoundaryPoints(Range.END_TO_END, part) < 0) part.setEnd(r.endContainer, r.endOffset);
        if (part.collapsed) continue;
        const at = origin(place.layer);
        const cs = getComputedStyle(el);
        const size = parseFloat(cs.fontSize);
        const color = opaque(cs.color);
        const mine = pieces.get(place.layer) ?? [];
        pieces.set(place.layer, mine);
        for (const box of part.getClientRects()) {
          if (box.width < 0.5 || box.height <= 0) continue;
          mine.push({
            left: box.left - at.left,
            right: box.right - at.left,
            top: box.top - at.top,
            bottom: box.bottom - at.top,
            color,
            cell: size * perPx,
            line: parseFloat(cs.lineHeight) || box.height,
          });
          first ??= place.layer;
          last = place.layer;
        }
      }

      // The first and last lines are partial only where the selection
      // itself starts or ends, inside the terminal.
      const starts = root.contains(ranges[0].startContainer);
      const ends = root.contains(ranges[ranges.length - 1].endContainer);
      const ink = opaque(getComputedStyle(root).color);
      // The middle of each field shown, to tell whether the cells cover it.
      const fields = [...root.querySelectorAll("input")]
        .map((f) => f.getBoundingClientRect())
        .filter((f) => f.width > 0)
        .map((f) => [(f.left + f.right) / 2, (f.top + f.bottom) / 2]);
      let any = false;
      let field = false;
      const inverted = new Set<Element>();
      for (const layer of layers()) {
        const mine = pieces.get(layer);
        const region = layer.parentElement;
        if (!mine?.length || !region) {
          paint(layer, []);
          continue;
        }
        const at = origin(layer);
        const rs = getComputedStyle(region);
        // Where a selection coming in from above, or running on below, ends
        // its first or last line: the edge of a box in this one just above
        // the first line or just below the last (the log, over the prompt),
        // else, if that line is this box's first or last, its content edge.
        const firstTop = Math.min(...mine.map((p) => p.top));
        const lastBottom = Math.max(...mine.map((p) => p.bottom));
        const line = parseFloat(rs.lineHeight) || 20;
        const kids = [...region.children]
          .filter((c) => c !== layer && !/absolute|fixed/.test(getComputedStyle(c).position))
          .map((c) => c.getBoundingClientRect())
          .filter((r) => r.height > 0);
        let top: number | undefined;
        let bottom: number | undefined;
        if (kids.length && firstTop - (kids[0].top - at.top) < line) top = parseFloat(rs.paddingTop);
        if (kids.length && kids[kids.length - 1].bottom - at.top - lastBottom < line) {
          bottom = region.scrollHeight - parseFloat(rs.paddingBottom);
        }
        for (const other of layers()) {
          const box = other.parentElement;
          if (other === layer || !box || !region.contains(box) || getComputedStyle(box).position === "static") continue;
          const edge = box.getBoundingClientRect();
          if (!edge.height) continue;
          if (edge.bottom - at.top <= firstTop + 0.5) top = Math.max(top ?? -Infinity, edge.bottom - at.top);
          if (edge.top - at.top >= lastBottom - 0.5) bottom = Math.min(bottom ?? Infinity, edge.top - at.top);
        }
        // The drawings among this layer's lines (the banner's mascot).
        const drawings: SVGSVGElement[] = [];
        const marks: Mark[] = [];
        for (const svg of region.querySelectorAll("svg")) {
          const box = svg.getBoundingClientRect();
          const color = opaque(getComputedStyle(svg.querySelector("[fill]") ?? svg).fill);
          if (box.width < 1 || !color.startsWith("rgb") || placeOf(svg, seen)?.layer !== layer) continue;
          drawings.push(svg);
          marks.push({ left: box.left - at.left, right: box.right - at.left, top: box.top - at.top, bottom: box.bottom - at.top, color });
        }
        const blocks = selectionBlocks(
          mine,
          {
            left: parseFloat(rs.paddingLeft),
            right: region.clientWidth - parseFloat(rs.paddingRight),
            cell: parseFloat(rs.fontSize) * perPx,
            ink,
            top,
            bottom,
          },
          { start: starts && layer === first, end: ends && layer === last },
          marks,
        );
        paint(layer, blocks);
        any ||= blocks.length > 0;
        for (const b of blocks) {
          if (b.mark !== undefined) inverted.add(drawings[b.mark]);
          const left = at.left + b.left;
          const top = at.top + b.top;
          field ||= fields.some(([x, y]) => x >= left && x < left + b.width && y >= top && y < top + b.height);
        }
      }
      say(any, field, inverted);
    }

    function schedule() {
      if (!frame) frame = requestAnimationFrame(draw);
    }

    // The text moved under a drawn selection (the session played on, the
    // pane opened, the window narrowed): draw it again. The layers' own
    // rectangles, and what this says on the root and the drawings, don't
    // count.
    const texts = new MutationObserver((records) => {
      const moved = records.some(
        (r) => !inLayer(r.target) && r.attributeName !== "data-cells" && r.attributeName !== "data-inverted",
      );
      if (drawn && moved) schedule();
    });
    const sizes =
      typeof ResizeObserver === "undefined"
        ? null
        : new ResizeObserver(() => {
            if (drawn) schedule();
          });

    say(false);
    document.addEventListener("selectionchange", schedule);
    texts.observe(root, { subtree: true, childList: true, characterData: true, attributes: true });
    sizes?.observe(root);
    for (const layer of layers()) if (layer.parentElement) sizes?.observe(layer.parentElement);
    // Something may be selected already.
    schedule();

    return () => {
      document.removeEventListener("selectionchange", schedule);
      texts.disconnect();
      sizes?.disconnect();
      cancelAnimationFrame(frame);
      clear();
      root.removeAttribute("data-cells");
    };
  }, [rootRef, probeRef]);
}

/** Whether `node` is a layer or one of its rectangles. */
function inLayer(node: Node): boolean {
  const el = node instanceof Element ? node : node.parentElement;
  return el?.closest(LAYER) != null;
}

/** Puts `blocks` in `layer`, reusing the rectangles it has. */
function paint(layer: HTMLElement, blocks: readonly Block[]) {
  while (layer.children.length > blocks.length) layer.lastElementChild?.remove();
  blocks.forEach((b, i) => {
    const el = (layer.children[i] as HTMLElement | undefined) ?? layer.appendChild(document.createElement("i"));
    el.style.cssText = `left:${b.left}px;top:${b.top}px;width:${b.width}px;height:${b.height}px;background:${b.color}`;
  });
}
