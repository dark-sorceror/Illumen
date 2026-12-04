"""The hero's app drawing: its numbers add up, its reply is honest, and its
layers close one at a time."""
from __future__ import annotations

import re
from pathlib import Path

from tests.node_ts import needs_node, run_ts
from tests.test_landing_motion import REDUCE, rules

CHAT = "components/landing/appChat.ts"
LAYERS = "components/landing/layers.ts"
PLAY = "components/landing/appPlay.ts"
SRC = Path(__file__).resolve().parent.parent / "frontend" / "src"


@needs_node
def test_what_the_newest_turn_added_adds_up_to_its_sixteen_point_seven_k():
    rows = run_ts(CHAT, "return m.TURN_ADDED;")
    assert [(r["label"], r["k"]) for r in rows] == [
        ("Ran the test twice", 8.7), ("Read clock.ts", 3.4), ("Read upload.test.ts again", 2.8),
        ("Its reply", 1.8), ("Your message and what you put back", 0.022)]
    assert round(sum(r["k"] for r in rows), 1) == 16.7
    # Your message is 22 tokens: under 0.1k it shows as the count itself.
    assert run_ts(CHAT, "return m.TURN_ADDED.map((r) => m.kText(r.k));") == [
        "8.7k", "3.4k", "2.8k", "1.8k", "22"]
    assert run_ts(PLAY, "return m.TURNS[m.TURNS.length - 1].delta;") == 16.7


@needs_node
def test_the_two_gone_messages_are_the_ones_the_chat_shows_faded():
    gone = run_ts(CHAT, "return m.GONE.map((g) => g.text);")
    assert gone == ["Don't touch the retry logic. The team wants it kept as it is.",
                    "Run the full suite ten times before you call it fixed."]


@needs_node
def test_gone_says_one_thing_is_and_two_things_are():
    assert run_ts(CHAT, "return [m.goneWords(1), m.goneWords(2)];") == [
        "1 thing you typed is gone", "2 things you typed are gone"]


@needs_node
def test_the_composer_takes_a_click_like_the_apps_but_types_and_sends_nothing():
    got = run_ts(CHAT, "return [typeof m.COMPOSER_HINT, typeof m.SEND_OFF, typeof m.replyTo];")
    assert got == ["undefined", "undefined", "undefined"]
    drawing = (SRC / "components" / "landing" / "AppDrawing.tsx").read_text()
    start = drawing.index("<textarea")
    field = drawing[start:drawing.index("/>", start)]
    # Its placeholder is the app's; it focuses on a click and takes no letters.
    assert 'placeholder="Message Claude Code"' in field and "readOnly" in field
    assert "onClick" not in field and "onKeyDown" not in field
    assert "this drawing" not in drawing.lower()


@needs_node
def test_esc_closes_the_top_layer_only_and_names_its_opener():
    got = run_ts(LAYERS, """
      let s = m.openLayer([], "island", "ring");
      s = m.openLayer(s, "aside", "details");
      const top = m.topLayer(s);
      s = m.closeLayer(s, top.id);
      return [top, m.topLayer(s), m.openLayer(s, "island", "ring").length];""")
    assert got == [{"id": "aside", "opener": "details"}, {"id": "island", "opener": "ring"}, 1]


ORDER = ["pre", "summarising", "summarised", "typingA", "sentA", "workingA", "replyingA", "repliedA",
         "revealing", "puttingBack", "typingB", "sentB", "workingB", "replyingB", "done"]


@needs_node
def test_the_play_runs_the_summary_the_mistake_the_put_back_and_the_fix_in_order():
    assert run_ts(PLAY, "return m.APP_TIMELINE.map((s) => s.phase);") == ORDER
    beats = run_ts(PLAY, "return m.appScript();")
    assert [b["phase"] for b in beats if "phase" in b] == ORDER
    ats = [b["at"] for b in beats]
    assert ats == sorted(ats) and ats[0] == 0


