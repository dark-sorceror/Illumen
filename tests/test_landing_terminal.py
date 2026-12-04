"""The terminal drawing's session: what the status line says at each moment,
which commands match, and what the prompt answers."""
from __future__ import annotations

from tests.node_ts import needs_node, run_ts

T = "components/landing/terminal.ts"


@needs_node
def test_the_status_line_follows_the_session():
    got = run_ts(T, """
      const at = (n, o) => m.statusText(m.sessionAt(n), Object.assign({ forgotSeen: false, putBack: 0 }, o || {}));
      const end = m.SCRIPT.length;
      return [at(0), at(3), at(end), at(end, { forgotSeen: true })];""")
    assert got == ["⚠ illumen: 83% full", "⚠ illumen: 2 gone · /illumen-forgot",
                   "⚠ illumen: 17% full", "⚠ illumen: 17% full"]


@needs_node
def test_the_menu_shows_after_a_slash_and_narrows_as_you_type():
    got = run_ts(T, """return [m.matches("/"), m.matches("/il"), m.matches("/illumen-f"), m.matches("fix"), m.matches("/illumen x")]
      .map((l) => l.map((c) => c.name));""")
    assert got == [["/illumen", "/illumen-forgot", "/illumen-prepare"], ["/illumen", "/illumen-forgot", "/illumen-prepare"], ["/illumen-forgot"], [], []]


@needs_node
def test_forgot_is_the_plainer_output_exactly():
    lines = run_ts(T, "return m.forgotLines();")
    assert lines == [
        "The summary at 11:24 left out 2 things you told Claude:",
        "",
        "1  Never run the migrations against the shared staging database. Use the local docker one.",
        "2  Keep the v2 response shape exactly as it is. The mobile app still pins v2.",
        "",
        "Claude can't see these any more. They weren't found word for word in the summary.",
        "/illumen-forgot restore 1    puts the first one back",
    ]
    # Once put back, an item is marked as the plugin's receipt marks it.
    put = run_ts(T, "return m.forgotLines([0]);")
    assert put[2].endswith("Use the local docker one.  (restored)")
    assert not any("Of 7 messages" in x or "165k" in x or "prompt" in x for x in lines + put)


@needs_node
def test_the_script_runs_compact_then_the_request_the_ask_forgot_restore_and_local_migration():
    got = run_ts(T, """const out = [];
      m.SCRIPT.forEach((st, i) => {
        if (st.type !== undefined) out.push("type:" + st.type);
        if (st.line) out.push(st.line.kind + ":" + (st.line.text || st.line.command || ""));
        if (st.line && st.line.note) out.push("note:" + st.line.note);
        if (st.back !== undefined) out.push("back:" + st.back.join(","));
        if (st.result !== undefined) out.push("result:" + st.result);
        if (st.choose !== undefined) out.push("choose:" + st.choose);
      });
      return out;""")
    assert got == [
        "type:/compact",
        "done:",
        "type:run the migrations so I can test the new column",
        "tool:Bash(npm run migrate -- --env staging)",
        "ask:npm run migrate -- --env staging",
        "choose:2",
        "choose:3",
        "choose:no",
        "type:/illumen-forgot",
        "forgot:",
        "type:/illumen-forgot restore 1",
        # The plugin's own reply; the message goes back to Claude, not into the prompt.
        "text:Put back 1 message from before the 11:24 compaction.",
        "note:Claude reads it with your next message.",
        "back:0",
        # You ask again in your own words, and Claude keeps to the rule it got back.
        "type:ok, run the migrations",
        "reply:You asked me never to use shared staging, so I'll run them on the local docker database.",
        "tool:Bash(npm run migrate -- --env local)",
        "result:Applied 3 migrations",
        "reply:Migrations applied to the local docker database. The new column is there.",
        "worked:Worked for 9s · done 11:25 AM",
    ]


