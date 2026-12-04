"""Text selected in the terminal drawing shows as a terminal shows it: whole
character cells, a stream from the start cell to the end cell, the lines
joined into one block with no gap, and each cell's colours swapped. The
rectangles are worked out by a pure function (run under node) and drawn
under the text, whose selected letters turn black. Selection anywhere else
on the page is left to the browser."""
from __future__ import annotations

import re
from pathlib import Path

from tests.landing_css import css_rules
from tests.node_ts import needs_node, run_ts

SRC = Path(__file__).resolve().parent.parent / "frontend" / "src"
LANDING = SRC / "components" / "landing"
T = "components/landing/cellSelection.ts"

# A piece of text 16 px tall, centred in a 20 px line whose top is `top`;
# cells are 8 px wide; the screen runs from 0 to 200.
_SETUP = """
const piece = (left, right, top, color) => ({ left, right, top: top + 2, bottom: top + 18, color, cell: 8, line: 20 });
const screen = { left: 0, right: 200, cell: 8, ink: "ink" };
const ink = (blocks) => blocks.filter((b) => b.color === "ink").map((b) => [b.left, b.top, b.width, b.height]);
"""


def blocks(body: str):
    return run_ts(T, _SETUP + body)


@needs_node
def test_a_run_of_text_widens_to_whole_cells():
    got = blocks("""return [m.widen(16, 29, 8), m.widen(0, 7.6, 7.5), m.widen(0, 0.2, 8), m.widen(3, 27, 8),
      m.selectionBlocks([piece(16, 29, 0, "dim")], screen, { start: true, end: true })];""")
    # 13 px is two 8 px cells; a hair over one cell is still one; a sliver is a whole cell.
    assert got[:4] == [32, 7.5, 8, 27]
    assert {(b["left"], b["width"], b["color"]) for b in got[4]} == {(16, 16, "ink"), (16, 16, "dim")}
    # The full height of the line, not the letters' height.
    assert all(b["top"] == 0 and b["height"] == 20 for b in got[4])


@needs_node
def test_a_stream_selection_is_partial_on_its_first_and_last_lines_and_full_between():
    got = blocks("""return ink(m.selectionBlocks(
      [piece(40, 80, 0, "ink"), piece(0, 120, 30, "ink"), piece(0, 56, 60, "ink")], screen, { start: true, end: true }));""")
    assert got == [
        [40, 0, 160, 20],   # from the start cell to the end of the line
        [0, 20, 200, 40],   # the whole line, and the space around it
        [0, 60, 56, 20],    # from the start of the line to the end cell
    ]


@needs_node
def test_consecutive_lines_join_with_no_gap_and_share_whole_px_edges():
    got = blocks("""const p = (l, r, top) => ({ left: l, right: r, top: top + 1.3, bottom: top + 16.9, color: "ink", cell: 7.5, line: 20 });
      return ink(m.selectionBlocks([p(10.4, 60.2, 0.6), p(0, 300, 33.1), p(0, 90, 61.7), p(0, 22.5, 95.2)],
        { left: 0, right: 300, cell: 7.5, ink: "ink" }, { start: true, end: true }));""")
    assert len(got) == 4
    for above, below in zip(got, got[1:]):
        assert above[1] + above[3] == below[1]
    assert all(isinstance(v, int) for b in got for v in b)


@needs_node
def test_each_cell_takes_its_texts_colour_over_the_ink_one_line_tall():
    got = blocks("""return m.selectionBlocks([piece(0, 16, 0, "dim"), piece(16, 40, 0, "red"), piece(40, 56, 0, "ink"),
      piece(0, 24, 30, "dim")], screen, { start: false, end: false });""")
    coloured = [(b["left"], b["top"], b["width"], b["height"], b["color"]) for b in got if b["color"] != "ink"]
    assert coloured == [(0, 0, 16, 20, "dim"), (16, 0, 24, 20, "red"), (0, 30, 24, 20, "dim")]
    # The ink fills every line and the space between them, edge to edge.
    assert [(b["left"], b["top"], b["width"], b["height"]) for b in got if b["color"] == "ink"] == [
        (0, 0, 200, 30), (0, 30, 200, 20)]


@needs_node
def test_a_selection_that_runs_on_fills_its_lines_to_the_edges_of_the_box():
    got = blocks("""const s = Object.assign({ top: 0, bottom: 100 }, screen);
      return [ink(m.selectionBlocks([piece(40, 80, 10, "ink"), piece(0, 56, 40, "ink")], s, { start: false, end: false })),
        ink(m.selectionBlocks([piece(40, 80, 10, "ink"), piece(0, 56, 40, "ink")], s, { start: true, end: true }))];""")
    assert got[0] == [[0, 0, 200, 40], [0, 40, 200, 60]]
    # Starting and ending here, it reaches no further than its own cells.
    assert got[1] == [[40, 10, 160, 30], [0, 40, 56, 20]]


@needs_node
def test_a_drawing_takes_its_colour_only_when_every_line_it_touches_is_selected_across_it():
    got = blocks("""const mark = { left: 0, right: 30, top: 4, bottom: 56, color: "orange" };
      const lines = [piece(40, 100, 0, "ink"), piece(40, 100, 20, "ink"), piece(40, 100, 40, "ink")];
      const marked = (ends) => m.selectionBlocks(lines, screen, ends, [mark]).filter((b) => b.mark === 0)
        .map((b) => [b.left, b.top, b.width, b.height, b.color]);
      return [marked({ start: false, end: false }), marked({ start: true, end: false })];""")
    assert got[0] == [[0, 0, 32, 20, "orange"], [0, 20, 32, 20, "orange"], [0, 40, 32, 20, "orange"]]
    # Starting beside it, its top line isn't selected across it: it keeps its colour, the cells the ink.
    assert got[1] == []


