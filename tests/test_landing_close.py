"""The dedicated launch section, filled footer, and public product summary."""

from pathlib import Path
import re
import pytest

from tests.landing_render import Element, render

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"
LANDING = FRONTEND / "src/components/landing"
REPO = "https://github.com/dark-sorceror/Lumen"


@pytest.fixture(scope="module")
def close():
    return render("components/landing/Close.tsx")


@pytest.fixture(scope="module")
def footer():
    return render("components/landing/Footer.tsx")


def test_the_close_is_a_dedicated_coming_soon_section(close):
    (section,) = close.find_all("section")
    assert section.attrs["id"] == "start"
    assert section.attrs["aria-labelledby"] == "close-title"
    assert close.find_all("h2")[0].text == "Coming soon."
    assert "In development" in close.text
    assert "previews show what’s ahead" in close.text


def test_the_close_names_the_two_planned_releases(close):
    (platforms,) = close.find_all(**{"aria-label": "Planned releases"})
    rows = [n for n in platforms.children if isinstance(n, Element) and n.tag == "span"]
    assert len(rows) == 2
    assert rows[0].text == "The Mac app" and rows[1].text.endswith("A Claude Code plugin")


def test_the_close_leads_back_to_the_demo_without_release_tracking(close):
    (link,) = close.find_all("a", href="#win")
    assert link.attrs["href"] == "#win" and link.attrs["data-show"] == "app"
    assert link.text == "Explore the demo"
    assert not close.find_all("button")
    assert "github" not in (LANDING / "Close.tsx").read_text().lower()


def test_launch_arc_and_mark_share_motion_and_pause_offscreen():
    css = (LANDING / "Close.module.css").read_text()
    assert "--launch-state: paused" in css and "--launch-state: running" in css
    assert css.count("animation-play-state: var(--launch-state)") == 2
    assert "var(--launch-cycle)" in css and "prefers-reduced-motion: reduce" in css
    assert ".orbitShine, .close .markGlint::before { animation: none; }" in css


def test_the_footer_keeps_its_filled_wordmark_and_product_summary(footer):
    assert "Everything your AI reads, as one object you can see and shape." in footer.text
    (mark,) = footer.find_all(**{"data-footer-mark": None})
    assert mark.text == "illumen" and len(mark.find_all("span")) == 1
    assert not mark.find_all("svg")
    assert not footer.find_all("button") and not footer.find_all("code")


def test_the_footer_links_follow_the_current_product_sections(footer):
    links = {(n.attrs["href"], n.text) for n in footer.find_all("a")}
    for item in [
        ("#how-it-works", "How it works"),
        ("#it-learns", "Personalization"),
        ("#where-it-goes", "Context sources"),
        ("#ways-in", "Integrations"),
        ("/llms.txt", "For agents: llms.txt"),
    ]:
        assert item in links
    assert {n.attrs["data-show"] for n in footer.find_all("a", href="#win")} == {"app", "plugin"}
    for n in footer.find_all("a", target="_blank"):
        assert "noopener" in n.attrs["rel"]


def test_llms_txt_identifies_the_planned_product_and_review_boundary():
    text = (FRONTEND / "public/llms.txt").read_text()
    assert text.startswith("# illumen\n\n> ")
    assert "It isn't released yet." in text.splitlines()[2]
    for phrase in [
        "Mac chat app",
        "Claude Code plugin",
        "source-backed",
        "review",
        "No real requests",
    ]:
        assert phrase.lower() in text.lower(), phrase
    assert "presence" in text.lower() and "causal influence" in text.lower()
    links = re.findall(r"^- \[([^\]]+)\]\((https://[^)]+)\)", text, re.M)
    assert {url for _, url in links} == {"https://illumen.lol", REPO}


def test_the_export_publishes_llms_txt_beside_the_landing():
    assert (FRONTEND / "public/llms.txt").is_file() and (FRONTEND / "public/CNAME").is_file()
    config = (FRONTEND / "next.config.ts").read_text()
    assert 'output: "export"' in config and "distDir" not in config
    deploy = (ROOT / ".github/workflows/deploy.yaml").read_text()
    assert re.findall(r"\brm -\w+ (\S+)", deploy) == ["out/chat"]


def test_launch_has_no_upper_section_rule():
    css = (LANDING / "Close.module.css").read_text()
    block = css[css.index(".close {"):css.index(".close[data-lit")]
    assert "border-top" not in block
