"""How it works: the context as one object (story.ts, run under node, and
the section that draws it), read whole, then inspected, fixed and checked.
The chat is the hero's, on your own key; the counts add up, how full it is
follows from them, each step's state is consistent with the one before, the
fix illumen suggests is labelled a judgment and quotes what it rests on, the
cache line sits where the first edit is, the next turn carries the edits and
its work is checked, and the words are the section's own."""
from __future__ import annotations

import re
from pathlib import Path

from tests.node_ts import needs_node, run_ts
from tests.test_landing_motion import rules

S = "components/landing/story.ts"
SRC = Path(__file__).resolve().parent.parent / "frontend" / "src"
LANDING = SRC / "components" / "landing"
TOKENS = (SRC / "app" / "(landing)" / "globals.css").read_text() + (SRC / "app" / "(landing)" / "page.module.css").read_text()
STORY = LANDING / "StorySection.tsx"
CSS = LANDING / "StorySection.module.css"
HOOKS = LANDING / "storyHooks.ts"


def css_rules(selector: str) -> list[tuple[str, str]]:
    """(the @media it sits in, its declarations) for each rule that names
    `selector` exactly."""
    return [(media, decls) for media, sels, decls in rules(CSS.read_text())
            if selector in [s.strip() for s in sels.split(",")]]


@needs_node
def test_the_four_steps_inspect_fix_and_check_one_editable_request():
    got = run_ts(S, "return m.STEPS;")
    assert [s["t"] for s in got] == [
        "See the whole request.",
        "Inspect it.",
        "Fix it.",
        "Check it.",
    ]
    assert "context assembled for one turn" in got[0]["s"]
    assert "you decide" in got[2]["s"]
    assert "In this example" in got[3]["s"] and "all ten test runs pass" in got[3]["s"]


@needs_node
def test_each_step_s_words_stay_short():
    for title, said in run_ts(S, "return m.STEPS.map(s=>[s.t,s.s]);"):
        assert len(title.split()) <= 5
        assert len(said.split()) <= 40


@needs_node
def test_step_one_names_the_request_parts_without_denying_memory():
    first = run_ts(S, "return m.STEPS[0].s;")
    for part in ["Rules", "tools", "memories", "files", "conversation carried forward"]:
        assert part in first
    assert "no memory" not in first.lower()


@needs_node
def test_the_parts_are_the_flaky_upload_test_chat_in_reading_order():
    parts = run_ts(S, "return m.PARTS;")
    assert [p["id"] for p in parts] == ["instr", "tools", "summary", "runs", "you", "retry", "test"]
    assert [p["label"] for p in parts] == ["Instructions", "Tools", "Summary", "Its work", "Your message",
                                           "src/retry.ts", "upload.test.ts"]
    for p in parts:
        assert p["label"].strip() and p["note"].strip(), p["id"]
        assert isinstance(p["tokens"], int) and p["tokens"] > 0, p["id"]
        # A context hue the page defines, in light and dark alike.
        assert re.fullmatch(r"--c-[a-z]+", p["hue"]), p["id"]
        assert f"{p['hue']}:" in TOKENS, p["hue"]


def test_the_chat_is_the_hero_s():
    # The hero's chat, by its own name and files.
    story = STORY.read_text()
    assert "Flaky upload test" in (LANDING / "AppDrawing.tsx").read_text()
    assert "The flaky upload test chat, on your Anthropic key" in story
    assert "The flaky upload test chat’s context, drawn" in story


def test_the_chat_runs_on_your_key_where_every_edit_shown_can_be_made():
    # Taking a part out can't happen inside a running Claude Code session,
    # so the chat is never captioned as one.
    for path in (STORY, LANDING / "story.ts"):
        text = path.read_text()
        assert "in Claude Code" not in text, path.name
        assert "newsletter" not in text.lower() and "Priya" not in text, path.name


def test_the_story_never_offers_to_put_back_what_a_summary_dropped():
    # Putting back what a summary dropped works only where the app reads a
    # coding agent's own summary (Claude Code, Codex), not on your key, so
    # shaping a key chat never shows or says it: not in the steps, the rows,
    # what a screen reader hears, the styles or the comments.
    for path in (STORY, CSS, LANDING / "story.ts", HOOKS):
        text = path.read_text()
        for said in ("put back", "puts back", "putting back", "what a summary dropped", "what the summary dropped"):
            assert said not in text.lower(), (path.name, said)
        for name in ("DROPPED", "styles.dropped", "styles.back", ".dropped", ".back ", "r.back", "styles.held"):
            assert name not in text, (path.name, name)


@needs_node
def test_the_numbers_are_the_story_s_own_not_the_hero_s():
    tokens = run_ts(S, "return m.PARTS.map((p) => p.tokens);")
    from_story = run_ts("lib/landing.ts", "return input.map((n) => m.tokensText(n));", tokens)
    # The hero's island and panel say "Instructions 9.4k · Tools 6.8k".
    assert from_story[:2] != ["9.4k", "6.8k"]
    assert "9.4k" not in from_story and "6.8k" not in from_story
    # Nor are its subagents' sizes here.
    for n in ("1.9k", "1.6k", "1.4k", "420", "880", "310"):
        assert n not in from_story, n


