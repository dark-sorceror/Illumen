"""Know what made it in, as lanes: a full-width band with the head over a
card. On the card's left, each source (your rules, Claude Code's memory, a
plugin's skills, a memory plugin, something you typed and a file that never
loaded) runs down a lane in its own colour, through a line for each stage
it can reach (installed, loaded, sent, referenced), each labelled with how
many sources got there. Across every lane between loaded and sent runs the
11:24 summary: a handoff each source passes through or ends at. A lane runs
as far as its source got and ends on what happened: a tick, an empty ring,
or a cross at the summary that carries on in peach once it's put back. On
the right, each source has one line saying what happened to it, a health
check's warning where there is one, with its fix beside it. A tap on a lane
or a line traces one source at a time: its lane lights up line by line, the
others dim, and a note opens with where it came from and the facts that
show how far it got, each tagged a fact. One guess, a model's, is allowed:
it says it's a guess, shows the words it rests on, sits lighter and can be
overruled. The first time the card scrolls into view the lanes draw down,
once; with less motion they're simply there. On a phone the lanes sit over
the lines.

What it does is checked through its pure module (funnel.ts), run under node.
The component, its sheet and the page are read as text, loosely: source with
its whitespace squashed, the sheet rule by rule, by selector."""
from __future__ import annotations

import re
from pathlib import Path

from tests.node_ts import needs_node, run_ts
from tests.test_landing_motion import rules

SRC = Path(__file__).resolve().parent.parent / "frontend" / "src"
LANDING = SRC / "components" / "landing"
PAGE = SRC / "app" / "(landing)" / "page.tsx"
FUNNEL = "components/landing/funnel.ts"
REDUCE = "(prefers-reduced-motion: reduce)"
NARROW = "(max-width: 760px)"
PHONE = "(max-width: 640px)"

# The hero's subagents, as its context panel prints them.
HERO_COUNTS = {"1.9k", "420", "1.6k", "880", "1.4k", "310"}

STAGE_NAMES = ["Installed", "Loaded", "Sent", "Referenced"]


def source() -> str:
    return (LANDING / "WhereItGoes.tsx").read_text()


def sheet() -> str:
    return (LANDING / "WhereItGoes.module.css").read_text()


def squash(text: str) -> str:
    return " ".join(text.split())


def declared(selector: str, media: str = "") -> dict[str, str]:
    """What the rules naming `selector` set, as {property: value}: those in
    an @media naming `media`, or with no `media`, those outside any."""
    out: dict[str, str] = {}
    for at, selectors, body in rules(sheet()):
        if (media not in at) if media else at:
            continue
        if selector in [s.strip() for s in selectors.split(",")]:
            for name, value in re.findall(r"([\w-]+)\s*:\s*([^;]+)", body):
                out[name] = " ".join(value.split())
    return out


def sources() -> dict:
    """Every source, by id, with how far it got and where its row ends."""
    got = run_ts(FUNNEL, """
      return m.SOURCES.map((s) => ({ ...s, end: m.endOf(s) }));""")
    return {s["id"]: s for s in got}


# ---- the copy -------------------------------------------------------------

def test_the_head_explains_sources_without_claiming_causal_influence():
    from tests.landing_render import render

    tree = render("components/landing/WhereItGoes.tsx")
    (section,) = tree.find_all("section", id="where-it-goes")
    assert section.attrs["aria-labelledby"] == "where-it-goes-title"
    assert tree.find_all("h2")[0].text == "Know what made it in. And where it came from."
    assert "Context sources" in tree.text and "explicitly referenced" in tree.text
    assert "Presence alone doesn’t prove the model relied on it" in tree.text


def test_no_word_says_helper_soon_or_claims_more_than_it_shows():
    words = squash(" ".join((LANDING / name).read_text() for name in ("WhereItGoes.tsx", "funnel.ts")))
    # Where the flow-in starts isn't a claim.
    words = re.sub(r'margin: "[^"]*"', "", words)
    for claim in (r"\bhelpers?\b", r"\bsoon\b", r"\bthe first (tool|to|one)\b", r"\bfirst-ever", r"\bofficial",
                  r"\bpartner", r"\bCursor\b", r"\bCodex\b", r"\bstars?\b", r"\bsaves?\b", r"\bbloat", r"\baccura",
                  r"\beverything in context", r"\d+ ?%", r"% of", r"\bignored\b", r"\bwasted?\b"):
        assert not re.search(claim, words, flags=re.I), claim


