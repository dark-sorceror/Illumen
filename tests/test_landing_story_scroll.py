"""The story's scroll lock: on a screen tall enough to read beside or under
it, the story's figure (the context card) pins while its four steps scroll
past, and the step whose words reach a line across the screen is the one the
figure shows. The geometry runs under node (stepLine.ts imports nothing)."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from tests.node_ts import needs_node, run_ts
from tests.test_landing_motion import rules

LINE = "components/landing/stepLine.ts"
LANDING = Path(__file__).resolve().parent.parent / "frontend" / "src" / "components" / "landing"

# The screens the scroll is walked through: beside (a wide screen) and over
# (a phone upright, and a tablet).
BESIDE = [(1280, 900), (1280, 700), (1440, 800), (1024, 768), (1280, 640), (960, 621),
          (1280, 800), (1280, 1100), (1440, 1440)]
OVER = [(375, 721), (390, 844), (400, 800), (430, 932), (768, 1024)]

# The story as it lays out, in px on screen, `p` px into the page's scroll,
# with step `step` (from 0) showing. Beside (a wide screen): the figure pins
# where its stylesheet pins it at that screen (`pins`, from pin_top: in the
# middle of the window under the nav, or 88 px down where it's not much
# taller than the card), beside `n` steps of `h` (a share of the screen)
# that start at the story's top. Over (a phone): the figure pins under the 68 px nav, as
# tall as its stylesheet makes it at that screen (`figs`, from stage_px),
# `grow` px taller at the last step where the caption shows (Next becomes
# Start over, and the caption beside it can wrap once more), and the steps
# follow it in the page. It pins until the story's end: beside, `tail` of the screen past the
# last step; over, right after the last step (`overTail`).
_MODEL = r"""
const o = Object.assign({ wide: 0.45, narrow: 0.4, tail: 0.3, overTail: 0, grow: 17 }, input || {});
const BESIDE = o.beside, OVER = o.over, N = o.n;
function figure(kind, w, vh) {
  return o.figs[kind + " " + w + " " + vh];
}
function grows(w, vh) {
  return o.captioned[w + " " + vh] ? o.grow : 0;
}
function layout(kind, w, vh, p, step) {
  const top = vh - p;
  const tops = [], heights = [];
  const first = o.first[kind + " " + w + " " + vh];
  if (kind === "beside") {
    const H = o.wide * vh;
    for (let i = 0; i < N; i++) { tops.push(top + (i === 0 ? 0 : first + (i - 1) * H)); heights.push(i === 0 ? first : H); }
    return { tops, heights, storyTop: top, pinTop: o.pins[kind + " " + w + " " + vh], pinnedBottom: null,
      end: first + (N - 1) * H + o.tail * vh };
  }
  const H = o.narrow * vh;
  const stage = figure(kind, w, vh) + (step === N - 1 ? grows(w, vh) : 0);
  for (let i = 0; i < N; i++) { tops.push(top + stage + (i === 0 ? 0 : first + (i - 1) * H)); heights.push(i === 0 ? first : H); }
  const bottom = top + stage + first + (N - 1) * H + o.overTail * vh;
  const pin = o.pins[kind + " " + w + " " + vh];
  const at = Math.min(Math.max(pin, top), bottom - stage);
  return { tops, heights, storyTop: top, pinTop: pin, pinnedBottom: at + stage, end: stage + first + (N - 1) * H + o.overTail * vh };
}
// The step shown at `p`, frame after frame from `current`, as the figure
// takes each step's height: and whether it was still changing after two.
function settle(pick, kind, w, vh, p, current) {
  const seen = [];
  for (let frame = 0; frame < 6; frame++) {
    const l = layout(kind, w, vh, p, current);
    current = pick({ tops: l.tops, heights: l.heights, vh, pinnedBottom: l.pinnedBottom,
      figure: figure(kind, w, vh), current });
    seen.push(current);
  }
  return { step: current, flickers: seen.slice(2).some((s) => s !== current) };
}
// Every px from above the story to past its end, down and back up: the
// steps seen, in the order seen, and the px at which the step didn't settle.
function scrollThrough(pick, kind, w, vh) {
  const end = Math.round(vh + layout(kind, w, vh, 0, 0).end + vh);
  const out = { down: [], up: [], flickers: 0 };
  for (const down of [true, false]) {
    let current = null;
    const seen = down ? out.down : out.up;
    for (let k = 0; k <= end; k++) {
      const s = settle(pick, kind, w, vh, down ? k : end - k, current);
      current = s.step;
      if (s.flickers) out.flickers++;
      if (seen[seen.length - 1] !== current) seen.push(current);
    }
  }
  return out;
}
"""


def model(**extra) -> dict:
    """The model's input: the screens, the story's step count, and, from the
    stylesheet, the pinned figure's height and where it pins at each screen,
    and whether its caption shows there."""
    css = story_css()
    sizes = [(kind, w, h) for kind, both in (("beside", BESIDE), ("over", OVER)) for w, h in both]
    figs = {f"{kind} {w} {h}": stage_px(css, w, h) for kind, w, h in sizes}
    pins = {f"{kind} {w} {h}": pin_top(css, w, h) for kind, w, h in sizes}
    captioned = {f"{w} {h}": cascade(css, ".figFoot > span", "display", w, h) != "none" for w, h in OVER}
    first = {f"{kind} {w} {h}": float(cascade(css, ".step:first-child", "min-height", w, h).removesuffix("svh")) * h / 100
             for kind, w, h in sizes}
    n = run_ts("components/landing/story.ts", "return m.STEPS.length;")
    return {"beside": BESIDE, "over": OVER, "n": n, "figs": figs, "pins": pins, "captioned": captioned, "first": first, **extra}


@needs_node
def test_scrolling_through_the_story_shows_each_step_once_in_order():
    out = run_ts(LINE, _MODEL + """
      const all = [];
      for (const [kind, sizes] of [["beside", BESIDE], ["over", OVER]])
        for (const [w, vh] of sizes) all.push([kind, w, vh, scrollThrough(m.pickStep, kind, w, vh)]);
      return all;""", model())
    for kind, w, h, seen in out:
        assert seen["down"] == [0, 1, 2, 3], (kind, w, h, seen["down"])
        assert seen["up"] == [3, 2, 1, 0], (kind, w, h, seen["up"])
        assert seen["flickers"] == 0, (kind, w, h)


def test_opening_intro_pins_below_the_figure_top_without_extra_scroll():
    css = story_css()
    for w, h in BESIDE:
        assert cascade(css, ".head", "position", w, h) == "sticky", (w, h)
        assert cascade(css, ".head", "top", w, h) == cascade(css, ".stage", "top", w, h), (w, h)
        assert cascade(css, ".head", "translate", w, h) == "0 var(--story-intro-drop)", (w, h)
        assert cascade(css, ".head.introAway", "visibility", w, h) == "hidden", (w, h)
    # Mobile keeps its section intro above the card rather than covering it.
    for w, h in OVER:
        assert cascade(css, ".head", "position", w, h) != "sticky", (w, h)
        assert cascade(css, ".head", "translate", w, h) is None, (w, h)
        assert cascade(css, ".head.introAway", "visibility", w, h) != "hidden", (w, h)


def test_opening_intro_adds_no_extra_scroll_before_the_second_step():
    css = story_css()
    for w, h in BESIDE:
        # The real layout must match the geometry model: the hidden steps
        # start at the story origin, rather than after the intro's height.
        assert cascade(css, ".lead", "display", w, h) == "grid", (w, h)
        assert cascade(css, ".head", "grid-area", w, h) == "1 / 1", (w, h)
        assert cascade(css, ".stepper", "grid-area", w, h) == "1 / 1", (w, h)
        assert cascade(css, ".head", "align-self", w, h) == "start", (w, h)
    # The phone layout keeps its readable vertical sequence.
    for w, h in OVER:
        assert cascade(css, ".lead", "display", w, h) == "contents", (w, h)


# An earlier rule for the line: a third of the way down what the
# pinned figure leaves. When the figure grows, that line moves less far than
# the steps under it do.
_BEFORE = r"""
function before(q) {
  const bottom = Math.min(q.vh, Math.max(0, q.pinnedBottom));
  const line = bottom + (q.vh - bottom) / 3;
  let n = 0;
  q.tops.forEach((top, i) => { if (top <= line) n = i; });
  return n;
}
"""


@needs_node
def test_the_step_under_a_pinned_figure_settles_when_the_figure_grows():
    # Whether Start over wraps the caption once more or twice, the step
    # under the figure settles at every px; the old line flipped.
    for grow in (17, 40):
        out = run_ts(LINE, _MODEL + _BEFORE + """
          let now = 0, was = 0;
          for (const [w, vh] of OVER) {
            now += scrollThrough(m.pickStep, "over", w, vh).flickers;
            was += scrollThrough(before, "over", w, vh).flickers;
          }
          return { now, was };""", model(grow=grow))
        assert out["now"] == 0, grow
        assert out["was"] > 0, (grow, out["was"])


@needs_node
def test_the_line_is_a_fixed_distance_under_a_pinned_figure_and_through_its_middle_beside_it():
    got = run_ts(LINE, """return { under: m.UNDER, at: [
      m.readingLine(800, 500, 0), m.readingLine(800, 540, 0),
      m.readingLine(900, null, 494), m.readingLine(1440, null, 494), m.readingLine(485, null, 370)] };""")
    under, at = got["under"], got["at"]
    # Under a pinned figure: when the figure grows 40 px, the line moves 40.
    assert at[0] == pytest.approx(500 + under * 800)
    assert at[1] - at[0] == pytest.approx(40)
    # Beside it, through the middle of the figure where it pins: centred
    # under the nav on a tall window, 88 px down on one barely taller than it.
    assert at[2] == pytest.approx(68 + (900 - 68) / 2)
    assert at[3] == pytest.approx(68 + (1440 - 68) / 2)
    assert at[4] == pytest.approx(max(88, 68 + (485 - 68 - 370) / 2) + 370 / 2)


@needs_node
def test_beside_the_card_each_step_switches_on_as_its_middle_meets_the_card_s():
    # Down the page a px at a time, at every window height: each step comes
    # on once, as its middle reaches the middle of the card, and the card is
    # pinned when it does.
    out = run_ts(LINE, _MODEL + """
      const res = [];
      for (const [w, vh] of BESIDE) {
        const fig = figure("beside", w, vh), line = o.pins["beside " + w + " " + vh] + fig / 2;
        const end = Math.round(vh + layout("beside", w, vh, 0, 0).end + vh);
        const at = [];
        let current = null;
        for (let k = 0; k <= end; k++) {
          const s = settle(m.pickStep, "beside", w, vh, k, current);
          if (current !== null && s.step !== current) {
            const l = layout("beside", w, vh, k, s.step);
            const pinned = l.storyTop <= l.pinTop && l.storyTop + l.end - fig >= l.pinTop;
            at.push([s.step, l.tops[s.step] + l.heights[s.step] / 2 - line, pinned]);
          }
          current = s.step;
        }
        res.push([w, vh, at]);
      }
      return res;""", model())
    for w, h, switches in out:
        assert [step for step, _, _ in switches] == [1, 2, 3], (w, h, switches)
        for step, off, pinned in switches:
            # Its middle has just reached the card's, give or take the
            # hysteresis.
            assert -6 < off <= 0, (w, h, step, off)
            assert pinned, (w, h, step)


@needs_node
def test_beside_the_card_the_steps_change_in_place_while_it_and_their_words_hold_still():
    # The step's words sit in the stage with the card, so they pin, and
    # leave, at its top. Down the page and back up, at every window height,
    # every step changes while they're pinned, with the stage where it was
    # the px before and the px after: the words change in place, unmoved.
    out = run_ts(LINE, _MODEL + """
      const res = [];
      for (const [w, vh] of BESIDE) {
        const fig = figure("beside", w, vh);
        const top = (k) => {
          const l = layout("beside", w, vh, k, 0);
          return Math.min(Math.max(l.storyTop, l.pinTop), l.storyTop + l.end - fig);
        };
        const pin = layout("beside", w, vh, 0, 0).pinTop;
        const end = Math.round(vh + layout("beside", w, vh, 0, 0).end + vh);
        const moved = [];
        let switches = 0;
        for (const down of [true, false]) {
          let current = null;
          for (let j = 0; j <= end; j++) {
            const k = down ? j : end - j;
            const s = settle(m.pickStep, "beside", w, vh, k, current);
            if (current !== null && s.step !== current) {
              switches++;
              if ([k - 1, k, k + 1].some((q) => top(q) !== pin)) moved.push([k, s.step]);
            }
            current = s.step;
          }
        }
        res.push([w, vh, switches, moved]);
      }
      return res;""", model())
    for w, h, switches, moved in out:
        assert switches == 6, (w, h, switches)
        assert moved == [], (w, h, moved)


@needs_node
def test_the_line_beside_the_steps_runs_through_the_card_where_the_stylesheet_pins_it():
    # stepLine.ts's pin is the stylesheet's, at every desktop window, so a
    # step switches on as its middle reaches the card's.
    css = story_css()
    sizes = [(w, h, card_px(css, w, h)) for w, h in DESKTOP]
    got = run_ts(LINE, "return input.map(([w, h, card]) => [m.pinAt(h, card), m.readingLine(h, null, card)]);",
                 sizes)
    for (w, h, card), (pin, line) in zip(sizes, got):
        assert pin == pytest.approx(pin_top(css, w, h)), (w, h)
        assert line == pytest.approx(pin_top(css, w, h) + card / 2), (w, h)
    assert run_ts(LINE, "return [m.NAV, m.PIN_TOP];") == [NAV_PX, 88]


@needs_node
def test_a_step_counts_by_its_top_under_the_figure_and_by_its_middle_beside_it():
    got = run_ts(LINE, """
      const vh = 1000, heights = [300, 300, 300];
      const figure = 494;
      const at = (tops, pinnedBottom) => m.pickStep({ tops, heights, vh, pinnedBottom, figure, current: null });
      const beside = m.readingLine(vh, null, figure);
      // A figure whose bottom puts the line 10 px under the second step's top.
      const over = 400 + 10 - m.UNDER * vh;
      return [
        at([beside - 450, beside - 150 - 10, beside + 150], null),
        at([beside - 450, beside - 150 + 10, beside + 150], null),
        at([100, 400, 700], over),
        at([500, 800, 1100], 0),
      ];""")
    # Beside: the second step counts once its middle is past the line,
    # not its top.
    assert got[:2] == [1, 0]
    # Under: its top counts. And before any step reaches the line, the
    # first is the one shown.
    assert got[2:] == [1, 0]


@needs_node
def test_a_step_on_its_line_stays_put_for_a_px_or_two_either_way():
    got = run_ts(LINE, """
      const q = (top, current) => m.pickStep({ tops: [0, top], heights: [0, 0], vh: 1000,
        pinnedBottom: 0, figure: 0, current });
      const line = m.readingLine(1000, 0, 0), h = m.HYSTERESIS;
      return [q(line + h - 1, 1), q(line - h + 1, 0), q(line + h + 1, 1), q(line - h - 1, 0)];""")
    assert got == [1, 0, 0, 1]


@needs_node
def test_the_stepper_lands_each_step_on_its_line():
    # From anywhere on the page, a step's button (or Next) glides to where
    # that step is the one shown; for the first, to where the figure pins,
    # so all of it is in view.
    out = run_ts(LINE, _MODEL + """
      const res = [];
      for (const [kind, sizes] of [["beside", BESIDE], ["over", OVER]]) {
        for (const [w, vh] of sizes) {
          const end = Math.round(vh + layout(kind, w, vh, 0, 0).end);
          for (const p0 of [0, Math.round(vh * 1.3), Math.round(end / 2), end]) {
            const c0 = settle(m.pickStep, kind, w, vh, p0, null).step;
            const l = layout(kind, w, vh, p0, c0);
            for (let i = 0; i < N; i++) {
              const stage = l.pinnedBottom === null ? null : l.pinTop + (figure(kind, w, vh) + (c0 === N - 1 ? grows(w, vh) : 0));
              const y = m.landAt({ top: l.tops[i], height: l.heights[i], vh, pinnedBottom: stage,
                figure: figure(kind, w, vh),
                storyTop: l.storyTop, pinTop: l.pinTop, scrollTop: p0, first: i === 0 });
              // The glide, a frame at a time, and where it comes to rest.
              let current = c0;
              const n = Math.max(1, Math.ceil(Math.abs(y - p0) / 37));
              for (let f = 1; f <= n; f++) current = settle(m.pickStep, kind, w, vh, p0 + ((y - p0) * f) / n, current).step;
              const at = layout(kind, w, vh, y, current);
              const pinned = at.pinnedBottom === null
                ? at.storyTop + at.end - figure(kind, w, vh) >= at.pinTop
                : Math.abs(at.pinnedBottom - (figure(kind, w, vh) + (current === N - 1 ? grows(w, vh) : 0)) - at.pinTop) < 0.5;
              res.push([kind, w, vh, p0, i, current, Math.round(at.storyTop - at.pinTop), pinned]);
            }
          }
        }
      }
      return res;""", model())
    for kind, w, h, p0, i, shown, past_pin, pinned in out:
        assert shown == i, (kind, w, h, p0, i, shown)
        assert pinned, (kind, w, h, p0, i)
        if i == 0:
            assert past_pin == 0, (kind, w, h, p0, past_pin)
        else:
            assert past_pin < 0, (kind, w, h, p0, i, past_pin)


# The layout rules, read from the stylesheet as a browser would cascade them
# at real sizes: phones upright (an iPhone SE with Safari's bars shown, a
# 360 x 560 Android, a 390 x 844, a 400 x 800), phones on their side (a Pro
# Max is 932 wide on its side, past the story's 900 px phone width), a
# tablet and laptops, and short windows.
UPRIGHT = [(360, 640), (390, 844), (320, 668), (400, 800)]
SIDEWAYS = [(667, 375), (844, 390), (568, 320), (932, 430)]
WIDE = [(768, 1024), (1024, 700), (1280, 800), (1280, 900)]
SHORT = [(1280, 480), (960, 420), (1280, 600), (900, 620), (375, 548), (320, 568)]
EDGES = [(375, 620), (375, 620.5), (375, 621), (1280, 620), (1280, 620.5)]

_FEATURE = re.compile(r"\((min|max)-(width|height):\s*([\d.]+)px\)")
_RANGE = re.compile(r"\((width|height)\s*(<=|>=|<|>)\s*([\d.]+)px\)")


def applies(media: str, w: float, h: float) -> bool:
    """Whether a rule's @media wrappers hold at a w x h screen. Only width
    and height are asked, as min-/max- features or ranges; a rule under any
    other at-rule (@supports, @starting-style, reduced motion) is left out."""
    for part in re.split(r"(?=@)", media):
        part = part.strip()
        if not part:
            continue
        if not part.startswith("@media"):
            return False
        query = part[len("@media"):].strip()
        if "," in query:
            if not any(applies("@media " + branch, w, h) for branch in query.split(",")):
                return False
            continue
        if "prefers-reduced-motion" in query:
            return False
        for bound, axis, px in _FEATURE.findall(query):
            size = w if axis == "width" else h
            if (bound == "min" and size < float(px)) or (bound == "max" and size > float(px)):
                return False
        for axis, op, px in _RANGE.findall(query):
            size, px = (w if axis == "width" else h), float(px)
            if not {"<": size < px, "<=": size <= px, ">": size > px, ">=": size >= px}[op]:
                return False
    return True


def cascade(css: str, selector: str, prop: str, w: float, h: float) -> str | None:
    """The value a selector's property ends with at a w x h screen: the
    last declaration that applies, as the same selector's rules cascade,
    an !important one over any that isn't."""
    value, important = None, False
    for media, sel, decls in rules(css):
        if selector in [s.strip() for s in sel.split(",")] and applies(media, w, h):
            for name, v in re.findall(r"([\w-]+)\s*:\s*([^;]+)", decls):
                if name == prop and ("!important" in v or not important):
                    important = important or "!important" in v
                    value = v.replace("!important", "").strip()
    return value