@needs_node
def test_the_permission_prompt_moves_down_to_no_then_is_answered_and_the_local_run_applies_3():
    got = run_ts(T, """const asks = (n) => m.sessionAt(n).lines.filter((l) => l.line.kind === "ask").map((l) => l.line.choice);
      const i = m.SCRIPT.findIndex((st) => st.line && st.line.kind === "ask");
      const local = (n) => m.sessionAt(n).lines.find((l) => l.line.kind === "tool" && l.line.text.includes("local"));
      const ran = m.SCRIPT.findIndex((st) => st.result !== undefined);
      return [asks(i + 1), asks(i + 2), asks(i + 3), asks(i + 4), local(ran).line.result || null,
        local(m.SCRIPT.length).line.result, m.SCRIPT.slice(i + 1, i + 4).map((st) => st.wait), m.SCRIPT[i].line.rule];""")
    # Read for 2 s on Yes, two presses of the down arrow, then Enter on No.
    assert got == [[1], [2], [3], ["no"], None, "Applied 3 migrations", [2000, 350, 700], "npm run migrate *"]


@needs_node
def test_the_session_is_paced_as_claude_code_works():
    got = run_ts(T, """const waits = (doing) => m.SCRIPT.filter((st) => st.doing === doing).map((st) => st.wait);
      const typed = m.SCRIPT.filter((st) => st.type).map((st) => st.type);
      const gaps = typed.flatMap((t) => [...t].slice(1).map((_, k) => m.letterMs(t, k + 1)));
      const total = m.SCRIPT.reduce((n, _, i) => n + m.stepMs(i), 0);
      return [waits("summary"), waits("think"), waits("tool"), Math.min(...gaps), Math.max(...gaps),
        Math.round(gaps.reduce((a, b) => a + b, 0) / gaps.length), m.ENTER_MS, total];""")
    summary, think, tool, fastest, slowest, mean, enter, total = got
    # /compact shows its spinner for 8 s; a turn's first think takes 4 to 6 s (a
    # follow-up after a tool, less); a tool runs for a second or two.
    assert summary == [8000]
    assert think == [5500, 4000, 2400]
    assert tool == [1600]
    # Typed at a quick typist's pace, unevenly, with a pause before Enter.
    assert 60 <= fastest and slowest <= 140 and 80 <= mean <= 100 and enter == 450
    # The whole session, typing included: about 45 s.
    assert 44_000 <= total <= 46_000


@needs_node
def test_the_spinner_counts_the_turn_its_tokens_and_what_claude_is_doing():
    got = run_ts(T, """const at = (pick, ms) => { const n = m.SCRIPT.findIndex(pick); const sp = m.spinAt(n);
        return sp ? Object.values(m.spinWords(sp, ms)).join(" ").trim() : null; };
      const done = (st) => st.line && st.line.kind === "done";
      const staging = (st) => st.line && st.line.kind === "tool" && st.line.text.includes("staging");
      const ask = (st) => st.line && st.line.kind === "ask";
      const ran = (st) => st.result !== undefined;
      const ask1 = m.SCRIPT.findIndex(ask);
      return [at(done, 0), at(done, 4000), at(done, 8000), at(staging, 0), at(staging, 3000), at(ask, 0),
        m.spinAt(ask1 + 1), m.spinAt(ask1 + 4), at(ran, 800), m.spinAt(m.SCRIPT.length - 1) !== null,
        m.spinAt(m.SCRIPT.length)];""")
    assert got[:6] == [
        "Compacting conversation…",
        "Compacting conversation… (4s · ↓ 2.8k tokens)",
        "Compacting conversation… (8s · ↓ 7.4k tokens)",
        "Pondering… (thinking with high effort)",
        "Pondering… (3s · ↓ 570 tokens · thinking with high effort)",
        "Pondering… (5s · ↓ 1.0k tokens · thought for 5s)",
    ]
    # The permission prompt takes the spinner's place, and No ends the turn.
    assert got[6] is None and got[7] is None
    # The next turn has a verb of its own, and counts on through its tool.
    assert got[8] == "Percolating… (5s · ↓ 760 tokens · thought for 4s)"
    assert got[9] is True and got[10] is None