def test_the_footnote_says_whose_names_they_are():
    text = squash(source())
    assert ("Names belong to their owners; shown to illustrate. illumen isn’t affiliated with or endorsed by any "
            "of them.") in text
    css = declared(".band .note")
    assert css["font-size"] == "var(--fs-meta)" and css["color"] == "var(--ink-3)"


def test_names_only_with_no_logos_or_marks():
    text = source()
    assert "<img" not in text and "Image" not in text and "<svg" not in text
    data = (LANDING / "funnel.ts").read_text()
    assert not re.search(r"\.(svg|png|jpe?g|webp)\b|logo|https?://", data, flags=re.I)


# ---- the stages and their counts ---------------------------------------

HEDGES = r"\b(may|might|maybe|likely|probably|perhaps|seems?|could|suggests?|guess(es|ed)?|appears?)\b"


@needs_node
def test_four_one_word_stages_left_to_right_each_with_what_it_means_for_a_screen_reader():
    got = run_ts(FUNNEL, "return m.STAGES.map((s) => [s.id, s.name, s.means]);")
    assert [name for _, name, _ in got] == STAGE_NAMES
    assert [sid for sid, _, _ in got] == ["installed", "loaded", "sent", "used"]
    text = squash(source())
    assert ("<span className={styles.stage}>{stage.name}</span> <span className={kit.sr}>: {stage.means}</span>"
            ) in text


@needs_node
def test_each_stage_counts_the_sources_that_reached_it_one_fewer_each_time():
    got = run_ts(FUNNEL, "return { n: m.counts(m.SOURCES), line: m.countsLine(m.SOURCES) };")
    assert got["n"] == [6, 5, 4, 3]
    assert got["line"] == "6 installed, 5 loaded, 4 sent, 3 referenced"
    text = squash(source())
    assert "const COUNTS = counts(SOURCES);" in text
    assert "<span className={cx(styles.count, kit.num)}>{COUNTS[i]}</span>" in text


@needs_node
def test_each_source_ends_on_one_line_saying_what_happened_to_it():
    got = run_ts(FUNNEL, "return m.SOURCES.map((s) => [s.id, s.reach, s.said, m.toneOf(s)]);")
    assert got == [
        ["claude-md", 4, "quoted in the answer", "used"],
        ["memory-md", 4, "its newest 12 lines didn’t load", "warn"],
        ["superpowers", 4, "loaded twice", "warn"],
        ["claude-mem", 3, "4 notes recalled, none referenced", "warn"],
        ["instruction", 2, "dropped by the 11:24 summary", "gone"],
        ["agents-md", 1, "skipped: CLAUDE.md is read instead", "stop"],
    ]
    text = squash(source())
    assert "<div className={cx(styles.end, TONE[tone], tone === \"gone\" && done && styles.putBack)}>" in text
    assert declared(".toneWarn")["color"] == "var(--live-ink)" and declared(".toneGone")["color"] == "var(--gone-ink)"
    assert declared(".toneStop")["color"] == "var(--ink-3)" and declared(".toneUsed")["color"] == "var(--ink-2)"


@needs_node
def test_the_rows_step_down_as_the_counts_do():
    got = run_ts(FUNNEL, "return m.ordered(m.SOURCES).map((s) => [s.id, s.reach]);")
    reaches = [r for _, r in got]
    assert reaches == sorted(reaches, reverse=True) == [4, 4, 4, 3, 2, 1]
    assert "const ROWS = ordered(SOURCES);" in squash(source())


