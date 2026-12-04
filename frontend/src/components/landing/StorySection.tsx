"use client";

import { type CSSProperties, Fragment, useEffect, useLayoutEffect, useRef, useState } from "react";
import kit from "@/app/(landing)/page.module.css";
import { tokensText } from "@/lib/landing";
import { AppIcon, cx } from "./AppParts";
import { Icon } from "./Icons";
import { reducedMotion } from "./motion";
import {
  barOf,
  LOOP,
  MOVES,
  NEXT,
  PARTS,
  REPLY,
  REWRITE,
  stateAt,
  STEPS,
  SUGGESTION,
  TURN,
  TURNS,
  WINDOW,
} from "./story";
import { useQuoteWire } from "./storyHooks";
import styles from "./StorySection.module.css";
import { glideToStep, useActiveStep } from "./useActiveStep";
import { useInView } from "./useInView";
import StoryBackdrop from "./StoryBackdrop";

// How it works: a chat's context as the one object the model reads, in four
// steps: that it's read whole, every turn, then the loop of inspecting it,
// fixing it and checking the fix. The figure is that object, a card with a
// row for each part, and each step shows more of what you can do with it:
// inspect what takes the room and the line an answer quoted; fix it, taking
// out what's stale and using the rewrite illumen suggests, with what that
// costs the cache; and check it two ways: the next request carries the fix
// and its answer draws on it, and the test it fixed passes. The server
// render shows step 1 complete; below the fold, the rows stack in the first
// time the figure comes into view. Where the screen is tall enough, the
// figure pins while the steps scroll past it and the scroll chooses the
// step; the stepper and Next scroll to a step. Elsewhere the clicks choose
// it. Beside the card, the section's head pins for the opening step; later
// steps replace it with their words in the same pinned composition.

const COUNT_MS = 700;
/** The rows stacking in, and the count climbing with them. */
const STACK_MS = 1100;
/** Fixing strikes the row it takes out this long before the row folds away
 * and the ring drops (StorySection.module.css, .row.out). */
const FOLD_MS = 450;
/** Fixing, move by move, from the strike: once the row has folded away and
 * the cache line has settled under it, illumen's suggestion comes in; once
 * there's been time to read it, it's used, and the summary is rewritten. */
const MOVE_AT = [0, 1300, 3000];
/** Using the suggestion: its button is pressed this long before the
 * rewrite. */
const PRESS_MS = 280;
/** The quote's line waits for the rows to settle before it's drawn. */
const WIRE_MS = 650;
/** The ring's circumference: r = 15. */
const RING = 94.2;
/** Each part's name, as its row names it. */
const LABELS: Record<string, string> = Object.fromEntries(PARTS.map((p) => [p.id, p.label]));

/** A pen, for the part rewritten. */
function PenIcon() {
  return (
    <svg className={`${kit.ic} ${kit.icSm}`} viewBox="0 0 16 16" aria-hidden="true">
      <path d="M10.6 3.2a1.5 1.5 0 0 1 2.2 2.2L6 12.2l-3 .8.8-3zM9.4 4.4l2.2 2.2" />
    </svg>
  );
}

/** The loop the last three steps make: Inspect → Fix → Check, and round
 * again. The word for the step being read is lit. Said once under the head
 * where the steps run under the card, and beside the step numbers where
 * they're shown beside it; there, a screen reader already hears each step. */
function Loop({ step, className, quiet }: { step: number; className: string; quiet?: boolean }) {
  return (
    <p className={cx(styles.loop, className)} aria-hidden={quiet || undefined}>
      {LOOP.map((word, i) => (
        <Fragment key={word}>
          {i > 0 && (
            <span className={styles.arrow} aria-hidden="true">
              →
            </span>
          )}
          <span className={cx(styles.loopWord, step === i + 1 && styles.on)}>{word}</span>
        </Fragment>
      ))}
      <span className={styles.again} aria-hidden="true">
        ↻
      </span>
    </p>
  );
}

type Stack = "done" | "armed" | "play";