@needs_node
def test_worked_for_is_the_last_turns_own_length():
    got = run_ts(T, """let from = -1;
      m.SCRIPT.forEach((st, i) => { if (st.spin) from = i; });
      let ms = 0;
      for (let i = from + 1; i < m.SCRIPT.length; i++) ms += m.stepMs(i);
      return [ms, m.SCRIPT[m.SCRIPT.length - 1].line.text];""")
    assert got[1] == f"Worked for {got[0] // 1000}s · done 11:25 AM"


@needs_node
def test_viewing_forgot_in_the_script_drops_2_gone_and_the_session_ends_17_percent_full():
    got = run_ts(T, """const f = m.SCRIPT.findIndex((st) => st.line && st.line.kind === "forgot");
      const at = (n) => m.statusText(m.sessionAt(n), { forgotSeen: false, putBack: 0 });
      return [at(f), at(f + 1), at(m.SCRIPT.length), m.END_PCT];""")
    assert "2 gone" in got[0] and "2 gone" not in got[1]
    assert got[2] == "⚠ illumen: 17% full"
    assert got[3] == 17


@needs_node
def test_restore_with_a_number_that_is_not_there_or_extra_words_uses_the_usage_line():
    got = run_ts(T, """return ["/illumen-forgot restore 9", "/illumen-forgot restore x", "/illumen-forgot now"]
      .map((a) => m.answer(a, { putBack: [] }).text);""")
    assert got == ["Usage: /illumen-forgot, or /illumen-forgot restore [n…]"] * 3


@needs_node
def test_restore_hands_messages_back_to_claude_and_unknowns_are_named():
    got = run_ts(T, """return [m.answer("/illumen-forgot restore 1", { putBack: [] }),
      m.answer("/illumen-forgot restore", { putBack: [] }), m.answer("/illumen-forgot restore 2", { putBack: [0] }),
      m.answer("/nope", { putBack: [] }).text, m.answer("hello", { putBack: [] }).text];""")
    one, both, second = got[:3]
    # The plugin's own reply, a dim line saying when Claude reads it, and nothing for the prompt.
    assert one["text"] == "Put back 1 message from before the 11:24 compaction."
    assert one["note"] == "Claude reads it with your next message."
    assert one["back"] == [0] and "fill" not in one
    assert both["text"] == "Put back 2 messages from before the 11:24 compaction."
    assert both["note"] == "Claude reads them with your next message." and both["back"] == [0, 1]
    assert second["back"] == [0, 1]
    assert got[3] == "Unknown slash command: /nope. This drawing answers /illumen and /illumen-forgot."
    assert got[4] == "This is a drawing, so no model answers here. Type / for the plugin's commands."


@needs_node
def test_enter_runs_the_first_command_a_part_of_a_name_starts():
    got = run_ts(T, """return ["/illumen-f", "/il", "/", "/illumen-f restore 2", "/illumen", "/nope", "hello"].map((a) => m.resolve(a));""")
    assert got == ["/illumen-forgot", "/illumen", "/illumen", "/illumen-forgot restore 2", "/illumen", "/nope", "hello"]


@needs_node
def test_illumen_opens_the_pane_and_closes_it_again():
    got = run_ts(T, """return [m.answer("/illumen", { putBack: [], paneOpen: false }),
      m.answer("/illumen", { putBack: [], paneOpen: true })].map((a) => [a.pane, a.text]);""")
    assert got == [["open", "Opened the illumen pane. /illumen or Esc closes it."],
                   ["close", "Closed the illumen pane. /illumen opens it again."]]


@needs_node
def test_the_pane_says_how_full_and_where_it_stood_before_the_summary():
    got = run_ts(T, """const s = m.sessionAt(m.SCRIPT.length), bar = m.fullBar(s);
      return [m.paneFull(s), m.paneFull(m.sessionAt(3)).big, bar.join("").length, bar.join("").includes("┊"),
        m.PEAK.note, m.roomParts(s).map((p) => p.label), m.roomParts(s).reduce((n, p) => n + p.cells, 0)];""")
    assert got == [{"big": "17% full", "small": "34k of 200k"}, "Summarised", 34, True,
                   "83% before the summary · ┊ where it summarises",
                   ["Instructions", "Tools", "Added", "Summary", "Its work"], 34]