def story_css() -> str:
    return (LANDING / "StorySection.module.css").read_text()


def sticky(css: str, w: float, h: float) -> bool:
    return cascade(css, ".stage", "position", w, h) == "sticky"


def test_the_figure_pins_on_every_upright_screen_and_unpins_when_short():
    # An iPhone SE with Safari's bars shown keeps the pinned figure; a phone
    # on its side, or any window too short to read beside or under it, lays
    # the story out as before, with nothing pinned.
    css = story_css()
    for w, h in UPRIGHT + WIDE:
        assert sticky(css, w, h) == (w > 760 or h > 700), (w, h)
    for w, h in SIDEWAYS + SHORT:
        assert not sticky(css, w, h), (w, h)


def test_the_hook_reads_the_steps_exactly_where_the_figure_pins():
    # The hook follows the scroll wherever it doesn't match UNPINNED, and
    # reads under the figure where NARROW matches too: at every height, a
    # fractional one included, that is where the stylesheet pins it, and
    # pins it over the steps.
    css = story_css()
    hook = (LANDING / "useActiveStep.ts").read_text()
    narrow = re.search(r'NARROW = "([^"]+)"', hook).group(1)
    unpinned = re.search(r'UNPINNED = "([^"]+)"', hook).group(1)
    for w, h in UPRIGHT + SIDEWAYS + WIDE + SHORT + EDGES:
        follows = not applies(f"@media {unpinned}", w, h)
        under = follows and applies(f"@media {narrow}", w, h)
        assert follows == sticky(css, w, h), (w, h)
        assert under == (sticky(css, w, h) and cascade(css, ".stage", "order", w, h) == "-1"), (w, h)