@needs_node
def test_the_ring_goes_86_10_13_21_and_one_thing_comes_back_with_undo_that():
    got = run_ts(PLAY, """
      const seen = [];
      for (const { phase } of m.APP_TIMELINE) {
        const r = m.ringFor(phase), last = seen[seen.length - 1];
        if (!last || last.pct !== r.pct || last.gone !== r.gone) seen.push(r);
      }
      return [seen, ["summarised", "repliedA", "typingB", "sentB", "done"].map(m.ringFor)];""")
    assert got[0] == [{"pct": 86, "gone": 0}, {"pct": 10, "gone": 2}, {"pct": 13, "gone": 2},
                      {"pct": 13, "gone": 1}, {"pct": 21, "gone": 1}]
    assert got[1] == [{"pct": 10, "gone": 2}, {"pct": 13, "gone": 2}, {"pct": 13, "gone": 2},
                      {"pct": 13, "gone": 1}, {"pct": 21, "gone": 1}]


@needs_node
def test_the_two_turns_add_up_to_its_work_and_fill_the_ring_as_it_says():
    turns = run_ts(PLAY, "return m.TURNS.map((t) => [t.delta, t.pct]);")
    final = run_ts(CHAT, "return m.FINAL;")
    assert [d for d, _ in turns] == [6.1, 16.7]
    assert round(sum(d for d, _ in turns), 1) == 22.8  # "Its work", in the island and the panel
    used = 19.8  # after the summary
    for delta, pct in turns:
        used = round(used + delta, 1)
        assert pct == round(used / 200 * 100)
    assert (used, [p for _, p in turns]) == (42.6, [13, 21])
    assert (final["to"], final["used"], final["pct"]) == ("19.8k", "42.6k", 21)


@needs_node
def test_it_types_both_messages_and_the_turns_say_what_the_spec_says():
    assert run_ts(PLAY, "return [m.TYPED, m.TYPED_REPLY];") == ["Now make the fix.", "Undo that."]
    a, b = run_ts(PLAY, "return m.TURNS;")
    assert (a["typed"], a["putBack"], b["typed"], b["putBack"]) == (
        "Now make the fix.", None, "Undo that.", "retry")
    assert a["steps"] == ["Reading src/retry.ts", "Editing src/retry.ts", "Running the upload test"]
    assert a["work"] == "Worked for 31s · read 1 file, edited 1, ran the test once"
    assert a["reply"] == ("Done. I cut the retry delay in src/retry.ts from 200 ms to 50 ms, so the "
                          "retry lands before the assertion. The upload test passes.")
    assert a["drew"] == [{"file": "retry.ts"}]
    assert b["steps"] == ["Reverting src/retry.ts", "Reading test/helpers/clock.ts",
                          "Editing test/upload.test.ts", "Running the test twice"]
    assert b["work"] == "Worked for 48s · reverted 1 file, read 2, edited 1, ran the test twice"
    assert b["reply"] == ("Sorry, I've put src/retry.ts back as it was. The fix is in the test instead: "
                          "upload.test.ts now moves a fake clock past the retry delay, so it no longer "
                          "depends on how fast the machine is.")
    assert b["drew"] == [{"file": "upload.test.ts", "again": True}, {"file": "clock.ts"}]


@needs_node
def test_it_keeps_the_rhythm_and_gives_illumen_its_beats():
    beats = run_ts(PLAY, "return m.appScript();")
    at = {b["phase"]: b["at"] for b in beats if "phase" in b}
    turns = run_ts(PLAY, "return m.TURNS.map((t) => [t.typed.length, t.steps.length, m.replyWords(t.reply)]);")

    def gaps(key: str, start: str, end: str) -> list[int]:
        """The time between one beat that sets `key` and the next, from `start` to `end`."""
        times = [b["at"] for b in beats if key in b and at[start] <= b["at"] < at[end]]
        return [later - sooner for sooner, later in zip(times, times[1:])]

    for (letters, steps, words), (typing, sent, working, replying, done) in zip(turns, [
            ("typingA", "sentA", "workingA", "replyingA", "repliedA"),
            ("typingB", "sentB", "workingB", "replyingB", "done")]):
        assert gaps("typed", typing, sent) == [55] * (letters - 1)  # 55 ms a letter
        assert at[sent] - at[typing] == 55 * letters + 350
        assert gaps("step", working, replying) == [900] * (steps - 1)  # 900 ms a step
        assert at[replying] - at[working] == 900 * steps
        assert gaps("words", replying, done) == [60] * (words - 1)  # 60 ms a word
    # A beat after the mistake, illumen opens the seam and marks the first
    # gone message for 1.2 s, then its Put back is pressed for 180 ms.
    assert at["revealing"] - at["repliedA"] == 900
    assert [b for b in beats if b.get("reveal")] == [{"at": at["revealing"], "phase": "revealing", "reveal": True}]
    assert at["puttingBack"] - at["revealing"] == 1200
    presses = [(b["at"], b["press"]) for b in beats if "press" in b]
    assert presses == [(at["sentA"], "send"), (at["sentA"] + 180, None),
                       (at["puttingBack"], "putBack"), (at["puttingBack"] + 180, None),
                       (at["sentB"], "send"), (at["sentB"] + 180, None)]