@needs_node
def test_memory_md_loads_only_its_first_200_lines_as_claude_code_does():
    mem = sources()["memory-md"]
    assert any("Claude Code loads the first 200 lines (or 25KB)" in f for f in mem["facts"])
    assert any("lines 201 to 212, the newest" in f for f in mem["facts"])
    assert mem["fix"]["label"] == "Open at line 201"
    assert "above line 200, or trim the file" in mem["fix"]["next"]


@needs_node
def test_agents_md_is_read_only_where_there_is_no_claude_md():
    got = sources()["agents-md"]
    assert got["reach"] == 1 and got["said"] == "skipped: CLAUDE.md is read instead" and "fix" not in got
    assert "`@AGENTS.md`" in got["tip"]


@needs_node
def test_superpowers_loads_twice_and_its_track_is_drawn_double():
    sp = sources()["superpowers"]
    assert sp["copies"] == 2 and sp["said"] == "loaded twice"
    assert sp["fix"] == {"label": "Turn 6.0.3 off", "done": "6.0.3 is off here",
                         "next": "Next turn, each skill is listed once."}
    assert "(s.copies ?? 1) > 1 && styles.twice" in squash(source())
    assert declared(".twice .track")["border-inline"] == "2px solid var(--hue)"


@needs_node
def test_claude_mem_recalled_four_and_the_answer_used_none():
    got = sources()["claude-mem"]
    assert got["reach"] == 3 and len(got["held"]) == 4
    assert "none opened or quoted in the reply" in got["facts"]


@needs_node
def test_the_numbers_are_not_the_heros():
    got = run_ts(FUNNEL, "return m.SOURCES.flatMap((s) => [s.said, ...s.facts]);")
    said = " ".join(got)
    for n in HERO_COUNTS:
        assert not re.search(rf"(?<![\w.]){re.escape(n)}(?![\w.])", said), n


@needs_node
def test_the_health_checks_warn_on_the_line_itself():
    got = run_ts(FUNNEL, "return m.warnings(m.SOURCES);")
    assert got == [
        {"id": "memory-md", "said": "its newest 12 lines didn’t load"},
        {"id": "superpowers", "said": "loaded twice"},
        {"id": "claude-mem", "said": "4 notes recalled, none referenced"},
    ]
    text = squash(source())
    assert ('{s.warn && ( <> <span aria-hidden="true">⚠ </span> <span className={kit.sr}>Warning: </span> </> )}'
            ) in text


@needs_node
def test_every_piece_of_evidence_is_a_fact_labelled_so_and_none_is_hedged():
    got = run_ts(FUNNEL, "return m.SOURCES.map((s) => [s.id, s.facts, s.said]);")
    for sid, facts, said in got:
        assert facts, sid
        for words in [*facts, said]:
            assert not re.search(HEDGES, words, flags=re.I), (sid, words)
    text = squash(source())
    assert ("{s.facts.map((fact) => ( <li key={fact}> <span className={styles.fact}>Fact</span> "
            "<Code text={fact} /> </li> ))}") in text


@needs_node
def test_one_guess_says_it_is_a_guess_shows_its_quote_sits_lighter_and_can_be_overruled():
    got = run_ts(FUNNEL, """
      return { guessed: m.SOURCES.filter((s) => s.guess).map((s) => [s.id, s.guess]), overrule: m.OVERRULE };""")
    assert got["guessed"] == [["instruction", {
        "text": "With it gone, the answer may have touched the retry logic.",
        "quote": "I also shortened the retry delay in src/retry.ts.",
    }]]
    assert re.search(HEDGES, got["guessed"][0][1]["text"], flags=re.I)
    assert got["overrule"] == {"label": "Overrule", "done": "Overruled", "next": "Set aside. The facts stay."}
    text = squash(source())
    block = text[text.index("{s.guess && ("):text.index("{s.fix?.via && (")]
    assert "<span className={styles.guessTag}>A guess</span> {s.guess.text}" in block
    assert "It rests on the reply: <q>{s.guess.quote}</q>" in block
    assert "<FixButton fix={OVERRULE} done={overruled.includes(s.id)} onFix={() => overrule(s.id)} />" in block
    assert "cx(styles.guess, overruled.includes(s.id) && styles.overruled)" in block
    assert declared(".overruled .guessed")["text-decoration"] == "line-through"
    lighter = declared(".guess")
    assert lighter["color"] == "var(--ink-3)" and lighter["border"] == "1px dashed var(--line-2)"