@needs_node
def test_how_full_it_is_follows_from_the_tokens_and_the_window():
    got = run_ts(S, """return { window: m.WINDOW, all: m.fullness(m.PARTS),
      none: m.fullness([]), half: m.fullness([{ tokens: m.WINDOW / 2 }]),
      sum: m.PARTS.reduce((n, p) => n + p.tokens, 0) };""")
    assert got["window"] == 200_000
    assert got["all"]["tokens"] == got["sum"] == 27_609
    assert got["all"]["pct"] == round(got["sum"] / got["window"] * 100) == 14
    assert got["none"] == {"tokens": 0, "pct": 0}
    assert got["half"]["pct"] == 50


@needs_node
def test_every_step_counts_exactly_the_rows_it_shows():
    states = run_ts(S, """const out = [];
      for (let step = 0; step < m.STEPS.length; step++)
        for (let made = 0; made <= m.MOVES.length; made++) out.push([step, made, m.stateAt(step, made)]);
      return out;""")
    order = [r["id"] for r in states[0][2]["rows"]]
    for step, made, st in states:
        shown = [r for r in st["rows"] if r["shown"]]
        counted = [r for r in st["rows"] if r["in"]]
        assert st["tokens"] == sum(r["tokens"] for r in counted), (step, made)
        assert st["pct"] == round(st["tokens"] / 200_000 * 100), (step, made)
        # Seven parts, and six once its work is taken out: the card gives the
        # room it took to the tray (test_landing_story_scroll.py), so it keeps
        # its height.
        took = step >= 2 and made >= 1
        assert len(shown) == (6 if took else 7), (step, made)
        # Nothing is counted that isn't drawn, and nothing drawn isn't counted.
        assert counted == shown, (step, made)
        # Every row the figure draws, in the same order at every step.
        assert [r["id"] for r in st["rows"]] == order, (step, made)


@needs_node
def test_step_one_is_the_whole_object_and_inspect_it_sizes_it_and_shows_the_line_it_quoted():
    one, two, reply = run_ts(S, "return [m.stateAt(0), m.stateAt(1), m.REPLY];")
    parts = run_ts(S, "return m.PARTS.map((p) => p.id);")
    assert [r["id"] for r in one["rows"] if r["shown"]] == parts
    flags = ("sized", "drew", "quoted", "out", "cited", "rewritten", "changed", "next")
    assert not any(r[f] for r in one["rows"] for f in flags)
    assert one["drew"] == [] and one["edits"] is None and one["turns"] is None
    assert one["suggestion"] is None and two["suggestion"] is None
    assert not any(r["cited"] for r in two["rows"])
    # Inspect it: the same object, every part sized, two lit, and the one the
    # answer quoted showing the line it quoted.
    assert two["tokens"] == one["tokens"]
    assert all(r["sized"] for r in two["rows"])
    lit = [r["id"] for r in two["rows"] if r["drew"]]
    assert lit == ["retry", "test"] and sorted(two["drew"]) == sorted(lit)
    assert [r["id"] for r in two["rows"] if r["quoted"]] == [reply["from"]["id"]] == ["test"]
    assert reply["from"]["line"] == 41
    # The receipt names the parts it drew on as files; the quote is code.
    by_id = {r["id"]: r for r in two["rows"]}
    for d in reply["drew"]:
        assert by_id[d["id"]]["drew"] and by_id[d["id"]]["label"].endswith(d["file"]), d
    assert reply["quote"] == "setTimeout(r, 200)"
    assert reply["lead"].strip() and reply["rest"].strip()


@needs_node
def test_fixing_takes_one_part_out_then_rewrites_the_summary():
    two, three, out, rewrite, edits = run_ts(S, "return [m.stateAt(1), m.stateAt(2), m.OUT, m.REWRITE, m.EDITS];")
    assert edits == ["out", "rewrite"]
    rows = {r["id"]: r for r in three["rows"]}
    before = {r["id"]: r for r in two["rows"]}
    taken = rows[out]
    assert out == "runs" and taken["out"] and not taken["in"] and not taken["shown"]
    # Rewritten: its words change, its size doesn't.
    changed = rows[rewrite["id"]]
    assert rewrite["id"] == "summary" and changed["rewritten"] and changed["in"]
    assert changed["note"] == rewrite["note"] != before["summary"]["note"]
    assert changed["tokens"] == before["summary"]["tokens"]
    assert [r["id"] for r in three["rows"] if r["rewritten"]] == ["summary"]
    # Nothing else is taken out, and nothing new comes in: the rest are the
    # parts it read before, as they were.
    assert [r["id"] for r in three["rows"] if r["shown"]] == [r["id"] for r in two["rows"] if r["id"] != out]
    for r in three["rows"]:
        if r["id"] not in (out, rewrite["id"]):
            assert {k: r[k] for k in ("label", "note", "tokens", "in")} == {
                k: before[r["id"]][k] for k in ("label", "note", "tokens", "in")}, r["id"]
    # The ring drops by what was taken out, and that is what it frees.
    assert three["tokens"] == two["tokens"] - taken["tokens"] == 15_009
    assert three["edits"]["frees"] == taken["tokens"] == 12_600
    assert (two["pct"], three["pct"]) == (14, 8)
    # Nothing is lit or quoted once the suggestion is used, and nothing else
    # changes: nothing is marked as the next turn's until it is sent.
    assert three["drew"] == [] and not any(r["drew"] or r["quoted"] or r["cited"] for r in three["rows"])
    assert not any(r["changed"] or r["next"] for r in three["rows"])
    for key in ("pinned", "carry"):
        assert all(key not in r for r in three["rows"]), key


