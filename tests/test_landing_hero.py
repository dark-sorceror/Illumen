"""The top of the landing: the nav says "Coming soon" once, for both the app
and the plugin; the hero asks whether your AI is behaving, sets one footnoted
reply beside the copy, and carries the coming soon badge; its headline lights up once as
the page loads, ending in ink; and the try row under the app's window leads
with what only illumen shows.
Read as text, statically (the frontend has no test runner), from
frontend/src/components/landing. The sources are parsed, not matched line
for line, so a reformat leaves these alone."""
from __future__ import annotations

import html
import re
from pathlib import Path

from tests.landing_css import css_rules
from tests.node_ts import needs_node, run_ts

LANDING = Path(__file__).resolve().parent.parent / "frontend" / "src" / "components" / "landing"


# JSX

def elements(tsx: str, attr: str) -> list[tuple[str, str]]:
    """(the opening tag's attributes, what's inside) for each element whose
    opening tag mentions `attr` (a regex), such as `kit\\.soon`."""
    return [(m.group(2), m.group(3))
            for m in re.finditer(rf"<(\w+)\b([^>]*{attr}[^>]*)>(.*?)</\1\s*>", tsx, re.S)]


def said(jsx: str) -> str:
    """What a run of JSX children reads as on the page, by JSX's own rules:
    tags drop out, `{" "}` is a space, each line is trimmed and the lines
    left are joined by a space, so a line break beside a tag leaves no space
    at all. Entities are decoded and spaces run together, as HTML shows them."""
    out = []
    for part in re.split(r'(\{\s*" "\s*\}|<[^>]*>)', jsx):
        if part.startswith("<"):
            continue
        if part.startswith("{"):
            out.append(" ")
            continue
        lines = part.split("\n")
        kept = []
        for n, line in enumerate(lines):
            if n > 0:
                line = line.lstrip()
            if n < len(lines) - 1:
                line = line.rstrip()
            if line:
                kept.append(line)
        out.append(" ".join(kept))
    return " ".join(html.unescape("".join(out)).replace("’", "'").split(" ")).strip()


# CSS

def hero_rules() -> list[tuple[str, list[str], dict[str, str]]]:
    css = re.sub(r"/\*.*?\*/", "", (LANDING / "Hero.module.css").read_text(), flags=re.S)
    return css_rules(css)


def style(selector: str, inside: str | None = None) -> dict[str, str]:
    """What `selector` is given, all its rules merged in source order: the
    rules outside any at-rule, or with `inside` (a regex), the rules in an
    at-rule that matches it."""
    got: dict[str, str] = {}
    for at, selectors, body in hero_rules():
        if (re.search(inside, at) if inside else not at) and selector in selectors:
            got.update(body)
    assert got, selector
    return got


def x_of(position: str) -> float:
    """A `background-position`'s horizontal part, in percent."""
    x = position.split()[0]
    named = {"left": 0.0, "center": 50.0, "right": 100.0}
    if x in named:
        return named[x]
    assert re.fullmatch(r"[\d.]+%|0", x), position
    return float(x.rstrip("%"))


def stops(gradient: str) -> list[tuple[str, float, float]]:
    """(the colour's token, where it starts, where it ends), in percent, for
    each solid run of a `linear-gradient` of `var(--x)` stops. Neighbouring
    stops of one colour are one run."""
    inner = re.fullmatch(r"linear-gradient\((.*)\)", gradient)
    assert inner, gradient
    items = [item.strip() for item in re.split(r",(?![^(]*\))", inner.group(1))]
    if not items[0].startswith("var("):
        assert items.pop(0) in ("90deg", "to right"), "the light goes left to right"
    runs: list[tuple[str, float, float]] = []
    for n, item in enumerate(items):
        m = re.fullmatch(r"var\((--[\w-]+)\)((?:\s+[\d.]+%?)*)", item)
        assert m, item
        at = [float(x.rstrip("%")) for x in m.group(2).split()]
        if not at:
            assert n in (0, len(items) - 1), f"{item} has no place"
            at = [0.0] if n == 0 else [100.0]
        colour, a, b = m.group(1), at[0], at[-1]
        if runs and runs[-1][0] == colour:
            runs[-1] = (colour, runs[-1][1], b)
        else:
            runs.append((colour, a, b))
    return runs


