"use client";

import {
  type FormEvent,
  type KeyboardEvent as ReactKeyEvent,
  type Ref,
  type RefObject,
  useCallback,
  useEffect,
  useImperativeHandle,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import kit from "@/app/(landing)/page.module.css";
import { AppIcon, cx, dashFor, Ring } from "./AppParts";
import { copyText } from "./CopyButton";
import { reducedMotion } from "./motion";
import {
  allBack,
  answer,
  complete,
  END_PCT,
  ENTER_MS,
  FORGOT,
  forgotSaid,
  LEFT_OUT,
  letterMs,
  matches,
  moveHighlight,
  resolve,
  restoredNote,
  restoredText,
  SCRIPT,
  sessionAt,
  showsMenu,
  spinAt,
  statusText,
} from "./terminal";
import TerminalLog, { Ask, type Output } from "./TerminalLog";
import TerminalPane from "./TerminalPane";
import { useToast } from "./Toast";
import TryRow from "./TryRow";
import { useCellSelection } from "./useCellSelection";
import { useInView } from "./useInView";
import styles from "./TerminalDrawing.module.css";
import { BRIEFS, PREPARE, briefText, briefCommand, briefFor, currentRun, changeBrief, initialBrief, type BriefAction } from "./taskBrief";
import ContextSuggestion from "./ContextSuggestion";
import { useAutoBriefSend } from "./useAutoBriefSend";
import { useEventCallback } from "./useEventCallback";
import { useDocumentVisible } from "./useDocumentVisible";

// The hero's second view: Claude Code in a pitch-black terminal with the
// illumen plugin, one made-up session in ~/invoice-service. It plays once on
// screen, at about the pace Claude Code works: /compact, the summary, the
// plugin's seam row and status line; then a message, a tool
// call Claude Code asks about (its prompt shows right above the prompt box),
// the plugin's command and its restore, which hands the dropped rule back to
// Claude, then your next message and the turn that follows, which keeps to
// it. The transcript runs down from the top and the prompt box stays at the
// bottom. The prompt answers the plugin's two commands (a menu lists them
// once you type "/"), and its small pane says how full it is and what it
// forgot. No model runs here.

/** What the window bar and the try row can ask of the drawing. */
export type TerminalDrawingHandle = {
  /** Jumps the session to its end if it's playing. */
  skip(): void;
  /** Plays the session again from the start, dropping what you ran. */
  replay(): void;
  /** Runs a command at the prompt, as if typed and sent. */
  run(command: string): void;
  /** Opens the plugin's pane (lights it if it's open); Esc closes it and
   * focus goes back to `opener`. */
  openPane(opener?: HTMLElement | null): void;
};

/** How long "[ Copied ]" stays, in ms. */
const COPIED_MS = 1400;
/** The pane opens by itself only on a terminal this wide; narrower, it would
 * cover the transcript. */
const PANE_MIN = 700;

export default function TerminalDrawing({
  ref,
  hidden = false,
  onPlayingChange,
}: {
  ref?: Ref<TerminalDrawingHandle>;
  hidden?: boolean;
  /** Called when the session starts or stops playing, for the window bar's Skip / Replay. */
  onPlayingChange?: (playing: boolean) => void;
}) {
  const say = useToast();
  const rootRef = useRef<HTMLDivElement>(null);
  const logRef = useRef<HTMLDivElement>(null);
  const paneRef = useRef<HTMLDivElement>(null);
  const fieldRef = useRef<HTMLInputElement>(null);
  const probeRef = useRef<HTMLElement>(null);
  // One column, in px, measured over a hundred of them (one alone is
  // rounded to 1/64 px, which drifts a pixel every hundred or so columns).
  const chPx = useRef(0);
  // Where focus goes back when Esc closes the pane.
  const opener = useRef<HTMLElement | null>(null);
  const asked = useRef(0);
  // Tab completed a command in the prompt: the caret goes to its end.
  const caretToEnd = useRef(false);
  const copyTimer = useRef<ReturnType<typeof setTimeout>>(undefined);
  // The frame that says a command's answer, after the status line is emptied.
  const sayFrame = useRef(0);
  const cursorFrame = useRef<number | null>(null);
  const onPlaying = useRef(onPlayingChange);
  useEffect(() => {
    onPlaying.current = onPlayingChange;
  });
  const seen = useInView(rootRef, { threshold: 0.3 });
  const documentVisible = useDocumentVisible();
  // Selected text shows as a terminal shows it: whole cells, colours swapped.
  useCellSelection(rootRef, probeRef);

  // How far the script is. The server and the first client render draw the
  // finished session (as a thumbnail or a no-JS reader sees it); on the
  // client, with motion allowed, it goes back to the start and plays the
  // first time it's seen.
  const [at, setAt] = useState(SCRIPT.length);
  // How many letters of the step's typing are in the prompt.
  const [typed, setTyped] = useState(0);
  const [started, setStarted] = useState(false);
  // When the step now waiting began to wait (performance.now()): the
  // spinner counts from it.
  const [waitFrom, setWaitFrom] = useState(0);
  const [draft, setDraft] = useState("");
  // Which match in the menu is lit (Enter runs it, Tab completes it).
  const [lit, setLit] = useState(0);
  const [outputs, setOutputs] = useState<Output[]>([]);
  const [brief, setBrief] = useState(initialBrief);
  const [takenOver, setTakenOver] = useState(false);
  const [responding, setResponding] = useState<number | null>(null);
  const sentBriefs = useRef(new Set<string>());
  const [reviewing, setReviewing] = useState(false);
  const [suggestionVersion, setSuggestionVersion] = useState(0);
  const [paused, setPaused] = useState(false);
  // What a screen reader hears after a command.
  const [said, setSaid] = useState("");
  const [seamOpen, setSeamOpen] = useState(false);
  // The gone messages you put back (the seam's Put back, or a restore), by index.
  const [putBack, setPutBack] = useState<number[]>([]);
  const [forgotSeen, setForgotSeen] = useState(false);
  const [paneOpen, setPaneOpen] = useState(false);
  const [flash, setFlash] = useState(0);
  const [copied, setCopied] = useState<number | null>(null);
  // The block cursor: the caret's column, how far the field has scrolled,
  // whether the field has focus (hollow when it hasn't), and whether the
  // caret's column is in the field's visible width.
  const [cursor, setCursor] = useState({ pos: 0, scroll: 0, focused: false, inView: true });

  const done = at >= SCRIPT.length;
  const readyBrief = brief.active && brief.choices[brief.target] === "use" && !currentRun(brief);
  const s = useMemo(() => sessionAt(at), [at]);
  const step = done ? null : SCRIPT[at];
  const typing = paused || takenOver || readyBrief ? null : step?.type !== undefined && typed > 0 ? step.type.slice(0, typed) : null;
  const last = s.lines.length ? s.lines[s.lines.length - 1].line : null;
  // Put back by the script or by you: Claude reads them with the next message.
  const restored = useMemo(() => allBack(s.restored, putBack), [s.restored, putBack]);
  // Claude Code's spinner while a turn runs, and its permission prompt while
  // it asks, right above the prompt box and the status line, which stay put.
  const spin = useMemo(() => spinAt(at), [at]);
  const asking = last?.kind === "ask" && last.choice !== "no" ? last : null;
  const live = started && seen && documentVisible && !hidden && !paused && !takenOver;
  const status = statusText(s, { forgotSeen, putBack: restored.length });
  const placeholder = brief.active && brief.choices[brief.target] === "use" && !currentRun(brief)
    ? briefFor("plugin", brief).title : done ? `Try ${FORGOT}` : "";
  const menu = showsMenu(draft);
  const found = matches(draft);
  const litAt = Math.min(lit, Math.max(found.length - 1, 0));
  const wide = () => (rootRef.current?.clientWidth ?? 0) >= PANE_MIN;
  const agentBusy = !takenOver && (spin !== null || asking !== null);
  const deliveryStatus = useAutoBriefSend(readyBrief ? `${brief.taskIndex}-${brief.target}` : null,
    agentBusy || responding !== null, reviewing, hidden, () => actOnSuggestion({ run: true }));
  useEffect(() => {
    if (readyBrief && paused && !reviewing && agentBusy) setPaused(false);
  }, [readyBrief, paused, reviewing, agentBusy]);
  useEffect(() => {
    if (responding === null || hidden) return;
    const timer = setTimeout(() => {
      setOutputs(all => all.map(output => output.id === responding ? { ...output, pending: false } : output));
      setResponding(null);
    }, 900);
    return () => clearTimeout(timer);
  }, [responding, hidden]);

  // Play the entire original session first, then prepare the next task.
  // With reduced motion, show the completed session immediately.
  useLayoutEffect(() => {
    if (reducedMotion()) setAt(SCRIPT.length);
    else setAt(0);
  }, []);

  // Seen for the first time, in its view: it plays, once.
  useEffect(() => {
    if (seen && !hidden) setStarted(true);
  }, [seen, hidden]);

  // One step at a time, a letter at a time while it types, and only while
  // it's on screen in its view. A wait put off (the view went) starts again
  // in full, and the spinner's count with it.
  useEffect(() => {
    if (!started || !seen || !documentVisible || hidden || paused || done || takenOver) return;
    const st = SCRIPT[at];
    if (st.type !== undefined && typed < st.type.length) {
      const t = setTimeout(() => setTyped((n) => n + 1), typed === 0 ? st.wait : letterMs(st.type, typed));
      return () => clearTimeout(t);
    }
    setWaitFrom(performance.now());
    const t = setTimeout(
      () => {
        setAt(at + 1);
        setTyped(0);
        setWaitFrom(performance.now());
      },
      st.type !== undefined ? ENTER_MS : st.wait,
    );
    return () => clearTimeout(t);
  }, [started, seen, documentVisible, hidden, paused, done, takenOver, at, typed]);

  useEffect(() => {
    onPlaying.current?.((!takenOver && !done) || responding !== null);
  }, [done, takenOver, responding]);

  // Each time the view shows, the pane opens on a wide terminal, measured
  // now that it's laid out, and unlit: only a command lights it. It closes
  // when the view goes.
  useLayoutEffect(() => {
    opener.current = null;
    setFlash(0);
    setPaneOpen(!hidden && (rootRef.current?.clientWidth ?? 0) >= PANE_MIN);
  }, [hidden]);

  // The newest line in view, inside the terminal only (never the page).
  useLayoutEffect(() => {
    const log = logRef.current;
    if (log) log.scrollTop = log.scrollHeight;
  }, [at, outputs, seamOpen, hidden]);

  // The transcript has less room when something comes in at the bottom (the
  // command menu or context shelf) or the window gets
  // shorter: if its newest line was in view, it stays in view.
  useEffect(() => {
    const log = logRef.current;
    if (!log || typeof ResizeObserver === "undefined") return;
    let tall = log.clientHeight;
    const watch = new ResizeObserver(() => {
      const was = tall;
      tall = log.clientHeight;
      const below = log.scrollHeight - log.scrollTop - tall;
      if (tall < was && below <= was - tall + 1) log.scrollTop = log.scrollHeight;
    });
    watch.observe(log);
    return () => watch.disconnect();
  }, []);

  const placeCursor = useCallback(() => {
    const f = fieldRef.current;
    if (!f || rootRef.current?.hidden) return;
    if (!chPx.current) {
      const hundred = probeRef.current?.getBoundingClientRect().width ?? 0;
      if (hundred > 0) chPx.current = hundred / 100;
    }
    const pos = f.selectionStart ?? f.value.length;
    // Chrome scrolls a field back to its start when it loses focus, so the
    // caret's column can lie past either edge: the block hides there rather
    // than sit on the prompt's border or be cut. A field scrolled to its end
    // puts the caret up to a pixel past its width, where Chrome draws its own.
    const x = pos * chPx.current - f.scrollLeft;
    const next = {
      pos,
      scroll: f.scrollLeft,
      focused: document.activeElement === f,
      inView: chPx.current === 0 || (x > -1 && x < f.clientWidth + 1),
    };
    setCursor((c) =>
      c.pos === next.pos && c.scroll === next.scroll && c.focused === next.focused && c.inView === next.inView
        ? c
        : next,
    );
  }, []);
  // Now, and again once the browser has moved the caret and scrolled the field.
  const followCaret = useCallback(() => {
    if (cursorFrame.current !== null) return;
    cursorFrame.current = requestAnimationFrame(() => {
      cursorFrame.current = null;
      placeCursor();
    });
  }, [placeCursor]);

  // The prompt changed without a key (a command ran, Tab completed one).
  useLayoutEffect(() => {
    const f = fieldRef.current;
    if (f && caretToEnd.current) {
      caretToEnd.current = false;
      f.focus({ preventScroll: true });
      f.setSelectionRange(f.value.length, f.value.length);
      // Chrome doesn't scroll a field to a caret set from script (and focus()
      // does nothing to a field that has focus), so the end is brought in view.
      f.scrollLeft = f.scrollWidth;
    }
    followCaret();
  }, [draft, placeholder, followCaret]);

  // The field changed width (the pane slid in or out, the window changed):
  // Chrome clamped its scroll and moves no caret, so the caret is kept in
  // view while the field has focus, and the block follows it.
  useEffect(() => {
    const f = fieldRef.current;
    if (!f || typeof ResizeObserver === "undefined") return;
    const watch = new ResizeObserver(() => {
      const hundred = probeRef.current?.getBoundingClientRect().width ?? 0;
      chPx.current = hundred > 0 ? hundred / 100 : 0;
      if (document.activeElement === f) {
        const pos = f.selectionStart ?? f.value.length;
        const ch = chPx.current;
        const x = pos * ch - f.scrollLeft;
        if (pos === f.value.length) f.scrollLeft = f.scrollWidth;
        else if (ch && x < 0) f.scrollLeft = pos * ch;
        else if (ch && x + ch > f.clientWidth) f.scrollLeft = pos * ch + ch - f.clientWidth;
      }
      followCaret();
    });
    watch.observe(f);
    return () => watch.disconnect();
  }, [followCaret]);

  const closePane = useCallback((refocus: boolean) => {
    const back = opener.current;
    const inside = paneRef.current?.contains(document.activeElement) ?? false;
    opener.current = null;
    setPaneOpen(false);
    setFlash(0);
    if (!refocus) return;
    if (back?.isConnected) back.focus({ preventScroll: true });
    else if (inside) fieldRef.current?.focus({ preventScroll: true });
  }, []);

  // Esc closes the pane while you're in the hero (or nowhere), and focus
  // goes back to what opened it.
  useEffect(() => {
    if (hidden || !paneOpen) return;
    function onKey(e: KeyboardEvent) {
      const root = rootRef.current;
      if (e.key !== "Escape" || !root || root.closest("[inert]")) return;
      const now = document.activeElement;
      const hero = root.closest("section") ?? root;
      if (!(now === document.body || (now && hero.contains(now)))) return;
      e.preventDefault();
      closePane(true);
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [hidden, paneOpen, closePane]);

  useEffect(
    () => () => {
      clearTimeout(copyTimer.current);
      cancelAnimationFrame(sayFrame.current);
      if (cursorFrame.current !== null) cancelAnimationFrame(cursorFrame.current);
    },
    [],
  );

  /** Jumps to the session's end, if it's still playing (or waiting to). */
  function skip() {
    if (takenOver) {
      setResponding(null);
      setOutputs(all => all.map(output => ({ ...output, pending: false })));
      return;
    }
    setPaused(false);
    if (done) return;
    setAt(SCRIPT.length);
    setTyped(0);
  }

  /** Plays from the start; what you ran and put back is taken out. */
  function replay() {
    setTakenOver(false);
    setResponding(null);
    sentBriefs.current.clear();
    setReviewing(false);
    setSuggestionVersion(version => version + 1);
    setPaused(false);
    setOutputs([]);
    setBrief(initialBrief());
    cancelAnimationFrame(sayFrame.current);
    setSaid("");
    setSeamOpen(false);
    setPutBack([]);
    setForgotSeen(false);
    setFlash(0);
    setCopied(null);
    setDraft("");
    setTyped(0);
    // Nothing travels with reduced motion: the session is simply at its end.
    if (reducedMotion()) setAt(SCRIPT.length);
    else setAt(0);
    setStarted(seen);
    opener.current = null;
    setPaneOpen(wide());
  }

  function openPane(from: HTMLElement | null) {
    if (!paneOpen) {
      opener.current = from;
      setPaneOpen(true);
    }
    setFlash((n) => n + 1);
  }

  /** Says `text` to a screen reader: the status line is emptied first, then
   * filled a frame later, so the same answer twice is heard twice. */
  function announce(text: string) {
    setSaid("");
    cancelAnimationFrame(sayFrame.current);
    sayFrame.current = requestAnimationFrame(() => setSaid(text));
  }

  function run(command: string) {
    const ask = command.trim();
    if (!ask) return;
    if (briefCommand(ask)?.run) { actOnSuggestion({ run: true }); return; }
    const isPreparation = ask.split(/\s+/)[0] === PREPARE;
    if (isPreparation) {
      setPaused(!done && !takenOver);
    } else skip();
    const had = allBack(sessionAt(isPreparation || takenOver ? at : SCRIPT.length).restored, putBack);
    const result = answer(ask, { putBack: had, paneOpen });
    const nextBrief = result.brief ? changeBrief(brief, result.brief, "plugin") : brief;
    if (result.brief) setBrief(nextBrief);
    const out = result.brief ? { ...result, text: briefText("plugin", nextBrief),
      note: "Review the sources, then use or skip this context." } : result;
    const id = ++asked.current;
    setOutputs((all) => [...all, { id, ask, kind: out.kind, text: out.text, note: out.note }].slice(-3));
    announce(out.text === undefined ? forgotSaid(had) : [out.text, out.note].filter(Boolean).join(" "));
    if (out.forgot) setForgotSeen(true);
    if (out.back) setPutBack(out.back);
    if (out.pane === "open") openPane(null);
    if (out.pane === "close") closePane(false);
    setDraft(result.brief?.choice === "use" ? briefFor("plugin", nextBrief).title : "");
  }

  function actOnSuggestion(action: BriefAction) {
    if (action.run && (agentBusy || responding !== null)) return false;
    const runId = `${brief.taskIndex}-${brief.target}`;
    if (action.run && sentBriefs.current.has(runId)) return false;
    if (action.choice === undefined && !action.run) setPaused(!done && !takenOver);
    if (action.choice === "use") setPaused(false);
    const next = changeBrief(brief, action, "plugin");
    setBrief(next);
    if (action.run && next !== brief) {
      sentBriefs.current.add(runId);
      const id = ++asked.current;
      setTakenOver(true);
      setPaused(false);
      setTyped(0);
      setDraft("");
      setResponding(reducedMotion() ? null : id);
      setOutputs(all => [...all, { id, ask: briefFor("plugin", brief).title, kind: "text" as const,
        text: briefText("plugin", next), note: "Example response · context recorded.", pending: !reducedMotion() }].slice(-3));
      announce("Example request recorded with the context you selected.");
    } else if (action.choice !== undefined) {
      setDraft(previous => action.choice === "use" ? briefFor("plugin", next).title
        : previous === briefFor("plugin", brief).title ? "" : previous);
      announce(action.choice === "use" ? "Context added. The sample task will send automatically after 1.5 seconds, when the current reply finishes." : "Context suggestion updated for this task.");
    }
  }

  /** The seam's Put back: what /illumen-forgot restore does for that one. It
   * goes back to Claude, which reads it with your next message, and the
   * prompt is left as it is. */
  function putBackOne(i: number) {
    if (restored.includes(i)) return;
    setPutBack((all) => allBack(all, [i]));
    announce(`${restoredText([i])} ${restoredNote([i])}`);
  }

  async function copy(i: number) {
    if (!(await copyText(LEFT_OUT[i]))) {
      say("Couldn't copy here.");
      return;
    }
    setCopied(i);
    clearTimeout(copyTimer.current);
    copyTimer.current = setTimeout(() => setCopied(null), COPIED_MS);
  }

  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if ((!draft.trim() || draft === briefFor("plugin", brief).title) && readyBrief) {
      actOnSuggestion({ run: true });
      return;
    }
    run(resolve(draft, litAt));
  }

  /** Tab completes the lit command and the arrows move the light, while the
   * menu has matches; with no menu the keys are left alone (Tab moves focus). */
  function menuKey(e: ReactKeyEvent<HTMLInputElement>) {
    if (!found.length || e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.key === "Tab" && !e.shiftKey) {
      const name = complete(draft, litAt);
      if (name === null) return;
      e.preventDefault();
      setLit(0);
      setDraft(name);
      caretToEnd.current = true;
    } else if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      setLit(moveHighlight(litAt, found.length, e.key === "ArrowDown" ? 1 : -1));
    }
  }

  useImperativeHandle(ref, () => ({
    skip,
    replay,
    run,
    openPane: (el) => {
      skip();
      openPane(el ?? null);
    },
  }));

  const field = () => fieldRef.current?.focus();
  const under = draft ? draft[cursor.pos] || " " : placeholder[0] || " ";
  const onCopy = useEventCallback(copy);
  const onPutBack = useEventCallback(putBackOne);
  const onSeam = useCallback(() => setSeamOpen(value => !value), []);
  const onPrepare = useEventCallback(() => run(PREPARE));
  const onForgot = useEventCallback(() => run(FORGOT));
  const onSuggestion = useEventCallback(actOnSuggestion);
  const onResume = useCallback(() => {
    setPaused(false);
    setBrief(previous => previous.active ? { ...previous, active: false } : previous);
  }, []);

  return (
    <div
      ref={rootRef}
      className={cx(styles.tv, paneOpen && styles.paneOpen)}
      id="view-plugin"
      role="tabpanel"
      aria-labelledby="tab-plugin"
      hidden={hidden}
    >
      <div className={styles.ts}>
        <TerminalLog
          logRef={logRef}
          s={s}
          spin={takenOver ? null : spin}
          since={waitFrom}
          live={live}
          outputs={outputs}
          seamOpen={seamOpen}
          onSeam={onSeam}
          restored={restored}
          copied={copied}
          onCopy={onCopy}
          onPutBack={onPutBack}
        />

        {/* Claude Code's permission prompt, under the transcript and right above the prompt box,
            which stays at the bottom: the transcript has that much less room while it asks. */}
        {asking && !paused && !takenOver && <Ask line={asking} />}

        <ContextSuggestion key={suggestionVersion} scope="plugin" state={brief} onAction={onSuggestion}
          paused={paused} onResume={onResume}
          deliveryStatus={deliveryStatus ?? (responding !== null ? "Agent working…" : undefined)}
          responding={responding !== null} onReviewChange={setReviewing} />
        <form className={styles.tPrompt} autoComplete="off" onSubmit={submit}>
          <span aria-hidden="true">❯</span>
          <span className={styles.tTyped} aria-hidden="true" hidden={typing === null}>
            {typing}
            <i className={styles.tCaret} />
          </span>
          <span className={styles.tIn}>
            <label className={kit.sr} htmlFor="t-field">
              Type at Claude Code&apos;s prompt. Type / for commands.
            </label>
            <input
              ref={fieldRef}
              id="t-field"
              spellCheck={false}
              placeholder={placeholder}
              value={draft}
              onChange={(e) => {
                // Editing takes over the prompt without advancing the transcript.
                setPaused(!done);
                setBrief(previous => previous.active ? { ...previous, active: false } : previous);
                setDraft(e.target.value);
                setLit(0);
                followCaret();
              }}
              role="combobox"
              aria-expanded={menu}
              aria-autocomplete="list"
              aria-controls="t-cmds"
              aria-activedescendant={menu && found.length ? `t-cmd-${litAt}` : undefined}
              onKeyDown={(e) => {
                menuKey(e);
                followCaret();
              }}
              onKeyUp={followCaret}
              onClick={followCaret}
              onSelect={followCaret}
              onFocus={followCaret}
              onBlur={followCaret}
            />
            {/* A steady block over the character at the caret, which it shows inverted. */}
            <i
              className={cx(styles.tCursor, !cursor.focused && styles.idle)}
              aria-hidden="true"
              hidden={typing !== null || !cursor.inView}
              style={{ left: `calc(${cursor.pos}ch - ${cursor.scroll}px)` }}
            >
              {under}
            </i>
            <span className={styles.tMeasure} aria-hidden="true">
              <i ref={probeRef} />
            </span>
          </span>
        </form>

        {/* Claude Code lists commands under the prompt once you type "/", and only until a space,
            in place of the status line. */}
        <ul className={styles.tCmds} id="t-cmds"
          role="listbox"
          aria-label="Commands that match what you typed"
          hidden={!menu}
        >
          {menu && !found.length && <li role="option" aria-selected="false" aria-disabled="true" className={styles.tDim}>No command starts with {draft.trim()}</li>}
          {found.map((c, i) => (
            <li key={c.name} role="presentation">
              <button
                type="button"
                id={`t-cmd-${i}`}
                role="option"
                aria-selected={i === litAt}
                tabIndex={-1}
                className={cx(i === litAt && styles.on)}
                onClick={() => {
                  run(c.name);
                  field();
                }}
              >
                <span className={styles.tInk}>
                  {/* The lit row starts with Claude Code's pointer, so it shows without colour. */}
                  <span className={styles.ptr} aria-hidden="true">
                    {i === litAt ? "❯" : ""}
                  </span>
                  {c.name}
                </span>
                <span className={styles.about}>{c.about}</span>
              </button>
            </li>
          ))}
        </ul>

        {/* Claude Code's permission mode (and, while a turn runs, how to stop
            it), then the plugin's status line; the command menu takes its place. */}
        <p className={styles.tStatus} hidden={menu}>
          <span className={styles.tMode}>⏵⏵ auto mode on</span>
          {spin && <span className={styles.tHint}> · esc to interrupt</span>}
          <span className={styles.tPlug}>
            {status && <span aria-hidden="true"> · </span>}
            {status}
          </span>
        </p>
        <p className={kit.sr} role="status">
          {said}
        </p>
        {/* The selected cells of the menu, the prompt and the status line. */}
        <div className={styles.tSel} aria-hidden="true" />
      </div>

      <TerminalPane
        onPrepare={onPrepare}
        briefSummary={brief.choices[brief.target] === "use" ? `${brief.target === "reviewer" ? "Reviewer" : "Next task"}: ${BRIEFS.plugin[brief.target].tokens} tokens queued` : undefined}
        paneRef={paneRef}
        s={s}
        restored={restored}
        open={paneOpen}
        flash={flash}
        onForgot={onForgot}
      />
    </div>
  );
}

/** Primary terminal features, with the remaining preparation commands in More actions. */
export function TerminalTryRow({ term }: { term: RefObject<TerminalDrawingHandle | null> }) {
  return (
    <TryRow id="try-plugin" label="Try it in the terminal" lead="Terminal demo · type / for commands" more={<>
      <button type="button" data-tcmd="use" onClick={() => term.current?.run(`${PREPARE} use`)}>Use context</button>
      <button type="button" data-tcmd="skip-brief" onClick={() => term.current?.run(`${PREPARE} skip`)}>Skip context</button>
      <button type="button" data-tcmd="run-brief" onClick={() => term.current?.run(`${PREPARE} run`)}>Run sample task</button>
      <button type="button" data-tcmd="reviewer" onClick={() => term.current?.run(`${PREPARE} reviewer`)}><AppIcon name="agents" small />Prepare reviewer</button>
      <button type="button" data-tcmd="next-brief" onClick={() => term.current?.run(`${PREPARE} next`)}>Related task</button>
    </>}>
      <button type="button" data-tcmd="prepare" title={PREPARE} onClick={() => term.current?.run(PREPARE)}><AppIcon name="compose" small />Prepare context</button>
      <button type="button" data-tcmd="pane" onClick={(e) => term.current?.openPane(e.currentTarget)}>
        <Ring dash={dashFor(END_PCT)} />Inspect context
      </button>
      <button type="button" data-tcmd="forgot" title={FORGOT} onClick={() => term.current?.run(FORGOT)}>
        <AppIcon name="eyeOff" small />Recover context
      </button>
    </TryRow>
  );
}