def test_where_the_figure_pins_over_the_steps_they_move_with_it():
    # Wherever the figure pins over the steps (a phone upright), it comes
    # first, a step a key moves focus to lands under the figure as measured,
    # and no scroll anchoring holds the steps still when the figure grows.
    # Where it doesn't pin over them, none of that applies.
    css = story_css()
    for w, h in UPRIGHT + SIDEWAYS + WIDE + SHORT + EDGES:
        over = w <= 900 and sticky(css, w, h)
        margin = cascade(css, ".stepper button", "scroll-margin-top", w, h) or ""
        anchor = cascade(css, ".story", "overflow-anchor", w, h) or "auto"
        assert ("--stage-h" in margin) == over, (w, h, margin)
        assert (anchor == "none") == over, (w, h, anchor)
        assert (cascade(css, ".stage", "order", w, h) == "-1") == over, (w, h)
    hook = (LANDING / "useActiveStep.ts").read_text()
    # The height is the figure's own, measured as it changes.
    assert "observer.observe(stage)" in hook
    assert 'setProperty("--stage-h", `${stage.offsetHeight}px`)' in hook


def test_beside_the_pinned_card_the_steps_are_read_in_place():
    # Where the card pins beside the steps, they keep their stretches of
    # scroll but aren't drawn (nor clicked, focused or read out), and the
    # stage spans both columns over them, the step's words level with the
    # card's middle and the card in its own column. Anywhere else the steps
    # are read as they scroll past, and the words aren't drawn.
    css = story_css()
    for w, h in DESKTOP + UPRIGHT + SHORT_UPRIGHT + SIDEWAYS + WIDE + SHORT + EDGES:
        beside = w > 900 and sticky(css, w, h)
        hidden = cascade(css, ".stepper", "visibility", w, h) == "hidden"
        assert hidden == (beside or (w <= 760 and sticky(css, w, h))), (w, h)
        phone_pinned = w <= 760 and sticky(css, w, h)
        assert (cascade(css, ".words", "display", w, h) == "flex") == (beside or phone_pinned), (w, h)
        line = cascade(css, '.stepper [aria-current="step"] span:last-child', "visibility", w, h)
        if beside:
            assert line == "hidden", (w, h)
            assert cascade(css, ".stage", "grid-column", w, h) == "1 / -1", (w, h)
            # The left column (the head, then the steps) and the stage share
            # the story's one row, so the stage pins for all of it.
            assert cascade(css, ".stage", "grid-row", w, h) == cascade(css, ".lead", "grid-row", w, h) == "1"
            assert cascade(css, ".stage", "align-items", w, h) == "center", (w, h)
            assert cascade(css, ".stage", "grid-template-columns", w, h) == \
                cascade(css, ".story", "grid-template-columns", w, h), (w, h)
        elif phone_pinned:
            assert line == "hidden", (w, h)
            assert cascade(css, ".stage", "flex-direction", w, h) == "column", (w, h)
            assert cascade(css, ".aside.away", "visibility", w, h) == "visible", (w, h)
        else:
            assert cascade(css, ".words", "display", w, h) == "none", (w, h)