@needs_node
def test_fixing_makes_three_moves_two_of_them_edits_and_all_of_them_at_rest():
    moves, edits = run_ts(S, "return [m.MOVES, m.EDITS];")
    assert moves == ["out", "suggest", "rewrite"] and edits == ["out", "rewrite"]
    states = run_ts(S, "return [0, 1, 2, 3].map((n) => m.stateAt(2, n));")
    made = [(st["edits"]["made"], [r["id"] for r in st["rows"] if r["out"]],
             [r["id"] for r in st["rows"] if r["rewritten"]], st["suggestion"]) for st in states]
    # None; then its work taken out; then illumen's suggestion, waiting, with
    # nothing more changed; then the suggestion used and the summary rewritten.
    assert made == [(0, [], [], None), (1, ["runs"], [], None), (1, ["runs"], [], "open"),
                    (2, ["runs"], ["summary"], "used")]
    # At rest, and past the last move, it is all of them: the suggestion shows
    # as used. The next turn is sent with them made, and its cache line stays
    # where it was as it goes.
    rest = run_ts(S, "return [m.stateAt(2), m.stateAt(2, 9), m.stateAt(3)];")
    assert rest[0] == rest[1] == states[3]
    assert rest[2]["suggestion"] == "used"
    after, fixed = rest[2]["edits"], states[3]["edits"]
    assert (after["made"], after["frees"]) == (fixed["made"], fixed["frees"])
    assert {k: after["cut"][k] for k in ("at", "index", "cached")} == {
        k: fixed["cut"][k] for k in ("at", "index", "cached")}
    # Nothing is made before Fix it.
    assert run_ts(S, "return m.stateAt(1, 3).edits;") is None
    assert run_ts(S, "return m.stateAt(1, 3).suggestion;") is None


@needs_node
def test_illumen_suggests_the_rewrite_as_a_judgment_quoting_both_passages():
    sug, reply, rewrite, parts = run_ts(S, "return [m.SUGGESTION, m.REPLY, m.REWRITE, m.PARTS];")
    notes = {p["id"]: p["note"] for p in parts}
    # Labelled as what it is: a judgment, not a fact read from the chat.
    assert sug["kind"] == "a judgment"
    # It rests on two passages, each quoted from the part it's in: the
    # summary's own words, and the line of the test the last answer quoted.
    first, second = sug["rests"]
    assert [q["id"] for q in sug["rests"]] == ["summary", "test"]
    assert first["words"] == "flake is in uploader.ts" and "line" not in first
    assert "uploader.ts" in notes["summary"] and "uploader.ts" in first["claim"]
    assert (second["line"], second["words"]) == (reply["from"]["line"], reply["quote"]) == (41, "setTimeout(r, 200)")
    assert second["id"] == reply["from"]["id"] and "timer" in second["claim"]
    # Its two halves read as one judgment: what the summary says, but what
    # the test shows. And the rewrite it offers sets the summary right.
    assert first["claim"][0].isupper() and second["claim"].startswith("but ")
    assert rewrite["id"] == "summary" and "timer" in rewrite["note"] and "uploader" not in rewrite["note"]


@needs_node
def test_the_suggestion_changes_nothing_until_it_is_used():
    took, waits, used = run_ts(S, "return [1, 2, 3].map((n) => m.stateAt(2, n));")
    keys = ("id", "label", "note", "tokens", "shown", "in", "out", "rewritten")
    assert [[r[k] for k in keys] for r in waits["rows"]] == [[r[k] for k in keys] for r in took["rows"]]
    assert waits["tokens"] == took["tokens"] and waits["edits"] == took["edits"]
    # While it waits, the two parts it quotes are lit; once used, neither is.
    assert [r["id"] for r in waits["rows"] if r["cited"]] == ["summary", "test"]
    assert not any(r["cited"] for r in took["rows"] + used["rows"])