# ---- tracing, and fixing ----------------------------------------------

@needs_node
def test_one_source_is_traced_at_a_time():
    got = run_ts(FUNNEL, """
      const a = m.toggle(null, "claude-md");
      const b = m.toggle(a, "superpowers");
      return [a, b, m.toggle(b, "superpowers")];""")
    assert got == ["claude-md", "superpowers", None]
    text = squash(source())
    assert "const tap = (id: string) => setOpen((was) => toggle(was, id));" in text
    assert ('<button type="button" className={styles.who} id={who(s.id)} aria-expanded={traced} '
            "aria-controls={note(s.id)}>") in text
    assert "onClick={(e) => onRow(e, s.id)}" in text
    assert 'if ((e.target as Element).closest("[data-keep]")) return;' in text
    assert "<div className={styles.more} id={note(s.id)} hidden={!traced} data-keep>" in text
    assert declared(".more")["display"] == "grid" and declared(".more[hidden]")["display"] == "none"
    key = text[text.index("const onKey ="):text.index("const row =")]
    assert 'e.key !== "Escape"' in key and "document.getElementById(who(was))?.focus();" in key


def test_tracing_lights_the_path_stage_by_stage_and_dims_the_rest():
    assert declared(".fig[data-tracing] .row:not([data-open])")["opacity"] == "0.45"
    assert declared(".fig[data-tracing] .lane:not([data-open])")["opacity"] == "0.35"
    assert declared(".lit")["scale"] == "1 0" and declared(".lane[data-open] .lit")["scale"] == "1 1"
    on = declared(".lane[data-open] .on")
    assert on["background"] == "var(--ink)" and on["transition-delay"] == "calc(var(--s) * 110ms)"
    text = squash(source())
    assert '"--row": `${rowDelay(n)}ms`, "--reach": s.reach, "--end": endOf(s)' in text
    # A lane takes the same tap as its line, and pointing at either tints both.
    assert "onClick={() => tap(s.id)}" in text and text.count("onMouseEnter={() => setPeek(s.id)}") == 2


def test_a_traced_note_says_where_from_and_what_shows_it():
    text = squash(source())
    start = text.index("<div className={styles.more} id={note(s.id)}")
    more = text[start:text.index("</div> </li> );", start)]
    assert more.index("<span className={styles.tag}>From</span> {s.from}") < more.index("{evidence}")
    evidence = text[text.index("const evidence ="):text.index("return ( <li", text.index("const evidence ="))]
    order = ["s.facts.map(", "s.held.map(", "{s.guess && (", "<Code text={s.fix.via} />", "<Code text={s.tip} />"]
    assert [evidence.index(part) for part in order] == sorted(evidence.index(part) for part in order)
    assert "<FixButton fix={s.fix}" not in more + evidence
    # Phone evidence starts closed, outside the row's toggle target. Its
    # key resets the disclosure when a source is closed and opened again.
    assert 'hidden={!traced} data-keep' in more
    assert '<details className={styles.phoneEvidence} key={traced ? "expanded" : "collapsed"}>' in more
    assert '<summary>View evidence</summary>' in more


def test_every_fix_sits_beside_its_line_with_no_tap_needed():
    text = squash(source())
    end = text[text.index("<div className={cx(styles.end"):text.index("<div className={styles.more}")]
    assert ("{s.fix && ( <span className={styles.put} data-keep> "
            "<FixButton fix={s.fix} done={done} onFix={() => fix(s.id)} />") in end
    assert declared(".end")["display"] == "flex" and declared(".end .next")["flex-basis"] == "100%"


