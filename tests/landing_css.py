"""Read a stylesheet as rules, for the landing tests that check its CSS as
text (the frontend has no test runner)."""
from __future__ import annotations


def decls(body: str) -> dict[str, str]:
    out = {}
    for part in body.split(";"):
        if ":" in part:
            name, value = part.split(":", 1)
            out[name.strip().lower()] = " ".join(value.split())
    return out


def css_rules(css: str, at: str = "") -> list[tuple[str, list[str], dict[str, str]]]:
    """(the at-rules it sits in, its selectors, its declarations) for each
    rule in a sheet, braces matched and whitespace evened out."""
    out, i = [], 0
    while (brace := css.find("{", i)) >= 0:
        head = " ".join(css[i:brace].split())
        depth, j = 1, brace + 1
        while depth:
            depth += {"{": 1, "}": -1}.get(css[j], 0)
            j += 1
        body = css[brace + 1:j - 1]
        if head.startswith("@"):
            out += css_rules(body, f"{at} {head}".strip())
        else:
            out.append((at, [" ".join(s.split()) for s in head.split(",")], decls(body)))
        i = j
    return out