@needs_node
def test_the_cache_line_goes_in_at_the_first_row_read_again_and_moves_up_with_the_rewrite():
    cuts = run_ts(S, "return [1, 3].map((n) => m.stateAt(2, n));")
    shown = [[r["id"] for r in st["rows"] if r["shown"]] for st in cuts]
    took, wrote = (st["edits"]["cut"] for st in cuts)
    # The suggestion, waiting, leaves it where taking out its work put it.
    assert run_ts(S, "return m.stateAt(2, 2).edits.cut;") == took
    # Taking out its work: the line goes in where it was, on the row after it,
    # which folds up into its place.
    assert took["at"] == "you" and shown[0][took["index"]] == "you" and took["index"] == 3
    assert took["cached"] == 3_900 + 5_300 + 2_400 == 11_600
    assert took["reread"] == 9 + 1_100 + 2_300 == 3_409
    # Rewriting the summary, earlier, moves it up a row: its rules and tools
    # stay cached; from the summary on, it is all read again.
    assert wrote["at"] == "summary" and wrote["index"] == 2 == took["index"] - 1
    assert wrote["cached"] == 3_900 + 5_300 == 9_200
    assert wrote["reread"] == 2_400 + 9 + 1_100 + 2_300 == 5_809
    for st in cuts:
        cut = st["edits"]["cut"]
        assert cut["cached"] + cut["reread"] == st["tokens"]
    # Nothing changed, nothing is read again.
    assert run_ts(S, "return m.cutOf(m.stateAt(1).rows);") == {"at": None, "index": 7, "cached": 27_609, "reread": 0}


@needs_node
def test_cut_of_finds_the_first_change_wherever_it_is():
    got = run_ts(S, """const base = m.stateAt(1).rows;
      const edit = (changes) => base.map((r) => ({ ...r, ...(changes[r.id] || {}) }));
      const gone = { out: true, shown: false, in: false };
      return [
        m.cutOf(edit({ instr: { rewritten: true } })),
        m.cutOf(edit({ test: { rewritten: true } })),
        m.cutOf(edit({ test: gone })),
        m.cutOf(edit({ tools: gone, retry: { rewritten: true } })),
        m.cutOf(edit({ you: gone, retry: gone })),
      ];""")
    first, last, end, both, two_out = got
    # A rewrite at the top reads it all again; one at the end, only it.
    assert first == {"at": "instr", "index": 0, "cached": 0, "reread": 27_609}
    assert last == {"at": "test", "index": 6, "cached": 25_309, "reread": 2_300}
    # Taking out the last part leaves nothing after it to read again.
    assert end == {"at": None, "index": 6, "cached": 25_309, "reread": 0}
    # The earliest change sets the line, whatever comes after it.
    assert both == {"at": "summary", "index": 1, "cached": 3_900, "reread": 27_609 - 3_900 - 5_300}
    # Two parts out in a row: the line falls on the first row after both.
    assert two_out == {"at": "test", "index": 4, "cached": 3_900 + 5_300 + 2_400 + 12_600, "reread": 2_300}


@needs_node
def test_the_tray_reads_what_fixing_frees_and_re_reads():
    # What the tray says, move by move, as tokensText writes it: the
    # suggestion, waiting, changes neither; its rewrite reads more again.
    states = run_ts(S, "return [1, 2, 3].map((n) => m.stateAt(2, n).edits);")
    numbers = [n for e in states for n in (e["frees"], e["cut"]["reread"])]
    said = run_ts("lib/landing.ts", "return input.map((n) => m.tokensText(n));", numbers)
    assert said == ["13k", "3.4k", "13k", "3.4k", "13k", "5.8k"]
    # The same numbers, worked by hand: its ten runs freed, and from the
    # summary on (2.4k, 9, 1.1k and 2.3k) read again.
    assert numbers[-2:] == [12_600, 2_400 + 9 + 1_100 + 2_300]


@needs_node
def test_checking_it_sends_the_next_turn_with_the_edits_made():
    three, four, nxt, turn = run_ts(S, "return [m.stateAt(2), m.stateAt(3), m.NEXT, m.TURN];")
    assert turn == 8 and nxt["n"] == 9
    rows = {r["id"]: r for r in four["rows"]}
    before = {r["id"]: r for r in three["rows"]}
    # The edits carry over: the same rows shown, its work still out, the
    # summary still saying what it was rewritten to.
    keys = ("id", "shown", "in", "out", "rewritten")
    assert [[r[k] for k in keys] for r in four["rows"]] == [[r[k] for k in keys] for r in three["rows"]]
    assert rows["summary"]["note"] == before["summary"]["note"] == "blames the test’s timer"
    # The rewritten summary, and only it, is marked as changed since turn 8,
    # and it is in the request.
    assert [r["id"] for r in four["rows"] if r["changed"]] == ["summary"]
    assert rows["summary"]["in"] and rows["summary"]["shown"]
    # Your new message, and the files read at turn 8, still in it.
    assert rows["you"]["note"] == "“Fix it.”" and rows["you"]["tokens"] == 3
    assert rows["retry"]["note"] == rows["test"]["note"] == "read at turn 8"
    assert sorted(r["id"] for r in four["rows"] if r["next"]) == sorted(nxt["parts"]) == ["retry", "test", "you"]
    for r in four["rows"]:
        if not r["next"] and r["id"] != "summary":
            assert {k: r[k] for k in ("label", "note", "tokens")} == {
                k: before[r["id"]][k] for k in ("label", "note", "tokens")}, r["id"]
    # Nothing is quoted, and nothing says "this turn" of what an earlier
    # turn read.
    assert not any(r["quoted"] for r in four["rows"])
    assert not any("this turn" in r["note"] for r in four["rows"] if r["shown"])
    # The ring counts the request it sends.
    assert four["tokens"] == sum(r["tokens"] for r in four["rows"] if r["in"]) == 15_003
    assert four["pct"] == 8


