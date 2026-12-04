"""Where illumen stands: a band right after the hero, before how it works.
One line says what memory tools decide and that illumen shows what they
decided; under it, the sources it means and the promise that what it shows
is read from the transcript, not guessed. As the line comes into view, the
hero's light passes over its second half once and leaves it lit, picking out
each source on the way; with reduced motion it's lit from the start. The band
has an anchor but no nav link, and nothing in it takes a click. Read as text,
statically (the frontend has no test runner)."""
from __future__ import annotations

import re
from pathlib import Path

from tests.landing_css import css_rules
from tests.test_landing_hero import ANIMATION_WORDS, elements, said, shown, solid, stops, x_of

SRC = Path(__file__).resolve().parent.parent / "frontend" / "src"
LANDING = SRC / "components" / "landing"
STANCE = LANDING / "Stance.tsx"
PAGE = SRC / "app" / "(landing)" / "page.tsx"
REDUCE = r"prefers-reduced-motion:\s*reduce"


def _drawn(text: str) -> str:
    """A source without its comments: what it draws and does."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"^\s*//.*$", "", text, flags=re.M)


def _squash(text: str) -> str:
    return " ".join(text.split())


def _rules() -> list[tuple[str, list[str], dict[str, str]]]:
    return css_rules(_drawn((LANDING / "Stance.module.css").read_text()))


def _style(selector: str, inside: str | None = None) -> dict[str, str]:
    """What the band's sheet gives `selector`, its rules merged in order:
    those outside any at-rule, or with `inside`, those in a matching one."""
    got: dict[str, str] = {}
    for at, selectors, body in _rules():
        if (re.search(inside, at) if inside else not at) and selector in selectors:
            got.update(body)
    assert got, selector
    return got


def _words(animation: str) -> list[str]:
    """An animation shorthand's words, its functions (calc, cubic-bezier) taken out."""
    return re.sub(r"[\w-]+\((?:[^()]|\([^()]*\))*\)", " ", animation).split()


def _hero_end(page: str) -> int:
    """Where the page's <Hero ... /> ends: the self-closing slash at the top
    level of its props, past the elements nested inside them."""
    i, depth = re.search(r"<Hero\s", page).start(), 0
    while True:
        if page[i] == "{":
            depth += 1
        elif page[i] == "}":
            depth -= 1
        elif depth == 0 and page.startswith("/>", i):
            return i + 2
        else:
            assert not (depth == 0 and page[i] == ">"), "the hero closes itself"
        i += 1


def test_the_line_unifies_rules_memory_files_and_tools():
    stance = STANCE.read_text()
    [(_, line)] = elements(stance, r'id="stance-title"')
    assert said(line) == "Your rules, memory, files, and tools. One context you can see and shape."
    assert _style(".second")["display"] == "block"
    assert _style(".line")["font-family"] == "var(--font-display)"
    assert "var(--rules-space-before" in _style(".stance")["padding-block"]


def test_under_it_suggestions_remain_reviewable():
    [(_, promise)] = elements(STANCE.read_text(), r"className=\{\s*styles\.promise\s*\}")
    assert (
        said(promise)
        == "See what was sent. Review what to change. Suggestions show their evidence and stay yours to accept."
    )
    assert _style(".promise")["font-size"] in ("var(--fs-ui)", "var(--fs-meta)")


def test_the_sources_it_means_are_quiet_names_in_a_list():
    stance = STANCE.read_text()
    listed = re.search(r"const SOURCES = \[([^\]]*)\];", stance)
    assert listed
    assert re.findall(r'"([^"]+)"', listed.group(1)) == [
        "CLAUDE.md", "MEMORY.md", "claude-mem", "Superpowers", "Context7"]
    assert "SOURCES.map((name, i) =>" in _squash(stance)
    assert re.search(r'<ul className=\{styles\.sources\} aria-label="[^"]+">', stance)
    assert _style(".source")["font-family"] == "var(--font-mono)"