def _times(value: str) -> dict[str, list[float]]:
    """A transition's items, by property: [duration, delay] in ms."""
    out = {}
    for item in re.split(r",(?![^(]*\))", value):
        parts = item.split()
        times = [float(t[:-2]) if t.endswith("ms") else float(t[:-1]) * 1000
                 for t in parts if re.fullmatch(r"[\d.]+m?s", t)]
        out[parts[0]] = times + [0.0] * (2 - len(times))
    return out


def test_the_step_being_read_crossfades_in_place_and_swaps_at_once_with_reduced_motion():
    # Opacity only, nothing moves. Incoming text starts immediately, with
    # a short crossfade; reduced motion still swaps at once.
    css = story_css()
    going = _times(cascade(css, ".say", "transition", 1280, 900))
    coming = _times(cascade(css, ".say.on", "transition", 1280, 900))
    assert set(going) == set(coming) == {"opacity", "visibility"}
    out, (inn, wait) = going["opacity"][0], coming["opacity"]
    assert wait == 0 and 160 <= inn <= 260
    assert 120 <= out <= inn
    for sel in (".head", ".aside"):
        assert _times(cascade(css, sel, "transition", 1280, 900))["opacity"][1] == 0, sel
    # Hidden once faded out, shown as it starts to fade in.
    assert going["visibility"] == [0, out] and coming["visibility"] == [0, wait]
    assert cascade(css, ".say", "opacity", 1280, 900) == "0" and cascade(css, ".say.on", "opacity", 1280, 900) == "1"
    for sel in (".say", ".say.on"):
        reduced = [d for m, s_, d in rules(css) if "prefers-reduced-motion: reduce" in m
                   and sel in [x.strip() for x in s_.split(",")]]
        assert any(re.search(r"transition:\s*none", d) for d in reduced), sel
        assert "transform" not in (cascade(css, sel, "transition", 1280, 900) or "")