@needs_node
def test_check_it_checks_the_fix_two_ways():
    # In the request: the rewritten summary, marked as changed since turn 8,
    # and the answer drawing on it. In the work: the test the answer fixed,
    # run ten times again as at turn 7, passing every run.
    four, nxt, parts = run_ts(S, "return [m.stateAt(3), m.NEXT, m.PARTS];")
    assert [r["id"] for r in four["rows"] if r["changed"]] == ["summary"] and "summary" in four["drew"]
    assert nxt["ran"] == {"file": "upload.test.ts", "passed": 10, "runs": 10}
    labels = {p["id"]: p["label"] for p in parts}
    assert nxt["ran"]["file"] in [labels[d["id"]] for d in nxt["drew"]]
    assert "the suite, run ten times" in {p["id"]: p["note"] for p in parts}["runs"]
    story = STORY.read_text()
    assert "{NEXT.ran.file}: passes {NEXT.ran.passed} of {NEXT.ran.runs} runs" in story
    # The answer, then what it drew on, then how the test ran, then the record.
    panel = story[story.index("styles.check, step === 3"):]
    order = [panel.index(s) for s in ("{NEXT.said}", "{NEXT.drew.map(", "{NEXT.ran.file}", "turns on record")]
    assert order == sorted(order)
    ran = " ".join(d for m, d in css_rules(".ran svg") if not m)
    assert "color: var(--ok)" in ran
    assert "white-space: nowrap" in " ".join(d for m, d in css_rules(".ran") if not m)


@needs_node
def test_the_next_answer_draws_on_the_rewritten_summary_and_the_test():
    four, nxt, parts = run_ts(S, "return [m.stateAt(3), m.NEXT, m.PARTS];")
    labels = {p["id"]: p["label"] for p in parts}
    # Lit in the card, and named in its receipt as the rows name them.
    assert [d["id"] for d in nxt["drew"]] == four["drew"] == ["summary", "test"]
    assert [r["id"] for r in four["rows"] if r["drew"]] == ["summary", "test"]
    for d in nxt["drew"]:
        assert d["name"] == labels[d["id"]], d
    # An answer about fixing the timer, the one the summary now blames.
    assert "timer" in nxt["said"] and nxt["said"].strip() == nxt["said"]


@needs_node
def test_the_record_ends_with_the_next_turn_and_matches_the_parts():
    turns, parts, four = run_ts(S, "return [m.TURNS, m.PARTS, m.stateAt(3)];")
    assert [t["n"] for t in turns] == list(range(1, len(turns) + 1))
    assert four["turns"] == turns and len(turns) == 9
    # Turn 8 is the object the figure starts from; turn 9 is what Check it
    # sends, part for part.
    assert turns[7]["parts"] == {p["id"]: p["tokens"] for p in parts}
    assert turns[8]["parts"] == {r["id"]: r["tokens"] for r in four["rows"] if r["in"]}
    assert "Turn {TURN}: it reads all seven" in STORY.read_text()
    for t in turns:
        assert sum(t["parts"].values()) <= 200_000, t["n"]
    # The summary stands in for turns 1 to 6: it is read from turn 7, and
    # the chat it read before then was larger by far.
    first = next(t["n"] for t in turns if "summary" in t["parts"])
    assert first == 7
    assert sum(turns[first - 2]["parts"].values()) > 4 * sum(turns[first - 1]["parts"].values())


@needs_node
def test_a_bar_is_a_share_of_the_largest_part_and_never_vanishes():
    got = run_ts(S, "const big = Math.max(...m.PARTS.map((p) => p.tokens));"
                    "return [m.barOf(big), m.barOf(big / 2), m.barOf(1), m.barOf(big * 3)];")
    assert got == [1, 0.5, 0.02, 1]


@needs_node
def test_every_name_and_note_is_short_enough_to_show_whole_on_a_laptop():
    # The card's name column is 7.5em wide, and a laptop's note column takes
    # about thirty characters: nothing the card says is cut short there.
    rows = run_ts(S, "return [...m.stateAt(1).rows, ...m.stateAt(2).rows, ...m.stateAt(3).rows];")
    for r in rows:
        assert len(r["label"]) <= 14, r["label"]
        assert len(r["note"]) <= 30, r["note"]


def test_the_section_is_how_it_works_with_its_head_beside_the_card():
    from tests.landing_render import render

    tree = render("components/landing/StorySection.tsx")
    (section,) = tree.find_all("section", id="how-it-works")
    assert section.attrs["aria-labelledby"] == "how-it-works-title"
    assert tree.find_all("h2")[0].text == "Work on the context. Change the next answer."
    assert "one editable context" in tree.text
    story = STORY.read_text()
    assert "kit.headCenter" not in story
    assert "step !== 0 && styles.introAway" in story
    assert any(
        "grid-row: 1" in d and "display: grid" in d
        for m, d in css_rules(".lead")
        if "width > 900px" in m
    )
    assert any("display: contents" in d for m, d in css_rules(".lead") if "max-width: 900px" in m)