@needs_node
def test_each_turn_shows_from_its_message_on_and_the_draft_is_the_one_being_typed():
    phases = ["typingA", "sentA", "workingA", "replyingA", "repliedA", "typingB", "sentB",
              "workingB", "replyingB", "done"]
    got = run_ts(PLAY, "return input.map((p) => [m.turnStage(p, 0), m.turnStage(p, 1)]);", phases)
    assert got == [["hidden", "hidden"], ["sent", "hidden"], ["working", "hidden"], ["replying", "hidden"],
                   ["done", "hidden"], ["done", "hidden"], ["done", "sent"], ["done", "working"],
                   ["done", "replying"], ["done", "done"]]
    drafts = run_ts(PLAY, 'return [m.draftAt("typingA", 4), m.draftAt("typingB", 4), m.draftAt("sentB", 4)];')
    assert drafts == ["Now ", "Undo", ""]


@needs_node
def test_the_first_gone_message_waits_in_the_composer_then_goes_back_in_with_undo_that():
    got = run_ts(PLAY, 'return ["repliedA", "revealing", "puttingBack", "typingB", "sentB", "done"]'
                       '.map((p) => [m.playedBack(p, "retry"), m.playedBack(p, "clock")]);')
    assert got == [["gone", "gone"], ["gone", "gone"], ["queued", "gone"], ["queued", "gone"],
                   ["sent", "gone"], ["sent", "gone"]]
    assert run_ts(PLAY, "return m.PUT_BACK;") == "retry"


@needs_node
def test_file_names_and_the_test_command_are_set_apart_as_code_and_words_stay_whole():
    got = run_ts(PLAY, 'return m.spans("Ran npm test -- upload twice, read src/retry.ts and upload.test.ts again");')
    assert got == [{"text": "Ran ", "code": False}, {"text": "npm test -- upload", "code": True},
                   {"text": " twice, read ", "code": False}, {"text": "src/retry.ts", "code": True},
                   {"text": " and ", "code": False}, {"text": "upload.test.ts", "code": True},
                   {"text": " again", "code": False}]
    # Code is lit word by word with the rest, so a reply counts the same either way.
    for words, reply in run_ts(PLAY, "return m.TURNS.map((t) => [m.replyWords(t.reply), t.reply]);"):
        assert words == len(reply.split())


@needs_node
def test_a_phase_has_reached_the_ones_before_it_and_not_the_ones_after():
    got = run_ts(PLAY, 'return [m.reached("typingA", "summarised"), m.reached("summarising", "summarised"), '
                       'm.reached("sentB", "revealing"), m.reached("repliedA", "puttingBack"), m.reached("done", "done")];')
    assert got == [True, False, True, False, True]


def test_the_overview_counts_what_is_gone_now_not_what_the_summary_dropped():
    from pathlib import Path
    src = (Path(__file__).resolve().parent.parent / "frontend/src/components/landing/AppAside.tsx").read_text()
    assert "{forgotten.length} gone" in src
    assert "2 gone" not in src


APP_FILES = ("AppDrawing.tsx", "AppTurns.tsx", "AppParts.tsx", "AppAside.tsx")