def test_the_statement_follows_the_hero_within_the_shared_intro():
    page = PAGE.read_text()
    assert page.count("<Stance />") == 1
    assert re.match(
        r"\s*<Stance />\s*</div>\s*<div className=\{styles\.bandGrid\}", page[_hero_end(page) :]
    )
    assert (
        page.index("styles.heroIntro")
        < re.search(r"<Hero\s", page).start()
        < page.index("<Stance />")
        < page.index("<StorySection />")
    )


def test_the_band_has_an_anchor_and_a_heading_but_no_nav_link():
    stance = _squash(STANCE.read_text())
    assert re.search(r'<section [^>]*id="stance" aria-labelledby="stance-title"', stance)
    assert stance.count("<section") == 1
    assert '<h2 className={styles.line} id="stance-title"' in stance
    for name in ("Nav.tsx", "Footer.tsx"):
        assert "#stance" not in (LANDING / name).read_text(), name


def test_its_second_half_waits_faded_and_the_light_leaves_it_in_ink():
    lit, on = _style(".lit"), _style(".on .lit")
    gradient = stops(lit.get("background-image") or lit["background"])
    size = lit["background-size"]
    assert solid("--faded", shown(lit["background-position"], size), gradient)
    assert solid("--ink", shown(on["background-position"], size), gradient)
    colours = [c for c, _, _ in gradient]
    assert colours[0] == "--ink" and colours[-1] == "--faded" and "--live" in colours[1:-1]
    assert lit["color"] in ("transparent", "#0000", "#00000000")
    assert "text" in (lit.get("background-clip"), lit.get("-webkit-background-clip"))
    # It travels there, from faded to ink, and leaves no glow behind.
    assert "background-position" in lit["transition"]
    for body in (lit, on):
        assert not {"text-shadow", "filter", "-webkit-filter", "animation"} & body.keys()


def test_the_light_passes_once():
    stance = _squash(_drawn(STANCE.read_text()))
    # Lit stays lit: nothing turns it off, and the watch stops at the first sight.
    assert "useState(false)" in stance and "setLit(false)" not in stance
    assert re.search(r"if \(entries\[entries\.length - 1\]\.isIntersecting\) \{ setLit\(true\); "
                     r"observer\.disconnect\(\); \}", stance)
    assert "className={lit ? `${styles.stance} ${styles.on}` : styles.stance}" in stance
    # Each source is picked out once, and let go: its keyframes hold no start or end of their own.
    pick = _style(".on .source")["animation"]
    words = _words(pick)
    assert "infinite" not in words
    assert [w for w in words if re.fullmatch(r"[\d.]+", w)] in ([], ["1"])
    [name] = [w for w in words if w not in ANIMATION_WORDS and not re.fullmatch(r"[\d.]+m?s|[\d.]+", w)]
    frames = [selectors for at, selectors, _ in _rules() if re.search(rf"@keyframes {re.escape(name)}\b", at)]
    assert frames
    for selectors in frames:
        assert not {"from", "to", "0%", "100%"} & set(selectors)
    # In turn, left to right.
    assert "var(--i" in pick
    assert 'style={{ "--i": i } as CSSProperties}' in stance


def test_with_reduced_motion_it_is_lit_from_the_start():
    stance = _squash(_drawn(STANCE.read_text()))
    assert re.search(r'if \(reducedMotion\(\) \|\| typeof IntersectionObserver === "undefined"\) \{ '
                     r"setLit\(true\); return; \}", stance)
    # Even before the script runs: the sheet shows the ink end, and nothing travels or is picked out.
    lit, reduced = _style(".lit"), _style(".lit", inside=REDUCE)
    gradient = stops(lit.get("background-image") or lit["background"])
    assert solid("--ink", shown(reduced["background-position"], lit["background-size"]), gradient)
    assert x_of(reduced["background-position"]) == x_of(_style(".on .lit")["background-position"])
    assert reduced["transition"] == "none"
    assert _style(".on .source", inside=REDUCE)["animation"] == "none"


def test_nothing_in_the_band_takes_a_click():
    stance = _drawn(STANCE.read_text())
    for gone in ("<a ", "<a>", "<button", "href", "onClick", "onPointer", "onKey", "tabIndex", 'role="button"'):
        assert gone not in stance, gone
    css = (LANDING / "Stance.module.css").read_text()
    assert "cursor: pointer" not in css