def test_the_intro_and_later_words_swap_when_the_step_changes():
    story = STORY.read_text()
    assert "step !== 0 && styles.introAway" in story
    assert "cx(styles.aside, step === 0 && styles.away)" in story
    assert "useHeadClear" not in story and "useHeadClear" not in HOOKS.read_text()
    # Later steps keep the pinned stage and the first step's runway.
    beside = [d for m, d in css_rules(".stage") if "(width > 900px) and (height > 620px)" in m]
    assert any("pointer-events: none" in d for d in beside)
    for sel in (".head", ".head.introAway", ".aside", ".aside.away"):
        assert any("transition: none" in d for m, d in css_rules(sel) if "prefers-reduced-motion" in m), sel


def test_every_how_it_works_link_lands_on_the_section():
    story = STORY.read_text()
    section = re.search(r'<section[^>]*\bid="([\w-]+)"', story).group(1)
    for name in ("Nav.tsx", "Footer.tsx"):
        links = re.findall(r'<a href="#([\w-]+)">How it works</a>', (LANDING / name).read_text())
        assert links == [section], name
    # No link on the landing still points at an anchor that isn't there.
    sources = [p.read_text() for folder in (LANDING, SRC / "app" / "(landing)") for p in folder.glob("*.tsx")]
    ids = {i for text in sources for i in re.findall(r'\bid="([\w-]+)"', text)}
    for text in sources:
        for target in re.findall(r'href="#([\w-]+)"', text):
            assert target in ids, target


def test_the_words_beside_the_card_hold_every_step_and_show_the_one_being_read():
    # In the stage, before the card, so they pin with it: a button for each
    # step, the one being read marked, and all four steps' words in order,
    # the one being read shown and the rest hidden from a screen reader too.
    story = STORY.read_text()
    stage = story[story.index("ref={stageRef}"):story.index("ref={figRef}")]
    assert "styles.words" in stage
    words = stage[stage.index("styles.words"):]
    assert 'aria-current={i === step ? "step" : undefined}' in words
    assert "aria-label={`Step ${i + 1}: ${s.t}`}" in words and "onClick={() => choose(i)}" in words
    assert "className={cx(styles.say, i === step && styles.on)} aria-hidden={i !== step}" in words
    assert "{STEPS.map((s, i) => (" in words and "{s.t}" in words and "{s.s}" in words
    # The step being read is still told politely, once a step.
    assert 'aria-live="polite"' in story and "{`Step ${step + 1} of ${STEPS.length}:" in story


@needs_node
def test_the_loop_is_said_once_as_inspect_fix_check_with_the_step_being_read_lit():
    # Its words are the last three steps', so they can't drift from them.
    assert run_ts(S, "return m.LOOP;") == ["Inspect", "Fix", "Check"]
    story = " ".join(STORY.read_text().split())
    loop = story[story.index("function Loop("):story.index("type Stack =")]
    assert "{LOOP.map((word, i) => (" in loop and "step === i + 1 && styles.on" in loop and "↻" in loop
    # Under the head, after the lede, where the steps run under the card ...
    head = story[story.index('id="how-it-works-title"'):story.index("className={styles.stepper}")]
    assert "<Loop step={step} className={styles.loopHead} />" in head
    # ... and beside the step numbers where they're beside it, kept from a
    # screen reader there, which hears each step already.
    words = story[story.index("cx(styles.words"):story.index("className={styles.says}")]
    assert words.index("className={styles.dial}") < words.index("<Loop step={step} className={styles.loopDial} quiet />")
    assert "aria-hidden={quiet || undefined}" in loop
    # One or the other, never both: the head's goes where the numbers show.
    wide = "(width > 900px) and (height > 620px)"
    assert any(media.endswith(wide) and "display: none" in decls for media, decls in css_rules(".loopHead"))
    assert any(media.endswith(wide) and "display: flex" in decls for media, decls in css_rules(".words"))


def test_inspect_it_draws_a_line_from_the_quoted_words_to_the_line_they_came_from():
    story = STORY.read_text()
    # The same words, marked twice: in the answer, and in the row it quoted.
    assert story.count("{REPLY.quote}") == 2
    assert "<mark ref={saidRef}" in story and "<mark ref={sourceRef}" in story
    assert "{REPLY.from.line}" in story
    # Drawn on the card while Inspect it is shown, once the rows have settled.
    assert "useQuoteWire(figRef, saidRef, sourceRef, step === 1" in story
    assert '<path className={styles.wirePath} d={wire.d} pathLength={1} />' in story
    hooks = HOOKS.read_text()
    assert "reducedMotion()" in hooks and "new ResizeObserver" in hooks
    # It draws in, and is simply there with reduced motion.
    assert any("animation: none" in d for m, d in css_rules(".wirePath") if "prefers-reduced-motion" in m)