def shown(position: str, size: str) -> tuple[float, float]:
    """The part of a background, in percent of its width, that a box shows
    at a horizontal `background-position` and `background-size` (both %)."""
    x = x_of(position) / 100
    s = float(size.split()[0].rstrip("%")) / 100
    return 100 * x * (s - 1) / s, 100 * (x * (s - 1) + 1) / s


def solid(colour: str, span: tuple[float, float], gradient: list[tuple[str, float, float]]) -> bool:
    return any(c == colour and a <= span[0] and span[1] <= b for c, a, b in gradient)


ANIMATION_WORDS = {
    "ease", "linear", "ease-in", "ease-out", "ease-in-out", "step-start", "step-end",
    "normal", "reverse", "alternate", "alternate-reverse", "running", "paused",
    "none", "forwards", "backwards", "both", "infinite",
}


def test_the_nav_says_coming_soon_once():
    nav = (LANDING / "Nav.tsx").read_text()
    # One pill, the badge's small sibling, and nothing else marked coming soon.
    assert len(re.findall(r"<ComingSoonPill\b", nav)) == 1
    assert not re.search(r"\bkit\.(btn\w*|soon)\b", nav)
    assert not re.search(r"plugin\s+coming\s+soon", nav, re.I)
    assert "ClaudeMark" not in nav
    badge = (LANDING / "ComingSoon.tsx").read_text()
    [(_, inner)] = elements(badge, r"className=\{\s*styles\.pill\s*\}")
    assert said(inner) == "Coming soon"


def test_the_hero_asks_if_your_ai_is_behaving_and_that_it_is_coming_soon():
    from tests.landing_render import render

    hero = render(
        "components/landing/Hero.tsx", {"view": "app", "title": "illumen", "concept": "horizon"}
    )
    assert hero.find_all("h1")[0].text == "Is your AI behaving?"
    assert (
        "See what each reply drew on, and what it missed." in hero.text
        and "illumen learns what matters to your work" in hero.text
    )
    assert "Coming soon" in hero.text and "For your Mac and your terminal." not in hero.text
    assert hero.find_all("a", href="#win") and hero.find_all("a", href="#how-it-works")
    assert hero.find_all(role="tablist")[0].attrs["aria-label"] == "Two ways to use illumen"


def test_the_headline_sets_the_first_screen_at_display_scale():
    h1 = style(".h1")
    size = re.fullmatch(
        r"clamp\(\s*([\d.]+)px\s*,\s*([\d.]+)vw\s*,\s*([\d.]+)px\s*\)", h1["font-size"]
    )
    assert size and float(size.group(3)) == 80
    assert h1["font-family"] == "var(--font-display)"
    assert float(h1["line-height"]) >= 1
    assert "vh" not in h1["font-size"]


def test_the_headline_arrives_once_and_rests_in_ink():
    lit = style(".h1 .lit")
    assert lit["color"] == "var(--ink)"
    assert "infinite" not in lit["animation"] and "both" in lit["animation"]
    assert "filter" not in lit and "text-shadow" not in lit


def test_with_reduced_motion_the_headline_is_lit_at_once():
    reduced = style(".h1 .lit", inside=r"prefers-reduced-motion:\s*reduce")
    assert reduced.get("animation") == "none" or reduced.get("animation-name") == "none"