@needs_node
def test_put_back_sits_on_the_dropped_row():
    got = sources()["instruction"]
    assert got["dropped"] is True and got["reach"] == 2
    assert got["fix"] == {"label": "Put back", "done": "Put back", "next": "Claude reads it with your next message.",
                          "via": "In Claude Code, the plugin’s `/illumen-forgot restore` does this."}
    text = squash(source())
    assert "return putBack ? styles.back : styles.gone;" in text
    assert '[styles.gone]: "✗"' in text and '[styles.back]: "↩"' in text
    assert declared(".gone")["background"] == "var(--gone)" and declared(".putBack")["color"] == "var(--ink-2)"


@needs_node
def test_a_fix_is_made_once_and_keeps_its_place():
    got = run_ts(FUNNEL, """
      const once = m.withFix([], "superpowers");
      return [once, m.withFix(once, "superpowers"), m.withFix(once, "instruction")];""")
    assert got == [["superpowers"], ["superpowers"], ["superpowers", "instruction"]]
    text = squash(source())
    fix = text[text.index("function FixButton("):text.index("function nodeOf(")]
    assert "aria-disabled={done || undefined}" in fix and "onClick={done ? undefined : onFix}" in fix
    assert "{done ? `✓ ${fix.done}` : fix.label}" in fix
    assert '<span className={styles.next} role="status"> {done ? fix.next : ""} </span>' in fix
    assert declared('.fix[aria-disabled="true"]')["cursor"] == "default"


@needs_node
def test_how_far_each_got_is_said_to_a_screen_reader():
    got = run_ts(FUNNEL, "return m.SOURCES.map((s) => m.reachLine(s));")
    assert got == [
        "Installed, loaded, sent and referenced.",
        "Installed, loaded, sent and referenced.",
        "Installed, loaded, sent and referenced.",
        "Installed, loaded and sent; not referenced.",
        "Installed and loaded; not sent.",
        "Installed; not loaded.",
    ]
    text = squash(source())
    assert "<span className={kit.sr}>{reachLine(s)} </span>" in text
    # The lanes are drawn for the eye; the lines beside them say it all aloud.
    assert '<div className={styles.field} aria-hidden="true">' in text


# ---- the flow-in --------------------------------------------------------

@needs_node
def test_the_flow_in_draws_row_by_row_and_takes_under_two_seconds():
    got = run_ts(FUNNEL, """
      const rows = m.ordered(m.SOURCES);
      return { total: m.flowMs(rows), rows: rows.map((s, n) => [m.rowDelay(n), m.endDelay(n, s), m.endOf(s)]),
               row: m.ROW_MS, stage: m.STAGE_MS, pop: m.POP_MS };""")
    assert 1200 <= got["total"] <= 2000
    for n, (start, end, at) in enumerate(got["rows"]):
        assert start == n * got["row"] and end == start + at * got["stage"]
    assert got["total"] == max(end for _, end, _ in got["rows"]) + got["pop"]
    text = squash(source())
    assert "const FLOW_MS = flowMs(ROWS);" in text
    assert '"--stage": `${STAGE_MS}ms`, "--pop": `${POP_MS}ms`' in text


def test_the_rows_flow_in_once_when_the_figure_scrolls_into_view():
    text = squash(source())
    hook = text[text.index("function useFlowOnce("):text.index("function Code(")]
    assert "useInView(fig, { once: true," in hook
    assert 'if (seen && flow === "armed") setFlow("play");' in hook
    assert 'const done = setTimeout(() => setFlow("rest"), FLOW_MS);' in hook and "clearTimeout(done)" in hook
    assert "data-flow={flow}" in text and "ref={figRef}" in text
    assert declared('.fig[data-flow="armed"] .track')["scale"] == "1 0"
    assert declared('.fig[data-flow="armed"] .end')["opacity"] == "0"
    track = declared('.fig[data-flow="play"] .track')["animation"]
    assert track == "fn-draw calc(var(--to) * var(--stage)) linear var(--row) both"
    end = declared('.fig[data-flow="play"] .end')["animation"]
    assert end.startswith("fn-pop var(--pop) cubic-bezier(0.3, 1.5, 0.5, 1) "
                          "calc(var(--row) + var(--end) * var(--stage)")