export default function StorySection() {
  const [step, setStep] = useState(0);
  // Whether the last change travels there: off, every part is simply in place.
  const [fresh, setFresh] = useState(false);
  // The rows stacking in: "done" as the server draws them, "armed" (hidden,
  // waiting for the figure to come into view) or "play".
  const [stack, setStack] = useState<Stack>("done");
  const [shownTokens, setShownTokens] = useState(stateAt(0).tokens);
  // How long the ring waits before it moves: while fixing strikes a row.
  const [ringWait, setRingWait] = useState(0);
  // How many of the moves fixing has made: all of them at rest, one by one
  // as it travels to them.
  const [made, setMade] = useState<number>(MOVES.length);
  // Whether the suggestion's button is being pressed, just before it's used.
  const [pressing, setPressing] = useState(false);

  const counting = useRef(0);
  const shown = useRef(shownTokens);
  const fixing = useRef<number[]>([]);
  // The step shown and the stack, as go() last set them, for a choice made before a render.
  const now = useRef(0);
  const stacked = useRef<Stack>("done");
  const storyRef = useRef<HTMLDivElement>(null);
  const stageRef = useRef<HTMLDivElement>(null);
  const figRef = useRef<HTMLDivElement>(null);
  const saidRef = useRef<HTMLElement>(null);
  const sourceRef = useRef<HTMLElement>(null);
  const stepRefs = useRef<(HTMLLIElement | null)[]>([]);
  const parts = { story: storyRef, steps: stepRefs, stage: stageRef };
  const seen = useInView(figRef, { once: true, threshold: 0.35 });
  const wire = useQuoteWire(figRef, saidRef, sourceRef, step === 1 && stack !== "armed", fresh ? WIRE_MS : 0);

  useEffect(
    () => () => {
      counting.current++;
      fixing.current.forEach(clearTimeout);
    },
    [],
  );

  // `still` puts the count in place at once; `wait` holds it before it moves.
  function countTo(to: number, { still = false, ms = COUNT_MS, wait = 0 } = {}) {
    const run = ++counting.current;
    const start = shown.current;
    if (still || reducedMotion() || start === to) {
      shown.current = to;
      setShownTokens(to);
      return;
    }
    const t0 = performance.now() + wait;
    const tick = (t: number) => {
      if (run !== counting.current) return;
      const p = Math.min(1, Math.max(0, (t - t0) / ms));
      const eased = 1 - Math.pow(1 - p, 3);
      shown.current = Math.round(start + (to - start) * eased);
      setShownTokens(shown.current);
      if (p < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }

  function setStacked(next: Stack) {
    stacked.current = next;
    setStack(next);
  }

  // Below the fold when the page opens, the rows wait to stack in.
  useLayoutEffect(() => {
    const fig = figRef.current;
    if (!fig || reducedMotion() || typeof IntersectionObserver === "undefined") return;
    if (fig.getBoundingClientRect().top < window.innerHeight) return;
    setStacked("armed");
    shown.current = 0;
    setShownTokens(0);
  }, []);

  // The first time the figure comes into view, on step 1, they stack in and
  // the ring fills.
  useEffect(() => {
    if (!seen || stacked.current !== "armed") return;
    setStacked("play");
    setFresh(true);
    setRingWait(0);
    countTo(stateAt(0).tokens, { ms: STACK_MS });
  });

  useEffect(() => {
    if (stack !== "play") return;
    const done = setTimeout(() => setStacked("done"), STACK_MS + 600);
    return () => clearTimeout(done);
  }, [stack]);

  // `still` puts the step in place without travelling there.
  function go(next: number, still = false) {
    const prev = now.current;
    now.current = next;
    setStep(next);
    const moving = !still && !reducedMotion();
    setFresh(moving);
    if (stacked.current === "armed") {
      if (next === 0) return;
      setStacked("done");
    }
    // Fixing makes its moves one by one where it travels there from an
    // unfixed step: the part taken out, the suggestion, then its button
    // pressed and the rewrite. Anywhere else they are all made at once:
    // Check it is the turn after them, so they are already made.
    fixing.current.forEach(clearTimeout);
    fixing.current = [];
    setPressing(false);
    const folds = moving && next >= 2 && prev < 2;
    const fixes = folds && next === 2;
    if (next < 2) setMade(0);
    else if (!fixes) setMade(MOVES.length);
    else {
      setMade(1);
      const used = MOVE_AT[MOVES.length - 1];
      fixing.current = [
        ...MOVE_AT.slice(1).map((at, i) => window.setTimeout(() => setMade(i + 2), at)),
        window.setTimeout(() => setPressing(true), used - PRESS_MS),
      ];
    }
    // The ring waits for the strike.
    const wait = folds ? FOLD_MS : 0;
    setRingWait(wait);
    countTo(stateAt(next).tokens, { still, wait });
  }

  // As the steps scroll past the pinned figure, it shows the one being read.
  useActiveStep(parts, (next, first) => {
    if (next !== now.current) go(next, first);
  });

  // The stepper and Next: where the figure pins, scroll to the step and let
  // the scroll show it; elsewhere, show it.
  function choose(next: number) {
    if (!glideToStep(next, parts)) go(next);
  }

  const shownNow = stateAt(step, made);
  const last = step === STEPS.length - 1;
  const edits = shownNow.edits;
  const cut = edits?.cut;
  const cutRow = shownNow.rows.find((r) => r.id === cut?.at);
  const dash = stack === "armed" ? 0 : (shownNow.pct / 100) * RING;
  // A part taken out gives the room it took to the tray under the rows.
  const roomy = shownNow.rows.some((r) => r.out);
  const suggestion = shownNow.suggestion;

  return (
    <section className={kit.sec} id="how-it-works" aria-labelledby="how-it-works-title">
      <div className={kit.wrap}>
        <div className={styles.story} ref={storyRef}>
          <div className={styles.lead}>
            <div className={cx(kit.head, styles.head, step !== 0 && styles.introAway)}>
              <span className={kit.kicker} data-grid-label>How it works</span>
              <h2 className={cx(kit.h2, styles.title)} id="how-it-works-title" data-grid-title>
                Work on the context. <span className={kit.faded}>Change the next answer.</span>
              </h2>
              <p className={kit.lede}>
                Each answer starts with a request: instructions, tools, files, memories, and the conversation
                carried forward. illumen brings those parts into one editable context. Inspect a source,
                remove stale material, or correct a summary—then check what the next request contains.
              </p>
              <Loop step={step} className={styles.loopHead} />
            </div>
            <ol className={styles.stepper} aria-label="The context, step by step">
              {STEPS.map((s, i) => (
                <li
                  key={s.t}
                  className={styles.step}
                  ref={(el) => {
                    stepRefs.current[i] = el;
                  }}
                >
                  <button type="button" aria-current={i === step ? "step" : undefined} aria-label={`Step ${i + 1}: ${s.t}`} aria-controls="story-detail" onClick={() => choose(i)}>
                    <span className={styles.n}>{i + 1}</span>
                    <b>{s.t}</b>
                    <span>{s.s}</span>
                  </button>
                </li>
              ))}
            </ol>
          </div>
          <p className={kit.sr} aria-live="polite" id="story-live">
            {`Step ${step + 1} of ${STEPS.length}: ${STEPS[step].t} ${STEPS[step].s}`}
          </p>
          <div className={styles.stage} id="story-detail" ref={stageRef} data-story-stage>
            <StoryBackdrop />
            <p className={styles.stepNow} id="step-now">
              <span className={styles.phoneTitle}>{STEPS[step].t}</span>
              <span className={styles.desktopDescription}>{STEPS[step].s}</span>
              <span className={styles.phoneDescription}>{STEPS[step].phone}</span>
            </p>
            <div className={cx(styles.aside, step === 0 && styles.away)}>
              <div className={cx(styles.words, !fresh && styles.still)} data-story-copy>
                <div className={styles.dialRow}>
                  <div className={styles.dial} role="group" aria-label="Steps">
                    {STEPS.map((s, i) => (
                      <button
                        key={s.t}
                        type="button"
                        aria-current={i === step ? "step" : undefined}
                        aria-label={`Step ${i + 1}: ${s.t}`}
                        onClick={() => choose(i)}
                      >
                        {i + 1}
                      </button>
                    ))}
                  </div>
                  <Loop step={step} className={styles.loopDial} quiet />
                </div>
                <div className={styles.says}>
                  {STEPS.map((s, i) => (
                    <div key={s.t} className={cx(styles.say, i === step && styles.on)} aria-hidden={i !== step}>
                      <p className={styles.sayT} data-story-step-title>{s.t}</p>
                      <p className={styles.sayS}><span className={styles.desktopDescription}>{s.s}</span><span className={styles.phoneDescription}>{s.phone}</span></p>
                    </div>
                  ))}
                </div>
              </div>
            </div>
            <div
              data-grid-panel
              className={cx(
                styles.fig,
                !fresh && styles.still,
                stack === "armed" && styles.armed,
                stack === "play" && styles.play,
                roomy && styles.roomy,
                // The ring waits only where a part folds away on the way here.
                ringWait > 0 && styles.folds,
              )}
              ref={figRef}
              role="group"
              aria-label="The flaky upload test chat’s context, drawn"
            >
              <div className={styles.figHead}>
                <p className={styles.figName}>Context</p>
                <div className={styles.total}>
                  <svg className={styles.ring} viewBox="0 0 36 36" aria-hidden="true">
                    <circle className={styles.trk} cx="18" cy="18" r="15" />
                    <circle
                      className={styles.arc}
                      cx="18"
                      cy="18"
                      r="15"
                      strokeDasharray={`${dash} ${RING}`}
                      style={{ transitionDelay: `${ringWait}ms` }}
                    />
                  </svg>
                  <b className={cx(styles.sum, kit.num)}>{tokensText(shownTokens)}</b>
                  <span>of {tokensText(WINDOW)}</span>
                </div>
              </div>
              <div className={styles.list}>
                <ol className={styles.parts} aria-label="What the model reads, in order">
                  {shownNow.rows.map((r, i) => (
                    <li
                      key={r.id}
                      className={cx(
                        styles.row,
                        !r.shown && styles.gone,
                        r.out && styles.out,
                        r.sized && styles.sized,
                        r.drew && styles.drew,
                        r.cited && styles.cited,
                        r.rewritten && styles.rewritten,
                        r.changed && styles.marked,
                      )}
                      style={{ "--k": `var(${r.hue})`, "--w": barOf(r.tokens), "--i": i } as CSSProperties}
                      aria-hidden={r.shown ? undefined : true}
                    >
                      <div className={styles.rowIn}>
                        <div className={styles.rowBox}>
                          <span className={styles.swatch} aria-hidden="true" />
                          <span className={styles.name}>
                            <span>{r.label}</span>
                            {r.id === REWRITE.id ? (
                              <span className={styles.pen}>
                                <PenIcon />
                              </span>
                            ) : null}
                            {r.rewritten ? <span className={kit.sr}>, rewritten</span> : null}
                          </span>
                          <span className={styles.note}>
                            {r.quoted ? (
                              <span key="quoted" className={cx(styles.noteText, styles.swap)}>
                                <span className={styles.ln}>
                                  <span className={styles.lnWord}>line </span>
                                  {REPLY.from.line}
                                </span>{" "}
                                <mark ref={sourceRef} className={cx(styles.quote, wire && styles.lit)}>
                                  {REPLY.quote}
                                </mark>
                              </span>
                            ) : (
                              <span
                                key={r.note}
                                className={cx(styles.noteText, (r.rewritten || r.next) && styles.swap)}
                              >
                                {r.note}
                              </span>
                            )}
                            {r.changed ? (
                              <span className={styles.changed}>
                                changed<span className={styles.since}> since turn {TURN}</span>
                              </span>
                            ) : null}
                          </span>
                          <span className={styles.bar} aria-hidden="true">
                            <i />
                          </span>
                          <span className={cx(styles.tok, kit.num)}>{tokensText(r.tokens)}</span>
                        </div>
                      </div>
                    </li>
                  ))}
                </ol>
                <i className={cx(styles.reading, step === 0 && styles.on)} aria-hidden="true" />
                <div
                  className={cx(styles.cache, step === 2 && cut?.at && styles.on)}
                  style={{ "--cut": cut?.index ?? 0 } as CSSProperties}
                  aria-hidden="true"
                >
                  <span className={styles.tag}>
                    <span className={styles.cached}>cached</span>
                    <span className={styles.uncached}>read again, uncached</span>
                  </span>
                </div>
              </div>
              <div className={styles.tray}>
                <div className={cx(styles.panel, step === 0 && styles.on)} aria-hidden={step !== 0}>
                  <p className={styles.hint}>Turn {TURN}: it reads all seven, top to bottom, before it answers.</p>
                </div>
                <div className={cx(styles.panel, styles.answer, step === 1 && styles.on)} aria-hidden={step !== 1}>
                  <p className={styles.said}>
                    {REPLY.lead}
                    <mark ref={saidRef} className={cx(styles.quote, wire && styles.lit)}>
                      {REPLY.quote}
                    </mark>
                    {REPLY.rest}
                  </p>
                  <p className={styles.receipt}>
                    Drew on
                    {REPLY.drew.map((d) => (
                      <span key={d.id} className={kit.chip}>
                        {" "}
                        <AppIcon name="file" small />
                        {d.file}
                      </span>
                    ))}
                  </p>
                </div>
                <div className={cx(styles.panel, styles.fix, step === 2 && styles.on)} aria-hidden={step !== 2}>
                  <div className={cx(styles.suggest, suggestion && styles.on, suggestion === "used" && styles.used)}>
                    <p className={styles.sugHead}>
                      <span className={styles.sugTag}>
                        <b>Suggested</b> · {SUGGESTION.kind}
                      </span>
                      <span className={cx(styles.use, pressing && suggestion === "open" && styles.press)}>
                        {suggestion === "used" ? (
                          <span key="used" className={styles.swap}>
                            <Icon name="check" small />
                            Rewrite used
                          </span>
                        ) : (
                          "Use this rewrite"
                        )}
                      </span>
                    </p>
                    {SUGGESTION.rests.map((q) => (
                      <p key={q.id} className={styles.rest}>
                        <span className={styles.claim}>{q.claim}</span>
                        <span className={styles.from} aria-hidden="true">
                          {LABELS[q.id]}
                        </span>
                        {q.line ? (
                          <span className={styles.ln}>
                            <span className={styles.lnWord}>line </span>
                            {q.line}
                          </span>
                        ) : null}
                        <mark className={styles.quote}>{q.words}</mark>
                      </p>
                    ))}
                  </div>
                  <p className={styles.ledger}>
                    <span className={styles.ledgerHead}>Before you send:</span>{" "}
                    <span>
                      frees <b className={kit.num}>~{tokensText(edits?.frees ?? 0)}</b>
                    </span>
                    <span className={styles.dot} aria-hidden="true">
                      ·
                    </span>
                    <span>
                      re-reads <b className={cx(kit.num, styles.plus)}>~{tokensText(cut?.reread ?? 0)}</b> uncached
                    </span>
                    {cutRow ? <span className={kit.sr}>, from {cutRow.label} on</span> : null}
                  </p>
                </div>
                <div className={cx(styles.panel, styles.check, step === 3 && styles.on)} aria-hidden={step !== 3}>
                  <p className={styles.said}>{NEXT.said}</p>
                  <p className={styles.receipt}>
                    Drew on
                    {NEXT.drew.map((d) => (
                      <span key={d.id} className={kit.chip}>
                        {" "}
                        {d.id === REWRITE.id ? <PenIcon /> : <AppIcon name="file" small />}
                        {d.name}
                      </span>
                    ))}
                  </p>
                  <p className={styles.ran}>
                    <Icon name="check" small />
                    <span>
                      {NEXT.ran.file}: passes {NEXT.ran.passed} of {NEXT.ran.runs} runs
                    </span>
                  </p>
                  <p className={styles.turns}>
                    <span className={styles.dots} aria-hidden="true">
                      {TURNS.map((t, k) => (
                        <i
                          key={t.n}
                          className={t.n === NEXT.n ? styles.now : undefined}
                          style={{ "--t": k } as CSSProperties}
                        />
                      ))}
                    </span>
                    {TURNS.length} turns on record, on your Mac
                  </p>
                </div>
              </div>
              {wire ? (
                <svg className={styles.wire} aria-hidden="true">
                  <path className={styles.wirePath} d={wire.d} pathLength={1} />
                  <circle className={styles.wireEnd} cx={wire.x} cy={wire.y} r={2.5} />
                </svg>
              ) : null}
              <div className={styles.figFoot}>
                <span>The flaky upload test chat, on your Anthropic key</span>
                <button
                  type="button"
                  className={`${kit.btn} ${kit.btnLine}`}
                  onClick={() => choose(last ? 0 : step + 1)}
                >
                  {last ? "Start over" : "Next"}
                  <Icon name="arrow" small />
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