def test_the_app_s_buttons_press_and_lead_nowhere_without_a_notice():
    landing = SRC / "components" / "landing"
    for name in APP_FILES:
        text = (landing / name).read_text()
        # No notice pops up from the window: nothing in it calls the toast.
        assert "./Toast" not in text and "useToast" not in text, name
        assert "say(" not in text and "say={" not in text, name
    # The ones that lead nowhere are still buttons, and show a press.
    sidebar = (landing / "AppParts.tsx").read_text()
    row = sidebar[sidebar.index("const row = "):sidebar.index("return (", sidebar.index("const row = "))]
    assert '<button type="button"' in row and "onClick" not in row
    drawing = (landing / "AppDrawing.tsx").read_text()
    model = drawing[drawing.rindex("<button", 0, drawing.index("Opus 5.5<span")):drawing.index("Opus 5.5<span")]
    assert 'type="button"' in model and "onClick" not in model
    css = (landing / "AppDrawing.module.css").read_text()
    assert '.app button:not(.send, [aria-disabled="true"]):active {\n  background: var(--fill-2);' in css


PLACE = "components/landing/chatPlace.ts"


@needs_node
def test_the_chat_knows_the_reader_is_at_its_end_or_on_the_message_at_the_top():
    got = run_ts(PLACE, """
      const blocks = [{ top: 8, height: 100 }, { top: 130, height: 200 }, { top: 352, height: 80 }];
      const full = 452, height = 200;
      return [
        m.placeOf({ top: full - height, height, full }, blocks),
        m.placeOf({ top: full - height - m.NEAR_END, height, full }, blocks),
        m.placeOf({ top: full - height - m.NEAR_END - 1, height, full }, blocks),
        m.placeOf({ top: 180, height, full }, blocks),
        m.placeOf({ top: 340, height: 100, full }, blocks),
        m.placeOf({ top: 0, height, full }, blocks),
        // A message that isn't shown is never the one at the top.
        m.placeOf({ top: 120, height, full }, [{ top: 8, height: 100 }, { top: 125, height: 0 }, ...blocks.slice(1)]),
      ];""")
    assert got[0] == {"end": True} and got[1] == {"end": True}
    assert got[2] == {"end": False, "index": 1, "below": 0, "into": 0.565}
    # Partway into the second message: a quarter of it is above the view.
    assert got[3] == {"end": False, "index": 1, "below": 0, "into": 0.25}
    # In the gap above the third: it starts 12px below the view's top.
    assert got[4] == {"end": False, "index": 2, "below": 12, "into": 0}
    assert got[5] == {"end": False, "index": 0, "below": 8, "into": 0}
    assert got[6] == {"end": False, "index": 2, "below": 10, "into": 0}


@needs_node
def test_after_the_chat_rewraps_the_same_message_is_back_at_the_top_or_the_end_stays_the_end():
    got = run_ts(PLACE, """
      // The same chat in a narrower column: every message taller, so each
      // starts further down.
      const lay = (heights) => {
        let top = 8;
        return heights.map((height) => { const b = { top, height }; top += height + 22; return b; });
      };
      const wide = lay([60, 180, 90, 240, 120]);
      const narrow = lay([84, 230, 126, 300, 160]);
      const fullOf = (bs) => bs[bs.length - 1].top + bs[bs.length - 1].height + 20;
      const height = 300;
      const out = [];
      for (const top of [0, 150, 300, 410]) {
        const place = m.placeOf({ top, height, full: fullOf(wide) }, wide);
        const back = m.scrollFor(place, { height, full: fullOf(narrow) }, narrow[place.index]);
        const again = m.placeOf({ top: back, height, full: fullOf(narrow) }, narrow);
        // And back to the wide column, as the panel closes.
        const home = m.scrollFor(again, { height, full: fullOf(wide) }, wide[again.index]);
        out.push([place, again, home, top]);
      }
      const end = m.placeOf({ top: fullOf(wide) - height, height, full: fullOf(wide) }, wide);
      out.push(m.scrollFor(end, { height, full: fullOf(narrow) }, null) === fullOf(narrow) - height);
      out.push(m.scrollFor({ end: false, index: 9, below: 0, into: 0 }, { height, full: fullOf(narrow) }, null));
      out.push(m.scrollFor({ end: false, index: 0, below: 40, into: 0 }, { height, full: 900 }, { top: 8, height: 50 }));
      out.push(m.scrollFor({ end: false, index: 0, below: 0, into: 0.5 }, { height, full: 900 }, { top: 800, height: 400 }));
      return out;""")
    for place, again, home, top in got[:4]:
        assert again["index"] == place["index"] and abs(again["below"] - place["below"]) < 1e-9
        assert abs(again["into"] - place["into"]) < 1e-9
        assert abs(home - top) < 1e-9
    assert got[4] is True
    # A message that's gone leaves the scroll alone; the scroll stays in range.
    assert got[5:] == [None, 0, 600]