def test_with_reduced_motion_the_rows_are_simply_there():
    moving = [sel.strip() for at, sels, body in rules(sheet()) if not at and "animation" in body
              for sel in sels.split(",")]
    assert moving
    for sel in moving:
        assert declared(sel, REDUCE).get("animation") == "none", sel
    for sel in (".row", ".lane", ".lit", ".node", ".lane[data-open] .on", ".fix"):
        assert declared(sel, REDUCE).get("transition") == "none", sel
    assert declared('.fig[data-flow="armed"] .track', REDUCE)["scale"] == "1 1"
    assert declared('.fig[data-flow="armed"] .end', REDUCE)["opacity"] == "1"


# ---- the card -------------------------------------------------------------

@needs_node
def test_the_summary_is_a_handoff_across_every_lane_between_loaded_and_sent():
    got = run_ts(FUNNEL, """
      return { handoff: m.HANDOFF, line: m.HANDOFF_LINE, lines: m.STAGES.map((_, i) => m.lineOf(i)),
               lanes: m.ordered(m.SOURCES).map((s) => [s.id, m.runsTo(s), m.endOf(s)]) };""")
    assert got["handoff"]["after"] == 1 and got["handoff"]["name"] == "11:24 summary"
    assert got["line"] == 2 and got["lines"] == [0, 1, 3, 4]
    # Each lane runs as far as its source got; the dropped one ends at the summary.
    assert got["lanes"] == [
        ["claude-md", 4, 4], ["memory-md", 4, 4], ["superpowers", 4, 4],
        ["claude-mem", 3, 4], ["instruction", 2, 2], ["agents-md", 0, 1],
    ]
    text = squash(source())
    assert "{i === HANDOFF.after && (" in text
    assert "<span className={styles.stage}>{HANDOFF.name}</span> <span className={kit.sr}>: {HANDOFF.means}</span>" in text
    assert declared(".handoff .stage")["color"] == "var(--live-ink)"


def test_each_lane_runs_down_through_the_lines_in_its_own_colour():
    text = squash(source())
    assert '"--hue": HUE[s.lane], "--row": `${rowDelay(n)}ms`, "--to": runsTo(s), "--end": endOf(s)' in text
    assert "{ROWS.map(lane)}" in text and "{ROWS.map(row)}" in text
    hues = text[text.index("const HUE"):text.index("const vars")]
    assert all(f'"var(--c-{t})"' in hues for t in ("instr", "tools", "summary", "work", "you"))
    assert declared(".track")["height"] == "calc(var(--to) * var(--gap))"
    assert declared(".node")["top"] == "calc(var(--head) + var(--at) * var(--gap))"
    assert declared(".field")["grid-template-columns"] == "repeat(6, minmax(0, 1fr))"
    # Each row's swatch is its lane's colour.
    assert '<i className={styles.swatch} aria-hidden="true" />' in text
    assert declared(".swatch")["background"] == "var(--hue)"
    assert declared(".after")["visibility"] == "hidden"
    assert declared(".used")["background"] == "var(--ok)" and "box-shadow" in declared(".stop")


def test_put_back_it_carries_on_past_the_summary_in_peach():
    text = squash(source())
    assert "{s.dropped && done && <i className={styles.carry} />}" in text
    assert "return s.dropped && i === s.reach ? HANDOFF_LINE : lineOf(i);" in text
    assert '{tone === "gone" && done ? "put back" : s.short}' in text
    assert declared(".carry")["border-left"] == "2px dashed var(--live)"
    assert declared(".back")["background"] == "var(--live)"


def test_context_sources_continues_the_same_surface_as_personalization():
    band = declared(".band")
    assert band["background"] == "transparent"
    assert "border-block" not in band and "box-shadow" not in band
    assert 'id="where-it-goes"' in source()
    assert declared(".fig")["background"] == "var(--surface)"