@needs_node
def test_tab_completes_the_highlighted_command_and_the_highlight_wraps():
    got = run_ts(T, """return [m.complete("/il", 0), m.complete("/il", 1), m.complete("/illumen-f", 0),
      m.complete("/il", 9), m.complete("/nope", 0), m.complete("hi", 0), m.complete("/illumen x", 0),
      [m.moveHighlight(0, 2, 1), m.moveHighlight(1, 2, 1), m.moveHighlight(0, 2, -1), m.moveHighlight(1, 2, -1), m.moveHighlight(0, 0, 1)],
      [m.resolve("/il", 1), m.resolve("/il", 0), m.resolve("/illumen-f restore 2", 1), m.resolve("/il x", 1)]];""")
    assert got == ["/illumen", "/illumen-forgot", "/illumen-forgot", "/illumen", None, None, None,
                   [1, 0, 1, 0, 0],
                   ["/illumen-forgot", "/illumen", "/illumen-forgot restore 2", "/illumen x"]]


@needs_node
def test_tab_has_nothing_to_complete_on_a_full_command():
    got = run_ts(T, """return [m.complete("/illumen", 0), m.complete("/illumen-forgot", 0), m.complete("/illumen", 1)];""")
    assert got == [None, None, "/illumen-forgot"]


@needs_node
def test_the_script_puts_item_one_back_and_every_later_view_says_so():
    got = run_ts(T, """const f = m.SCRIPT.findIndex((st) => st.back !== undefined);
      const typed = (n) => m.sessionAt(n).lines.filter((l) => l.line.kind === "user").map((l) => l.line.text);
      return [m.sessionAt(f).restored, m.sessionAt(f + 1).restored, m.sessionAt(m.SCRIPT.length).restored,
        m.forgotLines([0]), m.forgotLines([0, 1]), m.forgotSaid([0]), typed(m.SCRIPT.length),
        m.allBack([1], [0]), m.allBack([0], [0])];""")
    assert got[0] == [] and got[1] == [0] and got[2] == [0]
    lines = got[3]
    assert lines[2].endswith("Use the local docker one.  (restored)")
    assert lines[3].endswith("still pins v2.") and "(" not in lines[3]
    assert lines[-2] == "Claude still can't see the second one. It wasn't found word for word in the summary."
    assert lines[-1] == "/illumen-forgot restore 2    puts the second one back"
    assert "restore 1" not in "\n".join(lines)
    assert got[4][-1] == "Claude reads both again."
    assert got[5].startswith("The summary at 11:24 left out 2 things you told Claude: 1 Never run")
    assert "(restored)" in got[5] and "restore 2 puts the second one" in got[5]
    # Nothing was sent for you: the dropped rule is never typed or sent as a message of yours.
    assert got[6] == ["/compact", "run the migrations so I can test the new column", "/illumen-forgot",
                      "/illumen-forgot restore 1", "ok, run the migrations"]
    assert got[7] == [0, 1] and got[8] == [0]


@needs_node
def test_the_in_play_forgot_output_is_still_the_specs_before_the_restore():
    got = run_ts(T, "return [m.forgotLines(), m.restoreHint([]), m.restoreHint([0, 1])];")
    assert got[0][-1] == "/illumen-forgot restore 1    puts the first one back"
    assert got[1] == got[0][-1] and got[2] is None