def test_fix_it_shows_the_cache_line_and_what_sending_costs():
    story = STORY.read_text()
    assert ">cached</span>" in story and ">read again, uncached</span>" in story
    assert '"--cut": cut?.index' in story
    assert "frees <b" in story and "re-reads <b" in story and "</b> uncached" in story
    assert "Before you send:" in story
    # The line stands at the row its cut names, a row at a time, and glides
    # there; it goes in once the row taken out has folded away.
    cache = " ".join(d for m, d in css_rules(".cache") if not m)
    assert "translateY(calc(var(--cut) * var(--row-h)))" in cache and "transform 420ms" in cache
    assert "--row-h: calc(2 * var(--row-pad) + var(--row-line))" in CSS.read_text()
    assert "styles.cache, step === 2 && cut?.at && styles.on" in story
    # With reduced motion it is simply there.
    assert any("transition-delay: 0ms" in d for m, d in css_rules(".cache.on") if "prefers-reduced-motion" in m)


@needs_node
def test_fixing_makes_its_moves_one_by_one_and_all_at_once_without_motion():
    story = STORY.read_text()
    at = [int(n) for n in re.search(r"const MOVE_AT = \[([\d, ]+)\]", story).group(1).split(",")]
    moves = run_ts(S, "return m.MOVES;")
    assert at[0] == 0 and at == sorted(at) and len(at) == len(moves) == 3
    # Taking its work out, then the suggestion, once the row taken out has
    # folded away (the strike, then its 420 ms fold) and the cache line has
    # faded in under it (300 ms); then, once there's been time to read it,
    # its button pressed, and the rewrite.
    fold = int(re.search(r"const FOLD_MS = (\d+);", story).group(1))
    press = int(re.search(r"const PRESS_MS = (\d+);", story).group(1))
    assert at[1] >= fold + 420 + 300
    assert at[2] - at[1] >= 1500
    assert 150 <= press <= 400 and at[2] - press > at[1] + 360
    assert "window.setTimeout(() => setPressing(true), used - PRESS_MS)" in story
    assert "const used = MOVE_AT[MOVES.length - 1];" in story
    # Without motion, every move is made at once: the suggestion shows as
    # used, and nothing is left pressed.
    assert "const moving = !still && !reducedMotion();" in story
    assert "setMade(MOVES.length)" in story and "setMade(1)" in story
    assert story.index("setPressing(false);") < story.index("const fixes = folds && next === 2;")


def test_fix_it_draws_the_suggestion_labelled_with_its_quotes_and_its_button():
    story = STORY.read_text()
    panel = story[story.index("styles.fix, step === 2"):story.index("className={styles.ledger}")]
    # Labelled a suggestion and a judgment, in so many words.
    assert "<b>Suggested</b> · {SUGGESTION.kind}" in panel
    # Each half of the judgment, and the words it quotes, with their line.
    assert "{SUGGESTION.rests.map((q) => (" in panel and "{q.claim}" in panel
    assert "<mark className={styles.quote}>{q.words}</mark>" in panel and "{q.line}" in panel
    # On a phone, the part's name stands for its half, which a screen reader
    # still reads.
    assert "{LABELS[q.id]}" in panel and 'className={styles.from} aria-hidden="true"' in panel
    # Its one action, pressed while it waits, then used.
    assert '"Use this rewrite"' in panel and "Rewrite used" in panel
    assert 'pressing && suggestion === "open" && styles.press' in panel
    assert 'cx(styles.suggest, suggestion && styles.on, suggestion === "used" && styles.used)' in panel
    # It's a figure: the button is drawn, not one to press.
    assert "<button" not in panel
    # Set off by a dashed rule while it waits, solid once used, and unseen
    # (keeping its room) until it's made.
    rule = " ".join(d for m, d in css_rules(".suggest::before") if not m)
    assert "dashed" in rule and "calc(var(--pad) / -2)" in rule
    assert "border-left-style: solid" in " ".join(d for m, d in css_rules(".used::before") if not m)
    hidden = " ".join(d for m, d in css_rules(".suggest") if not m)
    assert "visibility: hidden" in hidden and "opacity: 0" in hidden
    assert "visibility: visible" in " ".join(d for m, d in css_rules(".suggest.on") if not m)
    assert "transform: scale(" in " ".join(d for m, d in css_rules(".use.press") if not m)
    # The two parts it quotes are lit while it waits.
    assert "r.cited && styles.cited" in story
    assert "opacity: 1" in " ".join(d for m, d in css_rules(".cited .rowBox::before") if not m)
    # With reduced motion it is simply there.
    for sel in (".suggest", ".suggest.on"):
        assert any("transition: none" in d for m, d in css_rules(sel) if "prefers-reduced-motion" in m), sel


def test_the_ledger_holds_still_under_the_suggestion():
    # The fix panel keeps to the tray's foot, so the ledger stays where it
    # first shows while the tray takes the room above it.
    fix = " ".join(d for m, d in css_rules(".fix") if not m)
    assert "justify-content: flex-end" in fix
    story = STORY.read_text()
    panel = story[story.index("styles.fix, step === 2"):]
    assert panel.index("styles.suggest") < panel.index("className={styles.ledger}")


def test_the_suggestion_names_no_model():
    # A judgment is labelled "suggested", never by the model that made it.
    for path in (STORY, CSS, LANDING / "story.ts", HOOKS):
        text = path.read_text().lower()
        for name in ("haiku", "sonnet", "opus", "qwen", "gpt", "llama"):
            assert name not in text, (path.name, name)


