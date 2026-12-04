"""Launch status takes no action; product links lead to illustrative previews."""

from pathlib import Path

from tests.landing_render import render

SRC = Path(__file__).resolve().parent.parent / "frontend/src"
LANDING = SRC / "components/landing"


def test_the_nav_launch_status_has_no_navigation_or_focus():
    nav = render("components/landing/Nav.tsx")
    assert "Coming soon" in nav.text
    assert len(nav.find_all("a")) == 5  # Brand and four product sections.
    assert not nav.find_all("a", href="#start")
    assert not nav.find_all("button")
    (status,) = nav.find_all("span", **{"class": "pill"})
    assert "tabindex" not in status.attrs


def test_integration_links_open_the_existing_previews():
    ways = render("components/landing/WaysInSection.tsx")
    assert {n.attrs.get("data-show") for n in ways.find_all("a", href="#win")} == {"app", "plugin"}
    for gone in ["PLUGIN_INSTALL", "<CopyButton", "InstallSheet", "startChat"]:
        assert gone not in (LANDING / "WaysInSection.tsx").read_text()


def test_the_coming_soon_badge_takes_no_click_and_no_focus():
    badge = render("components/landing/ComingSoon.tsx", {}, "ComingSoonPill")
    assert "Coming soon" in badge.text
    assert not badge.find_all("button") and not badge.find_all("a")
    assert not badge.find_all(tabindex=None)
    css = (LANDING / "ComingSoon.module.css").read_text()
    assert "cursor: default" in css and ":hover" not in css


def test_nothing_on_the_page_starts_a_chat_or_opens_the_install_sheet():
    page = (SRC / "app/(landing)/page.tsx").read_text()
    for gone in ("startChat", "InstallSheet", "isHosted", "onStart"):
        assert gone not in page, gone
    assert not (LANDING / "InstallSheet.tsx").exists()