def test_the_log_pane_and_seam_read_the_restored_items():
    from pathlib import Path
    src = Path(__file__).resolve().parent.parent / "frontend/src/components/landing"
    log = (src / "TerminalLog.tsx").read_text()
    pane = (src / "TerminalPane.tsx").read_text()
    drawing = (src / "TerminalDrawing.tsx").read_text()
    # What the script put back and what you did count the same, everywhere.
    assert "allBack(s.restored, putBack)" in drawing
    assert drawing.count("restored={restored}") == 2 and "restored={gone.restored}" in log
    # Put back is ink, not faded, in the receipt and the seam alike.
    assert "restored.includes(i) ? styles.tInk : styles.tFaded" in log
    assert "forgotCaveat(restored)" in log and "back ? BACK_WORDS" in log
    assert "put back" in pane and "restored.length" in pane


@needs_node
def test_the_seams_put_back_says_put_back_and_leaves_the_prompt_alone():
    from pathlib import Path
    src = Path(__file__).resolve().parent.parent / "frontend/src/components/landing"
    log = (src / "TerminalLog.tsx").read_text()
    drawing = (src / "TerminalDrawing.tsx").read_text()
    assert run_ts(T, "return m.BACK_WORDS;") == "put back"
    seam = log[log.index("function Seam("):log.index("function Forgot(")]
    assert '"[ Put back ]"' in seam and "aria-disabled={back || undefined}" in seam
    assert "in your prompt" not in seam and "disabled={" not in seam.replace("aria-disabled={", "")
    # It does what the restore does: it's put back, and it's said, but the prompt is not filled.
    one = drawing[drawing.index("function putBackOne("):]
    one = one[:one.index("\n  }\n")]
    assert "setPutBack(" in one and "restoredText([i])" in one and "restoredNote([i])" in one
    assert "setDraft" not in one and "caretToEnd" not in one
    for gone in ("function fill(", "out.fill", "sending"):
        assert gone not in drawing, gone
    css = (src / "TerminalDrawing.module.css").read_text()
    assert '.tBtn[aria-disabled="true"] {\n  color: var(--t-dim);' in css


def test_shift_tab_always_moves_focus_back_and_never_completes():
    from pathlib import Path
    src = (Path(__file__).resolve().parent.parent / "frontend/src/components/landing/TerminalDrawing.tsx").read_text()
    assert 'if (e.key === "Tab" && !e.shiftKey) {' in src


def test_the_menu_is_a_combobox_over_a_listbox_of_options():
    from pathlib import Path
    src = (Path(__file__).resolve().parent.parent / "frontend/src/components/landing/TerminalDrawing.tsx").read_text()
    for needle in ('role="combobox"', "aria-expanded={menu}", 'aria-autocomplete="list"',
                   'aria-controls="t-cmds"', 'role="listbox"', 'role="option"', "aria-selected={i === litAt}"):
        assert needle in src, needle


def test_the_banner_draws_the_claude_code_icon_exactly():
    import re
    from pathlib import Path

    src = Path("frontend/src/components/landing/TerminalLog.tsx").read_text()
    banner = src[src.index("function Banner()"):src.index("function Ask(")]
    path = (
        "M20.998 10.949H24v3.102h-3v3.028h-1.487V20H18v-2.921h-1.487V20H15v-2.921H9V20H7.488v-2.921H6"
        "V20H4.487v-2.921H3V14.05H0V10.95h3V5h17.998v5.949zM6 10.949h1.488V8.102H6v2.847zm10.51 0H18"
        "V8.102h-1.49v2.847z"
    )
    assert re.search(r'\bd="' + re.escape(path) + '"', banner)
    assert 'fillRule="evenodd"' in banner and 'clipRule="evenodd"' in banner
    assert 'viewBox="0 5 24 15"' in banner and "preserveAspectRatio" not in banner


def test_the_permission_prompt_has_claude_codes_words():
    from pathlib import Path
    src = Path(__file__).resolve().parent.parent / "frontend/src/components/landing"
    log = (src / "TerminalLog.tsx").read_text()
    ask = log[log.index("export function Ask("):log.index("function Spinner(")]
    for words in ("Bash command", "This command requires approval", "Do you want to proceed?",
                  '"Yes"', "Yes, and don’t ask again for: ${line.rule}", '"No"', "Esc to cancel · Tab to amend"):
        assert words in ask, words
    # Answered No, the tool call is left saying the turn stopped.
    assert 'const STOPPED = "Interrupted · What should Claude do instead?";' in log