def test_the_pin_and_the_new_chat_are_gone():
    texts = {p.name: p.read_text() for p in (STORY, CSS, LANDING / "story.ts")}
    for name, text in texts.items():
        for gone in ("PinIcon", "pin what matters", "New chat", "newChat"):
            assert gone not in text, (name, gone)
        for gone in (r"\bPINNED\b", r"\bCARRY\b", r"\bcarry\b", r"\.(pin|pinned|carry|dim)\b",
                     r"styles\.(pin|pinned|carry|dim)\b"):
            assert not re.search(gone, text), (name, gone)


def test_no_feature_here_is_marked_as_coming():
    for path in (STORY, LANDING / "story.ts", HOOKS):
        text = path.read_text().lower()
        assert "coming soon" not in text and " soon" not in text, path.name
        assert "human–agent loop" not in text and "human-agent loop" not in text, path.name


def test_check_it_marks_the_changed_row_and_shows_the_answer_and_the_record():
    story = STORY.read_text()
    # The row the next request carries changed, marked by its note.
    assert "r.changed && styles.marked" in story
    assert "changed<span className={styles.since}> since turn {TURN}</span>" in story
    changed = " ".join(d for m, d in css_rules(".changed") if not m)
    assert "color: var(--live-ink)" in changed and "white-space: nowrap" in changed
    # Beside the card, the mark and the words take the bar's room; on a
    # phone, the mark takes the words' place, and a screen reader keeps them.
    assert any("grid-column: span 2" in d for m, d in css_rules(".marked .note") if not m)
    phone = " ".join(d for m, d in css_rules(".marked .noteText") if "max-width: 560px" in m)
    assert "clip: rect(0 0 0 0)" in phone and "display: none" not in phone
    # Its answer, and what it drew on, as the latest answer's receipt draws
    # them: the chips, and the pen for the summary.
    panel = story[story.index("styles.check, step === 3"):]
    panel = panel[:panel.index("</div>")]
    assert "{NEXT.said}" in panel and "Drew on" in panel and "{NEXT.drew.map((d) => (" in panel
    assert "className={kit.chip}" in panel and "<PenIcon />" in panel and '<AppIcon name="file" small />' in panel
    # The record, quietly: a dot a turn, the one just sent lit, and its line.
    assert "{TURNS.length} turns on record, on your Mac" in panel
    assert "t.n === NEXT.n ? styles.now" in panel
    turns = " ".join(d for m, d in css_rules(".turns") if not m)
    assert "font-size: 11px" in turns
    # The record stays a light line, with no chart of the turns before.
    for gone in ("VERSIONS", "styles.versions", "styles.vBar"):
        assert gone not in story, gone
    for gone in (".versions", ".vBar"):
        assert gone not in CSS.read_text(), gone


def test_check_it_has_the_edits_made_at_once_and_no_cache_line():
    # Fixing makes its moves one by one only where it travels to Fix it;
    # Check it is the turn after them, so they are already made.
    story = STORY.read_text()
    assert "const fixes = folds && next === 2;" in story
    assert "styles.cache, step === 2 && cut?.at && styles.on" in story
    # The mark comes in with the turn, and is simply there without motion.
    assert any("animation: none" in d for m, d in css_rules(".changed") if "prefers-reduced-motion" in m)
    assert any("animation: none" in d for m, d in css_rules(".still .changed") if not m)
    # Straight from a step before Fix it, its panel waits for the tray to
    # take the room the part taken out left; without motion it doesn't.
    assert "ringWait > 0 && styles.folds" in story
    wait = " ".join(d for m, d in css_rules(".folds .check.on") if not m)
    assert re.search(r"transition-delay: (\d+)ms", wait) and int(re.search(r"(\d+)ms", wait).group(1)) >= 450 + 420
    assert any("transition-delay: 0ms" in d for m, d in css_rules(".folds .check.on") if "prefers-reduced-motion" in m)


# Next's compiler drops the space that starts a JSX text running on past its
# line when that text holds an entity (named, decimal or hex): `<b>Tap the
# two</b> you think aren&rsquo;t…` then a line break renders "Tap the twoyou
# think". A space written as {" "} survives.
_LOSES_SPACE = re.compile(r"</[A-Za-z][\w.]*> [^<>{}]*&(?:[A-Za-z]+|#\d+|#x[0-9A-Fa-f]+);[^<>{}]*$")


def test_no_landing_text_loses_the_space_after_a_tag():
    hits = []
    for folder in (SRC / "components" / "landing", SRC / "app" / "(landing)"):
        for path in sorted(folder.glob("*.tsx")):
            for n, line in enumerate(path.read_text().splitlines(), 1):
                if _LOSES_SPACE.search(line):
                    hits.append(f"{path.name}:{n}")
    assert hits == []


def test_the_space_guard_knows_every_kind_of_entity():
    for line in ("<b>Tap the two</b> you think aren&rsquo;t",
                 "<b>Tap the two</b> you think aren&#8217;t",
                 "<b>Tap the two</b> you think aren&#x2019;t"):
        assert _LOSES_SPACE.search(line), line
    assert not _LOSES_SPACE.search('<b>Tap the two</b>{" "}you think aren&rsquo;t')