def test_the_chat_keeps_its_place_across_drawer_input_and_content_resizing():
    landing = SRC / "components" / "landing"
    hook = (landing / "useChatPlace.ts").read_text()
    assert "connectChatViewport(scroller, keeper.current)" in hook
    hook = (landing / "chatViewport.ts").read_text()
    assert "observer?.observe(scroller);" in hook and "observer?.observe(col);" in hook
    # Every layout change restores the saved intent. It must not first
    # remeasure a formerly pinned bottom as a newly stale middle position.
    watch = hook[hook.index("const layout ="):hook.index("const onScroll")]
    assert "position.resize(view(), block)" in watch
    assert "remember();" not in watch
    assert "setTo = scroller.scrollTop;" in hook
    assert "createChatGlide({" in hook
    assert 'addEventListener("wheel", onWheel' in hook
    assert 'addEventListener("touchmove", onTouch' in hook
    assert 'addEventListener("keydown", onKey' in hook
    drawing = (landing / "AppDrawing.tsx").read_text()
    bottom = drawing[drawing.index("function toBottom("):drawing.index("function openIsland")]
    assert "!force && !place.canFollow()" in bottom
    assert "place.toEnd();" in bottom
    assert "scrollTo(" not in drawing and "scrollTop =" not in drawing
    assert "toBottom(false)" in drawing
    assert "place.toElement(seam, 60, seamAutomatic.current);" in drawing
    aside = drawing[drawing.index("function openAside"):drawing.index("function showSeam")]
    assert "toBottom" not in aside and "scroll" not in aside
    css = (landing / "AppDrawing.module.css").read_text()
    assert "grid-template-columns: 216px minmax(0, 1fr) var(--aside, 0px);" in css
    assert ".asideOpen {\n  --aside: 360px;" in css
    assert "overflow-anchor: none;" in css


def _declared(sheet: list[tuple[str, str, str]], selector: str, media: str = "") -> dict[str, str]:
    """What the rules for exactly `selector` declare, outside any @media
    (or, given `media`, inside the ones that name it)."""
    out: dict[str, str] = {}
    for at, sel, decls in sheet:
        if sel == selector and (media in at if media else not at):
            out.update((n, v.strip()) for n, v in re.findall(r"([\w-]+)\s*:\s*([^;]+)", decls))
    return out