@needs_node
def test_faded_text_is_its_colour_laid_on_black():
    got = run_ts(T, """return [m.opaque("rgba(236, 232, 226, 0.42)"), m.opaque("rgb(146, 140, 132)"), m.opaque("red")];""")
    assert got == ["rgb(99, 97, 95)", "rgb(146, 140, 132)", "red"]


# The sheet

def rules() -> list[tuple[str, list[str], dict[str, str]]]:
    css = re.sub(r"/\*.*?\*/", "", (LANDING / "TerminalDrawing.module.css").read_text(), flags=re.S)
    return css_rules(css)


def style(selector: str) -> dict[str, str]:
    got: dict[str, str] = {}
    for at, selectors, body in rules():
        if not at and selector in selectors:
            got.update(body)
    assert got, selector
    return got


def test_the_terminal_turns_selected_letters_black_and_takes_the_browsers_highlight_away():
    drawn = style(".tv[data-cells] ::selection")
    assert drawn == {"background-color": "transparent", "color": "var(--t-bg)"}
    # Before the script runs, the browser's highlight is at least inverted.
    assert style(".tv:not([data-cells]) ::selection") == {"background-color": "var(--t-ink)", "color": "var(--t-bg)"}
    # The prompt's field selects its own text in ink cells, unless drawn cells show.
    assert style('.tv:not([data-cells~="drawn"]) .tPrompt input::selection') == {
        "background-color": "var(--t-ink)", "color": "var(--t-bg)"}
    covered = {s for _, sels, _ in rules() for s in sels if '[data-cells~="field"]' in s}
    for part in (".tPrompt", ".tPrompt input", ".tPrompt input::placeholder", ".tCaret", ".tCursor", ".tCursor.idle"):
        assert f'.tv[data-cells~="field"] {part}' in covered, part


def test_the_cells_lie_under_the_text_and_the_grey_bar_under_the_cells():
    layer = style(".tSel")
    assert layer["position"] == "absolute" and layer["z-index"] == "-1"
    assert layer["pointer-events"] == "none" and layer["user-select"] == "none"
    assert "mix-blend-mode" not in layer
    # Each box a layer sits in keeps it above whatever lies behind the terminal.
    assert style(".tlog")["isolation"] == "isolate" and style(".ts")["isolation"] == "isolate"
    assert style(".tlog")["position"] == "relative" and style(".tpaneIn")["position"] == "relative"
    bar = style(".tYou::before")
    assert bar["z-index"] == "-2" and bar["background"] == "var(--t-you)"
    assert "background" not in style(".tYou")
    # The block cursor repeats the letter under the caret: a selection leaves it out.
    assert style(".tCursor")["user-select"] == "none"


def test_selection_outside_the_terminal_is_untouched():
    landing = SRC / "app" / "(landing)"
    sheets = sorted(LANDING.glob("*.module.css")) + [landing / "page.module.css", landing / "globals.css"]
    for path in sheets:
        css = re.sub(r"/\*.*?\*/", "", path.read_text(), flags=re.S)
        for _, selectors, _ in css_rules(css):
            for sel in selectors:
                if "::selection" in sel:
                    assert path.name == "TerminalDrawing.module.css" and sel.startswith(".tv"), (path.name, sel)
    hook = (LANDING / "useCellSelection.ts").read_text()
    # Only a selection that reaches into the terminal is drawn, only from its text, only in its layers.
    assert "r.intersectsNode(root)" in hook and "document.createTreeWalker(root, NodeFilter.SHOW_TEXT)" in hook
    assert "root.querySelectorAll<HTMLElement>(LAYER)" in hook
    assert "if (drawn) clear();" in hook


def test_the_selection_hook_cleans_up_everything_it_starts():
    hook = (LANDING / "useCellSelection.ts").read_text()
    effect = hook[hook.index("useEffect(() => {"):]
    cleanup = effect[effect.index("return () => {"):]
    cleanup = cleanup[:cleanup.index("};")]
    assert 'document.addEventListener("selectionchange", schedule)' in effect
    assert 'document.removeEventListener("selectionchange", schedule)' in cleanup
    assert "new MutationObserver(" in effect and "texts.disconnect()" in cleanup
    assert "new ResizeObserver(" in effect and "sizes?.disconnect()" in cleanup
    assert "requestAnimationFrame(draw)" in effect and "cancelAnimationFrame(frame)" in cleanup
    # The rectangles, the drawings it turned black and the root's flag all go.
    assert "clear()" in cleanup and 'root.removeAttribute("data-cells")' in cleanup
    assert 'el.removeAttribute("data-inverted")' in hook
    # A frame at a time, and nothing is read before the effect runs.
    assert "if (!frame) frame = requestAnimationFrame(draw);" in hook
    before = hook[:hook.index("useEffect(() => {")]
    for name in ("window", "document", "getComputedStyle", "getSelection"):
        assert not re.search(rf"\b{name}\b", before.split("export function useCellSelection")[1]), name


def test_every_box_with_lines_has_a_layer_and_the_terminal_draws_into_them():
    layer = '<div className={styles.tSel} aria-hidden="true" />'
    log = (LANDING / "TerminalLog.tsx").read_text()
    pane = (LANDING / "TerminalPane.tsx").read_text()
    drawing = (LANDING / "TerminalDrawing.tsx").read_text()
    assert log.count(layer) == 1 and log.index("className={styles.tlog}") < log.index(layer)
    assert pane.count(layer) == 1 and pane.index("className={styles.tpaneIn}") < pane.index(layer)
    assert drawing.count(layer) == 1
    assert "tToast" not in drawing
    assert "useCellSelection(rootRef, probeRef);" in drawing