def test_the_reply_sits_beside_the_copy_and_rests_when_unseen():
    hero = (LANDING / "Hero.tsx").read_text()
    assert "<HeroReply />" in hero and "data-hero-copy" in hero
    reply = (LANDING / "HeroReply.tsx").read_text()
    # Its footnotes name what the reply drew on, what went unused, and the
    # line a summary dropped that came back.
    assert "upload.test.ts" in reply and "given, not used" in reply
    assert "dropped by the 11:24 summary · put back" in reply
    assert "<figure" in reply and "aria-label=" in reply
    # It plays only on screen in a visible tab, and rests finished with reduced motion.
    assert "useInView(ref" in reply and "useDocumentVisible()" in reply
    assert "reducedMotion()" in reply and "setBeat(BEATS.length)" in reply


# The try row under the app's window

def _app_try_row() -> str:
    app = (LANDING / "AppDrawing.tsx").read_text()
    return app[app.index("export function AppTryRow("):]


def test_the_try_row_leads_with_task_context_and_groups_secondary_actions():
    from tests.landing_render import render

    row = render(
        "components/landing/AppDrawing.tsx",
        {"app": {"current": None}, "pressed": None},
        "AppTryRow",
    )
    (actions,) = row.find_all(**{"class": "tryActions"})
    assert [b.text for b in actions.find_all("button")][:3] == [
        "Prepare context",
        "Inspect request",
        "Recover context",
    ]
    assert len(actions.find_all("button")) == 4
    (advanced,) = row.find_all(id="try-app-more")
    assert "hidden" in advanced.attrs
    assert [b.text for b in advanced.find_all("button")] == ["Agent handoff", "Context sources"]
    assert "No live requests" in row.text


def test_what_it_sees_opens_the_panel_on_its_what_it_sees_tab():
    row = _app_try_row()
    go = row[row.index("function go("):row.index("const button = ")]
    assert re.search(r'openAside\(tried === "sees" \? "sees" : "agents", from\)', go)
    # The panel has that tab, by that name.
    aside = (LANDING / "AppAside.tsx").read_text()
    assert '{ id: "sees", label: "What it sees" }' in aside
    # Each button presses while its layer is open; What it forgot, which
    # opens none, leaves a panel button pressed, as the panel stays open.
    assert "onPress(tried);" in go
    assert re.search(r'onPress\(pressed === "subagents" \|\| pressed === "sees" \? pressed : null\)', go)
    # Its eye is drawn like the app's crossed-out one, without the cross.
    glyph = (LANDING / "AppDrawing.tsx").read_text()
    glyph = glyph[glyph.index("function SeesGlyph()"):glyph.index("export function AppTryRow(")]
    assert 'aria-hidden="true"' in glyph and "kit.icSm" in glyph


@needs_node
def test_opening_an_open_layer_again_hands_focus_back_to_what_opened_it_last():
    got = run_ts("components/landing/layers.ts", """
      let s = m.openLayer([], "aside", "try-sees");
      s = m.openLayer(s, "peek", "delta");
      const again = m.openLayer(s, "aside", "try-subagents");
      const kept = m.openLayer(again, "aside", null);
      return [again, kept];""")
    assert got[0] == [{"id": "aside", "opener": "try-subagents"}, {"id": "peek", "opener": "delta"}]
    assert got[1] == got[0]


def test_demo_scroll_target_includes_controls_and_can_shrink_the_window():
    from tests.landing_render import render

    hero = render('components/landing/Hero.tsx', {'view': 'app', 'title': 'illumen'})
    (area,) = hero.find_all(**{'data-demo-area': None})
    assert area.find_all(id='win') and area.find_all(role='tablist')
    assert area.find_all(**{'class': 'demoControls'})
    preview = style('.preview')
    assert preview['display'] == 'flex' and '100svh' in preview['max-height']
    for selector in ('.shot', '.win'):
        assert style(selector)['min-height'] == '400px'
    assert style('.demoControls')['flex'] == 'none'
    hook = (LANDING / 'useGlideLinks.ts').read_text()
    assert 'closest<HTMLElement>("[data-demo-area]")' in hook
