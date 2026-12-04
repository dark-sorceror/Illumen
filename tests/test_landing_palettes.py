"""The palette keeps secondary text readable on every surface."""
import re
from pathlib import Path

CSS = (Path(__file__).resolve().parent.parent / "frontend/src/app/(landing)/globals.css").read_text()


def luminance(color):
    values = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in values]
    return sum(c * w for c, w in zip(linear, (.2126, .7152, .0722)))


def test_text_has_aa_contrast_on_all_production_surfaces():
    tokens = dict(re.findall(r"(--[\w-]+): (#[0-9a-f]{6});", CSS))
    for bg in ("--paper", "--paper-2", "--surface"):
        for fg in ("--ink", "--ink-2", "--ink-3", "--live-ink", "--gone-ink"):
            a, b = sorted((luminance(tokens[bg]), luminance(tokens[fg])))
            assert (b + .05) / (a + .05) >= 4.5, (bg, fg)