def test_the_sheet_uses_the_pages_tokens_only_so_dark_follows_them():
    css = re.sub(r"/\*.*?\*/", "", sheet(), flags=re.S)
    assert not re.search(r"rgba?\(|hsla?\(|#[0-9a-fA-F]{3,8}\b", css)
    assert "prefers-color-scheme" not in css
    for token in ("var(--surface)", "var(--ink)", "var(--ink-3)", "var(--ok)", "var(--gone)",
                  "var(--gone-ink)", "var(--live-ink)"):
        assert token in css, token


# ---- on a phone -----------------------------------------------------------

def test_on_a_phone_the_lanes_sit_over_the_lines():
    assert declared(".board")["grid-template-columns"] == "minmax(0, 1fr) minmax(0, 0.95fr)"
    assert declared(".board", NARROW)["grid-template-columns"] == "minmax(0, 1fr)"
    # The lanes keep their colours and lose their names, which each line's swatch carries.
    hidden = declared(".laneName", NARROW)
    assert hidden["display"] == "none" and declared(".short", NARROW)["display"] == "none"
    lanes = declared(".lanes", NARROW)
    assert lanes["--labels"] == "76px" and lanes["--gap"] == "44px"


def test_nothing_is_wider_than_a_320_screen():
    for part in (".name", ".kind", ".end", ".more"):
        assert declared(part).get("overflow-wrap") == "anywhere", part
    assert declared(".who")["min-width"] == "0"
    css = re.sub(r"/\*.*?\*/", "", sheet(), flags=re.S)
    for name, value in re.findall(r"(?<![\w-])((?:min-)?width|--src|--rail)\s*:\s*([^;]+);", css):
        for px in re.findall(r"(\d+)px", value):
            assert int(px) <= 288, (name, value)
    assert declared(".fig", PHONE)["border-radius"] == "var(--r-lg)"


def test_context_sources_follows_personalization_and_precedes_integrations():
    page = PAGE.read_text()
    assert page.count("<WhereItGoes />") == 1
    assert (
        page.index("<StorySection />")
        < page.index("<ItLearns />")
        < page.index("<WhereItGoes />")
        < page.index("<WaysIn />")
    )


def test_the_receipt_is_gone_and_nothing_imports_it():
    assert not (LANDING / "receipt.ts").exists()
    used = [p.name for folder in (SRC / "components", SRC / "app", SRC / "lib") for p in folder.rglob("*.ts*")
            if re.search(r"""from ["'][./@\w-]*receipt["']""", p.read_text())]
    assert used == []
    text = source()
    for gone in ("RECEIPT", "feedFrames", "usePrintOnce", "styles.paper", "styles.printer", "barcode"):
        assert gone not in text, gone


def test_the_switches_and_the_subagent_bars_are_gone_with_their_data():
    for name in ("contextLibs.ts", "contextFlow.ts"):
        assert not (LANDING / name).exists(), name
    used = [p.name for folder in (SRC / "components", SRC / "app", SRC / "lib") for p in folder.rglob("*.ts*")
            if re.search(r"contextLibs|contextFlow", p.read_text())]
    assert used == []
    text = source()
    for gone in ('role="switch"', "A slice goes out", "barShare", "styles.libs", "styles.subs"):
        assert gone not in text, gone


def test_the_one_click_away_section_and_the_old_libraries_are_gone():
    page = PAGE.read_text()
    for name in ("Quiet", "Libraries"):
        assert name not in page, name
    for name in ("Quiet.tsx", "Quiet.module.css", "quietLayers.ts", "Libraries.tsx", "Libraries.module.css"):
        assert not (LANDING / name).exists(), name


def test_the_landing_calls_them_subagents_as_claude_code_does():
    # The demo's story reads one file whose path has the word; nothing else
    # on the landing, shown or in its code, says "helper".
    folders = (SRC / "components" / "landing", SRC / "app" / "(landing)")
    files = [p for folder in folders for p in sorted(folder.glob("*")) if p.suffix in {".ts", ".tsx", ".css"}]
    files.append(SRC / "lib" / "landing.ts")
    left = [f"{p.name}:{n}" for p in files
            for n, line in enumerate(p.read_text().splitlines(), 1)
            if re.search(r"helper", line.replace("test/helpers/clock.ts", ""), flags=re.I)]
    assert left == []