def test_a_press_on_the_composer_puts_you_in_its_field_with_a_caret_and_nothing_typed_lands():
    landing = SRC / "components" / "landing"
    drawing = (landing / "AppDrawing.tsx").read_text()
    # Anywhere on the composer but its buttons, a press focuses the field
    # and scrolls nothing; the field itself takes the press as any field does.
    form = drawing[drawing.index("<form"):drawing.index(">", drawing.index("<form"))]
    assert "onSubmit={sendOff}" in form and "onMouseDown={intoField}" in form
    into = drawing[drawing.index("function intoField"):]
    into = into[:into.index("\n  }\n")]
    assert 'e.target === field || e.target.closest("button")' in into
    assert into.index("e.preventDefault();") < into.index("field.focus({ preventScroll: true });")
    assert "fieldRef.current?.focus({ preventScroll: true });" in drawing
    assert "fieldRef.current?.focus();" not in drawing
    # The caret is drawn beside the field, and only read by eyes.
    start = drawing.index("<textarea")
    assert 'readOnly' in drawing[start:drawing.index("/>", start)]
    after = drawing[drawing.index("/>", start):drawing.index("</div>", start)]
    assert '<span className={styles.caret} aria-hidden="true" />' in after
    # Send stays a submit button. An explicitly reviewed preset can run the
    # local scripted example; form submission never leaves the page.
    label = 'aria-label={readyBrief ? "Run scripted task with selected context" : "Send"}'
    send = drawing[drawing.rindex("<button", 0, drawing.index(label)):drawing.index(label)]
    assert 'type="submit"' in send
    assert 'aria-disabled={!readyBrief || undefined}' in drawing
    assert "function sendOff(e: FormEvent<HTMLFormElement>) {\n    e.preventDefault();\n    if (readyBrief) actOnBrief({ run: true });\n  }" in drawing

    sheet = rules((landing / "AppDrawing.module.css").read_text())

    def declared(selector: str, media: str = "") -> dict[str, str]:
        return _declared(sheet, selector, media)

    assert declared(".composer")["cursor"] == "text"
    field = declared(".field")
    assert field["cursor"] == "text" and field["caret-color"] == "transparent"
    caret = declared(".caret")
    assert caret["opacity"] == "0" and caret["pointer-events"] == "none" and caret["position"] == "absolute"
    on = declared(".field:focus:placeholder-shown + .caret")
    assert on["opacity"] == "1" and on["animation"].startswith("caret ") and "infinite" in on["animation"]
    assert declared(".field:focus:placeholder-shown + .caret", REDUCE) == {"animation": "none"}
    # Nothing over or around the field turns presses away.
    for selector in (".foot", ".cwrap", ".composer", ".fieldBox", ".field", ".cRow", ".send"):
        assert declared(selector).get("pointer-events", "auto") != "none", selector
    assert "not-allowed" not in declared('.send[aria-disabled="true"]:not(.press)').get("cursor", "")


@needs_node
def test_pausing_preserves_every_unplayed_beat_and_its_remaining_delay():
    got = run_ts(PLAY, """
      const beats=m.appScript();
      const last=beats.findIndex(b => b.phase === "workingA");
      const elapsed=beats[last].at+125;
      const remaining=m.remainingBeats(beats,last,elapsed);
      return {
        original:beats, joined:[...beats.slice(0,last+1),...remaining.map(r=>r.beat)],
        first:remaining[0], expected:Math.max(0,beats[last+1].at-elapsed),
        afterEnd:m.remainingBeats(beats,beats.length-1,beats.at(-1).at),
      };
    """)
    assert got["joined"] == got["original"]
    assert got["first"]["delay"] == got["expected"]
    assert got["first"]["beat"].get("phase") != "done"
    assert got["afterEnd"] == []


@needs_node
def test_resume_keeps_unplayed_events_with_equal_timestamps():
    got = run_ts(PLAY, """
      const beats=[{at:0,phase:"pre"},{at:20,typed:1},{at:20,press:"send"},{at:50,phase:"done"}];
      return m.remainingBeats(beats,1,25);
    """)
    assert got == [
        {"beat": {"at": 20, "press": "send"}, "index": 2, "delay": 0},
        {"beat": {"at": 50, "phase": "done"}, "index": 3, "delay": 25},
    ]


def test_focusing_or_clicking_the_chat_area_never_skips_playback():
    drawing = (SRC / "components" / "landing" / "AppDrawing.tsx").read_text()
    assert "onPointerDownCapture" not in drawing
    assert "onFocusCapture" not in drawing
    into = drawing[drawing.index("function intoField"):]
    into = into[:into.index("\n  }\n")]
    assert "skip(" not in into
    action = drawing[drawing.index("function actOnBrief"):]
    action = action[:action.index("\n  }\n")]
    assert "skip(" not in action
    assert "pausePlayback();" in action


@needs_node
def test_personalized_task_waits_for_complete_agent_turn_boundaries():
    got = run_ts(PLAY, "return Object.fromEntries(m.APP_TIMELINE.map(b=>[b.phase,m.agentBusyAt(b.phase)]));")
    for phase in ("summarising", "sentA", "workingA", "replyingA", "sentB", "workingB", "replyingB"):
        assert got[phase] is True
    for phase in ("pre", "summarised", "repliedA", "revealing", "puttingBack", "typingB", "done"):
        assert got[phase] is False