def _session_jsx() -> str:
    """The terminal's session column as TerminalDrawing draws it, from the
    transcript to the status line."""
    from pathlib import Path
    drawing = (Path(__file__).resolve().parent.parent / "frontend/src/components/landing/TerminalDrawing.tsx").read_text()
    return drawing[drawing.index("<div className={styles.ts}>"):drawing.index("<TerminalPane")]


def test_the_transcript_comes_first_then_the_permission_prompt_then_the_prompt_box():
    jsx = _session_jsx()
    # Context suggestions stay at the prompt, with no floating note.
    assert "styles.tToast" not in jsx
    order = [jsx.index(x) for x in ("<TerminalLog", "{asking && !paused && !takenOver && <Ask line={asking} />}", "<ContextSuggestion",
                                    "<form", 'id="t-cmds"', "className={styles.tStatus}")]
    assert order == sorted(order)


def test_the_prompt_box_and_the_status_line_stay_while_claude_code_asks():
    jsx = _session_jsx()
    form = jsx[jsx.index("<form"):]
    form = form[:form.index(">")]
    # Nothing hides the prompt box: it shows while the permission prompt asks, right under it.
    assert "hidden" not in form and "asking" not in form
    # The menu and the status line take turns under it, whether or not Claude Code is asking.
    assert '<p className={styles.tStatus} hidden={menu}>' in jsx and "hidden={!menu}" in jsx
    assert jsx.count("asking") == 2


def test_the_transcript_takes_the_room_so_the_prompt_box_sits_at_the_bottom():
    import re
    from pathlib import Path
    from tests.landing_css import css_rules
    css = (Path(__file__).resolve().parent.parent / "frontend/src/components/landing/TerminalDrawing.module.css").read_text()
    rules = css_rules(re.sub(r"/\*.*?\*/", "", css, flags=re.S))

    def style(selector: str) -> dict[str, str]:
        got: dict[str, str] = {}
        for at, selectors, body in rules:
            if not at and selector in selectors:
                got.update(body)
        return got

    session, log = style(".ts"), style(".tlog")
    assert session["display"] == "flex" and session["flex-direction"] == "column"
    # The transcript grows into whatever the permission prompt, the prompt box and the status line
    # leave, starting at the top, and scrolls once it's longer.
    assert log["flex"] == "1 1 0" and log["min-height"] == "0" and log["overflow-y"] == "auto"
    assert "justify-content" not in log
    # Nothing pushes the prompt box down or holds it up but the transcript.
    for part in (".tAsk", ".tPrompt", ".tStatus", ".tCmds"):
        assert not {"flex", "flex-grow", "margin-top", "position"} & set(style(part)), part


def test_the_prompt_box_does_not_light_up_when_it_has_focus():
    import re
    from pathlib import Path
    css = (Path(__file__).resolve().parent.parent / "frontend/src/components/landing/TerminalDrawing.module.css").read_text()
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    assert not re.search(r"\.tPrompt[^{,]*:(focus|focus-within|focus-visible|active)", css)


def test_the_newest_line_stays_in_view_when_the_transcript_has_less_room():
    from pathlib import Path
    drawing = (Path(__file__).resolve().parent.parent / "frontend/src/components/landing/TerminalDrawing.tsx").read_text()
    # Each step (the permission prompt coming or going among them) shows the newest line.
    assert "if (log) log.scrollTop = log.scrollHeight;\n  }, [at, outputs, seamOpen, hidden]);" in drawing
    # Squeezed by anything else, it keeps the newest line in view if it was, and stops watching once it's gone.
    room = drawing[drawing.index("let tall = log.clientHeight;"):]
    room = room[:room.index("}, []);")]
    assert "new ResizeObserver(" in room and "watch.observe(log);" in room and "watch.disconnect()" in room
    assert "if (tall < was && below <= was - tall + 1) log.scrollTop = log.scrollHeight;" in room