def test_the_steps_take_room_to_scroll_only_where_the_figure_pins():
    # Pinned, each step is a stretch of scroll and the stepper is the steps;
    # unpinned, the story is as it was: a short list beside the figure, or
    # a row of pills and the step's words above it on a phone.
    css = story_css()
    for w, h in UPRIGHT + SIDEWAYS + WIDE + SHORT + EDGES:
        pinned = sticky(css, w, h)
        pills = w <= 900 and not pinned
        tall = cascade(css, ".step", "min-height", w, h) or "0"
        assert ("vh" in tall) == pinned, (w, h, tall)
        assert (cascade(css, ".stepper", "flex-direction", w, h) == "row") == pills, (w, h)
        shown = cascade(css, ".stepNow", "display", w, h) or ""
        assert shown.startswith("block") == pills, (w, h, shown)


def test_the_stepper_and_next_glide_the_landing_s_own_scroller():
    # The landing scrolls inside its own root, as its links do
    # (useGlideLinks.ts), at once with reduced motion.
    hook = (LANDING / "useActiveStep.ts").read_text()
    story = (LANDING / "StorySection.tsx").read_text()
    assert 'closest<HTMLElement>("[data-scroller]")' in hook
    assert 'reducedMotion() ? "auto" : "smooth"' in hook
    assert "glideToStep(" in story and "landAt(" in hook


