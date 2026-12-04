// What a terminal draws for a selection, worked out from measured boxes.
//
// A terminal selects whole character cells, as a stream: from the cell where
// the selection starts to the end of that line, every line between in full,
// then the last line from its start to the cell where it ends. Each selected
// cell is a solid rectangle the full width of a cell and the full height of a
// line, so the lines join into one block with no gap between them, and each
// cell shows its colours swapped: dim grey letters on black become black
// letters on dim grey.
//
// Here each cell's rectangle takes its own text's colour (empty cells take
// the ink), useCellSelection draws the rectangles under the text, and the
// selected letters turn black (the sheet's ::selection rule): the swap, on a
// black terminal. The page's lines aren't all one height apart, so the space
// between two lines is filled as empty cells are, with the ink. Nothing in
// this file reads the page; it works on boxes in px.

/** Selected text on one line: its box, its colour, and its font's cell. */
export type Piece = {
  left: number;
  right: number;
  top: number;
  bottom: number;
  /** The text's colour, opaque (see `opaque`). */
  color: string;
  /** One character's width in the text's font, in px. */
  cell: number;
  /** One line's height in the text's font, in px. */
  line: number;
};

/** A drawing among the text, such as the banner's mascot. When every line
 * it crosses is selected right across it, its cells take its colour instead
 * of the ink's (and the drawing should turn black, as the letters do). */
export type Mark = { left: number; right: number; top: number; bottom: number; color: string };

/** What a full line spans, from `left` to `right`; `cell` is one character's
 * width, and `ink` colours the cells with nothing in them. When the
 * selection comes in from above, the first line reaches up to `top` (where
 * the box above ends); when it runs on below, the last line reaches down to
 * `bottom`. */
export type Screen = {
  left: number;
  right: number;
  cell: number;
  ink: string;
  top?: number;
  bottom?: number;
};

/** Whether the selection starts and ends on this screen. The line it starts
 * on runs from that cell to the line's end, and the line it ends on from the
 * line's start to that cell. A selection that carries on past the screen
 * fills its lines there to the edge. */
export type Ends = { start: boolean; end: boolean };

/** One solid rectangle to draw, in whole px; `mark` is the index of the
 * mark whose colour it takes, if it's one. */
export type Block = { left: number; top: number; width: number; height: number; color: string; mark?: number };

/** Within this share of a cell, a width already counts as whole cells (text
 * measures a hair over or under its cells). */
const SLACK = 0.1;

/** The right edge of `left`..`right`, widened to whole cells (at least one). */
export function widen(left: number, right: number, cell: number): number {
  return left + Math.max(1, Math.ceil((right - left) / cell - SLACK)) * cell;
}

/** An rgb() or rgba() colour laid on the terminal's black, as an opaque
 * rgb(): text drawn at 42% shows as 42% of its colour. Anything else comes
 * back as it is. */
export function opaque(color: string): string {
  const m = /^rgba?\(([^)]*)\)$/.exec(color.trim());
  if (!m) return color;
  const [r, g, b, a = 1] = m[1].split(/[\s,/]+/).filter(Boolean).map(Number);
  if ([r, g, b, a].some((v) => Number.isNaN(v))) return color;
  const lay = (v: number) => Math.round(v * a);
  return `rgb(${lay(r)}, ${lay(g)}, ${lay(b)})`;
}

type Span = { left: number; right: number; color: string; mark?: number };
type Row = { top: number; bottom: number; mid: number; line: number; runs: Span[] };

/** The selected text sorted into lines, top to bottom: pieces whose middles
 * lie within half a line of each other share one. Each run is widened to
 * whole cells; empty pieces are dropped. */
function rowsOf(pieces: readonly Piece[]): Row[] {
  const rows: Row[] = [];
  const sorted = pieces
    .filter((p) => p.right - p.left >= 0.5 && p.bottom > p.top)
    .map((p) => ({ p, mid: (p.top + p.bottom) / 2 }))
    .sort((a, b) => a.mid - b.mid);
  for (const { p, mid } of sorted) {
    const run = { left: p.left, right: widen(p.left, p.right, p.cell), color: p.color };
    const row = rows[rows.length - 1];
    if (row && mid - row.mid < Math.min(row.line, p.line) / 2) {
      row.runs.push(run);
      row.top = Math.min(row.top, mid - p.line / 2);
      row.bottom = Math.max(row.bottom, mid + p.line / 2);
    } else {
      rows.push({ top: mid - p.line / 2, bottom: mid + p.line / 2, mid, line: p.line, runs: [run] });
    }
  }
  for (const row of rows) row.runs.sort((a, b) => a.left - b.left);
  return rows;
}

/** One line's colours, left to right between `left` and `right`: spans later
 * in `layers` lie over earlier ones, and neighbours of one colour merge. */
