"""The integration keypad keeps original marks, useful previews, and shared borders."""

from pathlib import Path
import pytest

from tests.landing_render import render
from tests.node_ts import needs_node, run_ts
from tests.test_landing_motion import rules

SRC = Path(__file__).resolve().parent.parent / "frontend/src"
LANDING = SRC / "components/landing"


@pytest.fixture(scope="module")
def integrations():
    return render("components/landing/WaysInSection.tsx")


def test_integrations_keeps_its_heading_and_anchor(integrations):
    (section,) = integrations.find_all("section")
    assert section.attrs["id"] == "ways-in" and section.attrs["aria-labelledby"] == "ways-title"
    assert integrations.find_all("h2")[0].text == "Bring your own AI."
    assert "headCenter" not in (LANDING / "WaysInSection.tsx").read_text()


@needs_node
def test_keypad_uses_all_seven_original_marks_and_accessible_names(integrations):
    tiles = run_ts("components/landing/waysIn.ts", "return m.CATALOG;")
    assert [t["id"] for t in tiles] == [
        "claude-code",
        "codex",
        "claude",
        "chatgpt",
        "gemini",
        "grok",
        "local",
    ]
    (board,) = integrations.find_all("ul", **{"data-grid-keypad": None})
    marks = board.find_all(role="img")
    assert [m.attrs["aria-label"] for m in marks] == [t["name"] for t in tiles]
    assert all(m.attrs["tabindex"] == "0" for m in marks)
    for tile in tiles:
        if tile["icon"] != "chip":
            assert (LANDING / "castIcons" / tile["icon"]).is_file()
    assert len(board.find_all("li")) == 7
    assert [name.text for name in board.find_all(**{'class':'tileName'})] == [t['name'] for t in tiles]


def test_keypad_keeps_three_columns_with_one_owner_per_shared_border():
    css = (LANDING / "Sections.module.css").read_text()
    grid = next(body for media, sel, body in rules(css) if not media and sel == ".collage")
    assert "repeat(3, minmax(0, 1fr))" in grid
    assert '.tile[data-id="local"] { grid-column: 2; }' in css
    look = (LANDING / "GridLook.module.css").read_text()
    assert "border-width: 1px 0 0 1px" in look and "0.5px" not in look
    assert "border-bottom-width: 1px" in look and "border-width: 0 1px 1px" in look


def test_tiles_light_on_hover_and_keyboard_focus_without_moving_grid():
    css = (LANDING / "Sections.module.css").read_text()
    assert ".photo:is(:hover, :focus-visible)::before" in css
    assert ".photo:is(:hover, :focus-visible)::after" in css
    assert "radial-gradient" in css and ".tile:hover" not in css
    reduced = [body for media, _, body in rules(css) if "prefers-reduced-motion" in media]
    assert any("transition: none" in body for body in reduced)
    assert any("animation: none" in body for body in reduced)


def test_plugin_and_app_links_select_the_existing_previews(integrations):
    links = integrations.find_all("a", href="#win")
    assert [n.attrs["data-show"] for n in links] == ["app", "plugin"]
    (plugin,) = integrations.find_all("article", id="plugin")
    assert plugin.find_all("h3")[0].text == "The Claude Code plugin"
    assert "Review what a summary left out. Choose what to put back." in plugin.text
    assert not integrations.find_all("button") and not integrations.find_all("code")


def test_mascot_is_decorative_and_legal_copy_is_removed(integrations):
    (plugin,) = integrations.find_all("article", id="plugin")
    assert plugin.find_all("svg", **{"class": "peek", "aria-hidden": "true"})
    assert "Names and marks belong to their owners" not in integrations.text
    assert "isn’t affiliated with or endorsed by them" not in integrations.text


def test_phone_layout_stacks_content_without_widening_the_page():
    css = (LANDING / "Sections.module.css").read_text()
    narrow = [(sel, body) for media, sel, body in rules(css) if "max-width: 760px" in media]
    assert any(sel == ".integrationLayout" and "minmax(0, 1fr)" in body for sel, body in narrow)
    assert any(sel == ".collage" and "min(100%" in body for sel, body in narrow)
    assert any(sel == '.collage' and 'repeat(2, minmax(0, 1fr))' in body for sel, body in narrow)
    assert any(sel == '.tileName' and 'display: block' in body for sel, body in narrow)
    assert any(sel == '.tile[data-id="local"]' and 'grid-column: auto' in body for sel, body in narrow)
    assert "overflow-wrap: anywhere" not in css or "min-width: 0" in css


def test_navigation_names_the_current_product_story():
    nav = render("components/landing/Nav.tsx")
    links = nav.find_all("nav")[0].find_all("a")
    assert [(n.attrs["href"], n.text) for n in links] == [
        ("#how-it-works", "How it works"),
        ("#it-learns", "Personalization"),
        ("#where-it-goes", "Context sources"),
        ("#ways-in", "Integrations"),
    ]