def test_the_figure_over_the_steps_leaves_with_the_last_step():
    # On a phone nothing follows the last step under the pinned figure: the
    # story ends with that step, and the figure goes on up with the page
    # rather than hanging over blank page.
    css = story_css()
    for w, h in UPRIGHT + SIDEWAYS + WIDE + SHORT + EDGES:
        if w <= 900 and sticky(css, w, h):
            assert cascade(css, ".stepper", "padding-bottom", w, h) in ("0", "0px"), (w, h)


def test_the_desktop_count_keeps_its_width_and_the_phone_count_sits_by_its_limit():
    # As the count climbs from 0 to 38k, and drops to 30k as a part is taken
    # out, the ring beside it holds still: the number keeps the room its
    # widest value (9.9k) takes on desktop. Phones keep the number next to
    # its limit without leaving unused space inside the count.
    css = story_css()
    for w, h in UPRIGHT + SIDEWAYS + WIDE + SHORT + EDGES:
        assert cascade(css, ".sum", "min-width", w, h) == ("0" if w <= 760 else "4ch"), (w, h)
        assert cascade(css, ".sum", "text-align", w, h) == ("left" if w <= 760 else "right"), (w, h)


# Phones upright but short: an iPhone SE with Safari's bars shown, Androids
# with Chrome's.
SHORT_UPRIGHT = [(375, 548), (360, 560), (320, 568), (390, 600), (375, 620)]

# The card's rows: room for the seven parts the first steps show; fixing
# takes one out (test_landing_story.py holds each step to its count).
ROWS_SHOWN = 7
# The ring, the head's tallest part, and Next (the kit's 32 px button).
RING_PX = 28
BUTTON_PX = 32
# The nav the card pins under.
NAV_PX = 68


def px(value: str | None) -> float:
    m = re.fullmatch(r"([\d.]+)px", (value or "").strip())
    assert m, value
    return float(m.group(1))


def block(css: str, selector: str, w: float, h: float) -> float:
    """A selector's padding, top and bottom, at a w x h screen: its last
    padding-block, else its padding's (the media rules only ever set
    padding-block, after the base rule's padding)."""
    value = cascade(css, selector, "padding-block", w, h)
    if value is None:
        sides = (cascade(css, selector, "padding", w, h) or "0").split()
        value = " ".join([sides[0]] + ([sides[2]] if len(sides) > 2 else []))
    ends = [px(v) if v != "0" else 0.0 for v in value.split()]
    return ends[0] + ends[-1]


def resolve(css: str, value: str, w: float, h: float) -> str:
    """A value with every var() in it replaced by the story's own custom
    property (or the fallback), as it cascades at a w x h screen."""
    def sub(m: re.Match) -> str:
        found = cascade(css, ".story", m.group(1), w, h)
        if found is None:
            page = (LANDING.parent.parent / "app" / "(landing)" / "page.module.css").read_text()
            found = cascade(page, ".page", m.group(1), w, h)
        found = found if found is not None else m.group(2)
        assert found is not None, m.group(1)
        return f"({found})"
    while "var(" in value:
        value = re.sub(r"var\((--[\w-]+)(?:,\s*([^()]*))?\)", sub, value)
    return value


def css_px(css: str, value: str | None, w: float, h: float) -> float:
    """A length as a browser would work it out at a w x h screen: calc(),
    max() and min() over px, the screen's height (100svh) and the story's
    custom properties. The safe area is none."""
    expr = resolve(css, value or "", w, h)
    expr = re.sub(r"env\([^()]*\)", "0px", expr).replace("100svh", f"{h}px").replace("calc(", "(")
    expr = re.sub(r"(\d+(?:\.\d+)?)px", r"\1", expr)
    assert re.fullmatch(r"[\d.\s+\-*/(),maxin]+", expr), expr
    return float(eval(expr, {"__builtins__": {}}, {"max": max, "min": min}))


def card_px(css: str, w: float, h: float) -> float:
    """The card's height at a w x h screen: the stylesheet's own --card-h."""
    return css_px(css, cascade(css, ".story", "--card-h", w, h), w, h)


def pin_top(css: str, w: float, h: float) -> float:
    """How far down the window the figure pins at a w x h screen."""
    return css_px(css, cascade(css, ".stage", "top", w, h), w, h)


def stage_px(css: str, w: float, h: float) -> float:
    """The pinned figure's height: the card, and the stage's own padding
    where it pins over the steps."""
    pad = cascade(css, ".stage", "padding-block", w, h) or " ".join(
        (cascade(css, ".stage", "padding", w, h) or "0").split()[0:3:2])
    ends = [px(v) if v != "0" else 0.0 for v in pad.split()]
    explanation = css_px(css, cascade(css, ".story", "--phone-copy-h", w, h), w, h) + 12 if w <= 760 and sticky(css, w, h) else 0
    return card_px(css, w, h) + ends[0] + ends[-1] + explanation


