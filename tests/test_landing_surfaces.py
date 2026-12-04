"""Section-specific dot compositions, the pinned walkthrough, and closing glow."""

from pathlib import Path

from tests.landing_render import Element, render
from tests.test_landing_motion import rules

SRC = Path(__file__).resolve().parent.parent / "frontend/src"
KIT = (SRC / "app/(landing)/page.module.css").read_text()


def declarations(selector):
    return "\n".join(
        body
        for _, selectors, body in rules(KIT)
        if selector in [s.strip() for s in selectors.split(",")]
    )


def test_sections_keep_their_order_and_navigation_anchors():
    page = render("app/(landing)/page.tsx")
    (main,) = page.find_all("main")
    ids = [n.attrs["id"] for n in main.find_all("section") if "id" in n.attrs]
    assert ids == ["stance", "how-it-works", "it-learns", "where-it-goes", "ways-in", "start"]
    (intro,) = page.find_all(**{"class": "heroIntro"})
    assert len([n for n in intro.children if isinstance(n, Element) and n.tag == "section"]) == 2
    assert len(intro.find_all(**{"data-dot-field": "orbit"})) == 1


def test_sections_keep_their_own_patterns_instead_of_a_fixed_page_field():
    page = render("app/(landing)/page.tsx")
    (scroller,) = page.find_all(**{"data-scroller": None})
    assert not any(isinstance(n, Element) and "data-dot-field" in n.attrs for n in scroller.children)
    for anchor, shape in [("it-learns", "aperture"), ("where-it-goes", "diagonal"), ("ways-in", "crossing"), ("start", "launch")]:
        (section,) = page.find_all(id=anchor)
        assert section.find_all(**{"data-dot-field": shape})
    (footer,) = page.find_all("footer")
    assert footer.find_all(**{"data-dot-field": "diagonal"})
    css = (SRC / "components/landing/DotField.module.css").read_text()
    field_css = next(body for _, selectors, body in rules(css) if selectors == ".field")
    assert "position: absolute" in field_css
    assert "position: absolute" in declarations(".storyBackdrop")
    (stage,) = page.find_all(**{"data-story-stage": None})
    assert stage.find_all(**{"data-dot-field": "wave"})
    assert "clip-path: inset(0)" in declarations(".bandGrid")
    assert "translate: 0 calc(-144px + var(--story-copy-shift, 0px))" in declarations(".storyBackdropSurface > [data-dot-field]")


def test_section_boundaries_feather_the_texture_without_masking_content():
    css = (SRC / "components/landing/DotField.module.css").read_text()
    field_css = next(body for _, selectors, body in rules(css) if selectors == ".field")
    assert "mask-image: linear-gradient(transparent" in field_css
    assert "mask-image:" not in declarations(".bandGrid")
    edge = declarations(".bandGrid::after")
    assert "z-index: -1" in edge and "pointer-events: none" in edge
    assert "linear-gradient(var(--paper), transparent" in edge


def test_personalization_and_context_sources_share_the_page_surface():
    css = (SRC / "components/landing/WhereItGoes.module.css").read_text()
    band = next(body for _, selector, body in rules(css) if selector == ".band")
    assert "background: transparent" in band and "border-block" not in band
    assert ".bandTone" not in KIT


def test_closing_glow_uses_the_palette_and_has_no_hard_background_fill():
    glow = declarations(".bandGlow::before")
    assert "var(--glow-1)" in glow and "var(--glow-2)" in glow
    assert "transparent" in glow
    assert "padding" not in declarations(".bandGlow")


def test_story_keeps_responsive_spacing_without_extra_decorative_runway():
    for media, selectors, body in rules(KIT):
        if selectors == ".bandGrid" and "padding-bottom" in body:
            assert "var(--s8)" in body if "640px" in media else "var(--s9)" in body


def test_dot_glow_lingers_at_each_point_with_a_taller_feathered_band():
    import re

    css = (SRC / 'components/landing/DotField.module.css').read_text()
    cycle = float(re.search(r'animation: rise-light ([\d.]+)s', css).group(1))
    active, finish = map(float, re.search(r'([\d.]+)%, 100% \{ transform: translateY\((-[\d.]+)%\)', css).groups())
    start = float(re.search(r'0% \{ transform: translateY\(([\d.]+)%\)', css).group(1))
    # Translating in multiples of the band's own height determines how long
    # a particular group of dots stays inside it, rather than the full pass.
    dwell = cycle * active / (start - finish)
    assert 2 <= dwell <= 3 and 7 <= cycle <= 10
    sweep = next(body for _, selectors, body in rules(css) if selectors == '.sweep::before')
    height = float(re.search(r'height: ([\d.]+)%', sweep).group(1))
    assert 55 <= height <= 70
    assert 'var(--decor-1)' in sweep and 'var(--live-ink)' in sweep
    assert 'mask-image: linear-gradient(transparent' in sweep


def test_walkthrough_field_uses_its_stage_instead_of_independent_scroll_positioning():
    backdrop = declarations('.storyBackdrop')
    assert 'position: absolute' in backdrop
    assert 'top: var(--backdrop-top, 0px)' in backdrop
    assert 'position: fixed' not in backdrop
    assert 'data-released' not in KIT