function flatten(layers: readonly Span[], left: number, right: number): Span[] {
  const edges = [...new Set([left, right, ...layers.flatMap((s) => [s.left, s.right])])]
    .filter((x) => x >= left && x <= right)
    .sort((a, b) => a - b);
  const out: Span[] = [];
  for (let k = 0; k + 1 < edges.length; k++) {
    const a = edges[k];
    const b = edges[k + 1];
    const mid = (a + b) / 2;
    let top: Span | null = null;
    for (const s of layers) if (s.left <= mid && mid < s.right) top = s;
    if (!top) continue;
    const prev = out[out.length - 1];
    if (prev && prev.color === top.color && prev.mark === top.mark && prev.right === a) prev.right = b;
    else out.push({ left: a, right: b, color: top.color, mark: top.mark });
  }
  return out;
}

/** The rectangles that show `pieces` (the selected text on one screen, in
 * any order) as a terminal shows a selection: whole cells, a stream from the
 * start cell to the end cell, every line joined to the next with no gap, and
 * each cell in its text's colour (the ink where there's no text, a mark's
 * colour where a drawing is). Each line is one ink rectangle, from where it
 * meets the line above to where it meets the line below, with its coloured
 * cells over it, one line tall. Edges are rounded to whole px, so lines that
 * meet share an edge exactly. */
export function selectionBlocks(
  pieces: readonly Piece[],
  screen: Screen,
  ends: Ends,
  marks: readonly Mark[] = [],
): Block[] {
  const rows = rowsOf(pieces);
  const last = rows.length - 1;
  const spans = rows.map((row, i) => {
    const left = i === 0 && ends.start ? row.runs[0].left : screen.left;
    const right = i === last && ends.end ? Math.max(...row.runs.map((r) => r.right)) : screen.right;
    return { left: Math.max(left, screen.left), right: Math.min(right, screen.right) };
  });

  // Lines meet: the space between two goes to the wider one, so each step
  // in the block's edge sits right against a partial line's text. Lines that
  // overlap meet halfway.
  const tops = rows.map((r) => r.top);
  const bottoms = rows.map((r) => r.bottom);
  if (last >= 0 && !ends.start && screen.top !== undefined) tops[0] = Math.min(tops[0], screen.top);
  if (last >= 0 && !ends.end && screen.bottom !== undefined) bottoms[last] = Math.max(bottoms[last], screen.bottom);
  for (let i = 0; i < last; i++) {
    const above = bottoms[i];
    const below = tops[i + 1];
    const wider = spans[i].right - spans[i].left >= spans[i + 1].right - spans[i + 1].left;
    const edge = below < above ? (above + below) / 2 : wider ? below : above;
    bottoms[i] = edge;
    tops[i + 1] = edge;
  }

  // A mark takes its colour only if the lines it touches are all selected
  // right across it and together cover its height; half inverted, a
  // drawing would lose the half that isn't.
  const crosses = (m: Mark, row: Row) => Math.min(m.bottom, row.bottom) - Math.max(m.top, row.top) > 0.5;
  const whole = marks.map((m) => {
    const over = rows.flatMap((row, i) => (crosses(m, row) ? [i] : []));
    return (
      over.length > 0 &&
      over.every((i, k) => (k === 0 || i === over[k - 1] + 1) && spans[i].left <= m.left + 0.5 && spans[i].right >= m.right - 0.5) &&
      rows[over[0]].top <= m.top + 1 &&
      rows[over[over.length - 1]].bottom >= m.bottom - 1
    );
  });

  const blocks: Block[] = [];
  rows.forEach((row, i) => {
    const left = Math.round(spans[i].left);
    const right = Math.round(spans[i].right);
    const top = Math.round(tops[i]);
    const bottom = Math.round(bottoms[i]);
    if (right <= left || bottom <= top) return;
    blocks.push({ left, top, width: right - left, height: bottom - top, color: screen.ink });
    // Over the ink, one line tall: any wholly selected drawing the line
    // touches, then the text. A sliver under half a cell between two runs
    // goes to the first, so no hairline of ink shows between them.
    const lineTop = Math.max(top, Math.round(row.top));
    const lineBottom = Math.min(bottom, Math.round(row.bottom));
    const layers: Span[] = [];
    marks.forEach((m, k) => {
      if (whole[k] && crosses(m, row)) {
        layers.push({ left: m.left, right: widen(m.left, m.right, screen.cell), color: m.color, mark: k });
      }
    });
    row.runs.forEach((run, k) => {
      const next = row.runs[k + 1];
      const gap = next ? next.left - run.right : 0;
      layers.push({ left: run.left, right: next && gap > 0 && gap < screen.cell / 2 ? next.left : run.right, color: run.color });
    });
    let prev: Block | null = null;
    for (const s of flatten(layers, spans[i].left, spans[i].right)) {
      const a = Math.round(s.left);
      const b = Math.round(s.right);
      if (b <= a || (s.color === screen.ink && s.mark === undefined) || lineBottom <= lineTop) continue;
      if (prev && prev.color === s.color && prev.mark === s.mark && prev.left + prev.width === a) {
        prev.width = b - prev.left;
        continue;
      }
      prev = { left: a, top: lineTop, width: b - a, height: lineBottom - lineTop, color: s.color };
      if (s.mark !== undefined) prev.mark = s.mark;
      blocks.push(prev);
    }
  });
  return blocks;
}