def test_the_card_s_height_is_summed_from_the_sizes_its_rules_use():
    # --card-h is what the card is made of, so its rules take their sizes
    # from the same properties at every screen, and nothing sets one apart.
    css = story_css()
    for w, h in UPRIGHT + SHORT_UPRIGHT + SIDEWAYS + WIDE + SHORT + EDGES + BESIDE + OVER:
        assert cascade(css, ".figHead", "padding", w, h) == "var(--head-pad) var(--pad)", (w, h)
        assert cascade(css, ".rowBox", "padding", w, h) == "var(--row-pad) var(--pad)", (w, h)
        assert cascade(css, ".rowBox", "line-height", w, h) == "var(--row-line)", (w, h)
        assert cascade(css, ".tray", "height", w, h) == "var(--tray-h)", (w, h)
        assert cascade(css, ".figFoot", "padding", w, h) == "var(--foot-top) var(--pad) var(--foot-end)", (w, h)
        assert cascade(css, ".parts", "padding", w, h) == "6px 0", (w, h)
        assert cascade(css, ".ring", "height", w, h) == f"{RING_PX}px", (w, h)
        for sel in (".figHead", ".rowBox", ".figFoot", ".parts"):
            assert cascade(css, sel, "padding-block", w, h) is None, (sel, w, h)
    # A wide card, on a tall window, a shorter one and a short one.
    assert [card_px(css, 1280, h) for h in (900, 700, 560)] == [494, 430, 370]


# Desktop windows from short to tall, and the heights where the card's
# sizes change or it stops pinning.
DESKTOP = [(w, h) for w in (1024, 1280, 1440)
           for h in (621, 640, 700, 760, 761, 800, 900, 1100, 1440)]


def test_beside_the_steps_the_card_pins_in_the_middle_of_the_window():
    # Under the 68 px nav, with as much room above the card as below it;
    # where that would bring it nearer the window's top than 88 px (a window
    # not much taller than the card), 88 px down.
    css = story_css()
    for w, h in DESKTOP:
        top, card = pin_top(css, w, h), card_px(css, w, h)
        assert top == max(88, NAV_PX + (h - NAV_PX - card) / 2), (w, h)
        above, below = top - NAV_PX, h - top - card
        if h - NAV_PX - card >= 2 * (88 - NAV_PX):
            assert above == pytest.approx(below), (w, h)
        else:
            assert top == 88 and below < above, (w, h)
        # All of it in view, with room under it.
        assert top + card <= h - 8, (w, h)
    # Taller windows centre the card; short windows use the click-through
    # story without a pin or a long scroll runway.
    centred = {h: pin_top(css, 1280, h) for h in (700, 800, 900, 1100, 1440)}
    assert centred == {700: 169, 800: 187, 900: 237, 1100: 337, 1440: 507}
    assert not sticky(css, 1280, 600)


def test_where_the_card_pins_over_the_steps_it_pins_under_the_nav():
    # On a phone, or a tablet upright, the steps scroll under the card: it
    # stays right under the nav, so they never show above it.
    css = story_css()
    for w, h in UPRIGHT + SHORT_UPRIGHT + WIDE + OVER + EDGES:
        if w <= 900 and sticky(css, w, h):
            assert pin_top(css, w, h) == NAV_PX + (28 if w <= 760 else 0), (w, h)


def test_the_pinned_card_stays_in_view_with_room_to_read_the_steps():
    # Beside the steps, all of the card is in view under the nav; over them
    # (a phone upright), at least a fifth of the screen is left under it to
    # read the step in, and the card is never taller than the screen.
    css = story_css()
    for w, h in UPRIGHT + SHORT_UPRIGHT + WIDE + EDGES + BESIDE + OVER:
        if not sticky(css, w, h):
            continue
        over = w <= 900
        bottom = pin_top(css, w, h) + stage_px(css, w, h)
        assert bottom < h, (w, h, bottom)
        if w <= 760:
            assert bottom <= h - 16, (w, h, bottom)
        elif over and h >= 548:
            assert h - bottom >= 0.2 * h, (w, h, bottom)
        if not over:
            assert bottom <= h - 8, (w, h, bottom)


def test_the_pinned_card_leaves_the_surface_around_it_showing():
    # Over the steps, the stage hides them only where they could show
    # through: it keeps to the card's own width (the steps' too), with no
    # frame beside or under the card, and the steps fade in from the card's
    # edge. The section's surface shows everywhere else around it.
    css = story_css()
    for w, h in UPRIGHT + SHORT_UPRIGHT + SIDEWAYS + WIDE + SHORT + EDGES:
        assert cascade(css, ".stage", "margin-inline", w, h) is None, (w, h)
        assert cascade(css, ".stage", "padding-inline", w, h) is None, (w, h)
        if not (w <= 900 and sticky(css, w, h)):
            continue
        sides = (cascade(css, ".stage", "padding", w, h) or "").split()
        assert sides == ["0"] or sides[1:] == ["0", "0"], (w, h, sides)
        bottom = (cascade(css, ".stage", "padding-block", w, h) or "x 0").split()[-1]
        assert bottom == "0", (w, h)
        assert cascade(css, ".stage::after", "background", w, h) == "linear-gradient(var(--paper), transparent)"
    assert cascade(css, ".story", "align-items", 375, 800) == "stretch"


def test_the_card_keeps_one_height_from_step_to_step():
    # The tray under the rows holds one panel a step, laid over each other in
    # a tray of one height; a row folds by its grid row, and the list keeps
    # room for every row the first steps show. Where fixing takes one out,
    # the rows under it close up, and the list gives the row's room to the
    # tray, so the card keeps its height.
    css = story_css()
    for w, h in UPRIGHT + SHORT_UPRIGHT + SIDEWAYS + WIDE + SHORT + EDGES:
        tray = css_px(css, cascade(css, ".tray", "height", w, h), w, h)
        assert tray >= 72, (w, h)
        assert cascade(css, ".panel", "position", w, h) == "absolute", (w, h)
        # The list keeps room for its padding and seven rows, each the row the
        # cache line steps by: what --card-h counts for the list.
        room = css_px(css, cascade(css, ".parts", "min-height", w, h), w, h)
        rows = css_px(css, "calc(2 * var(--row-pad) + var(--row-line))", w, h)
        assert room == 12 + ROWS_SHOWN * rows, (w, h)
        # A part taken out: one row less for the list, one more for the tray.
        less = css_px(css, cascade(css, ".roomy .parts", "min-height", w, h), w, h)
        more = css_px(css, cascade(css, ".roomy .tray", "height", w, h), w, h)
        assert (less, more) == (room - rows, tray + rows), (w, h)
    assert cascade(css, ".row", "display", 1280, 900) == "grid"
    assert cascade(css, ".row.gone", "grid-template-rows", 1280, 900) == "0fr"
    assert cascade(css, ".rowIn", "overflow", 1280, 900) == "hidden"


def test_the_room_moves_in_step_with_the_row_that_folds():
    # The row folds, the list gives up its room and the tray takes it, all
    # over the same time, after the same wait, eased alike, so the card's
    # edge never moves; coming back, none of them waits.
    css = story_css()
    fold = _times(cascade(css, ".row", "transition", 1280, 900))["grid-template-rows"]
    wait = cascade(css, ".row.out", "transition-delay", 1280, 900)
    for sel, prop in ((".parts", "min-height"), (".tray", "height")):
        moves = _times(cascade(css, sel, "transition", 1280, 900))[prop]
        assert moves == [fold[0], 0], sel
        assert cascade(css, f".roomy {sel}", "transition-delay", 1280, 900) == wait == "450ms", sel
    eases = {re.search(r"var\(--ease\)", cascade(css, sel, "transition", 1280, 900)) is not None
             for sel in (".row", ".parts", ".tray")}
    assert eases == {True}


def test_a_short_or_narrow_card_drops_its_caption():
    # A short screen gives its room to the steps, and a narrow phone keeps
    # Next on one line with nothing beside it.
    css = story_css()
    for w, h in UPRIGHT + SHORT_UPRIGHT + SIDEWAYS + WIDE + SHORT + EDGES:
        short = h <= 620
        hidden = cascade(css, ".figFoot > span", "display", w, h) == "none"
        assert hidden == (short or w <= 400), (w, h)


def test_nothing_in_the_card_runs_wider_than_a_320_px_phone():
    # The rows' names and notes cut off with an ellipsis rather than push the
    # card wider; the bar runs under them on a narrow card.
    css = story_css()
    assert cascade(css, ".name > span:first-child", "text-overflow", 320, 568) == "ellipsis"
    assert cascade(css, ".noteText", "text-overflow", 320, 568) == "ellipsis"
    # An answer's words wrap rather than lose their end.
    assert cascade(css, ".said", "overflow-wrap", 320, 568) == "anywhere"
    assert cascade(css, ".said", "white-space", 320, 568) is None
    assert cascade(css, ".bar", "position", 320, 568) == "absolute"
    assert cascade(css, ".bar", "position", 1280, 900) is None
    columns = cascade(css, ".rowBox", "grid-template-columns", 320, 568) or ""
    assert "minmax(0, 1fr)" in columns and "max-content" in columns, columns
    # Check it's mark says "changed since turn 8" where it fits, and just
    # "changed" on a 320 px phone, the turn kept for a screen reader.
    assert cascade(css, ".since", "position", 320, 568) == "absolute"
    assert cascade(css, ".since", "clip", 320, 568) == "rect(0 0 0 0)"
    for w, h in ((360, 640), (390, 844), (1280, 900)):
        assert cascade(css, ".since", "position", w, h) is None, (w, h)
    # Fix it's suggestion: on a phone, each half of the judgment goes by its
    # part's name (the words kept for a screen reader), and each line keeps
    # to one line. The ledger drops its head there, so it keeps to one too.
    for w, h in ((320, 568), (390, 844)):
        assert cascade(css, ".claim", "clip", w, h) == "rect(0 0 0 0)", (w, h)
        assert cascade(css, ".from", "display", w, h) == "inline", (w, h)
        assert cascade(css, ".ledgerHead", "clip", w, h) == "rect(0 0 0 0)", (w, h)
    for w, h in ((768, 1024), (1280, 900)):
        assert cascade(css, ".claim", "clip", w, h) is None, (w, h)
        assert cascade(css, ".from", "display", w, h) == "none", (w, h)
    assert cascade(css, ".rest", "white-space", 320, 568) == "nowrap"
    assert cascade(css, ".claim", "text-overflow", 1280, 900) == "ellipsis"
    assert cascade(css, ".sugTag", "text-overflow", 320, 568) == "ellipsis"
    # On a 320 px phone its button tightens, so "a judgment" shows whole.
    assert cascade(css, ".use", "font-size", 320, 568) == "11px"
    assert cascade(css, ".use", "font-size", 390, 844) == "var(--fs-meta)"
