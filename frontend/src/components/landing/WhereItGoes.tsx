"use client";

import DotField from "./DotField";

import {
  type CSSProperties,
  Fragment,
  type KeyboardEvent,
  type MouseEvent,
  type RefObject,
  useEffect,
  useId,
  useLayoutEffect,
  useRef,
  useState,
} from "react";
import kit from "@/app/(landing)/page.module.css";
import {
  type Fix,
  HANDOFF,
  HANDOFF_LINE,
  type Lane,
  OVERRULE,
  POP_MS,
  SOURCES,
  STAGES,
  STAGE_MS,
  type Source,
  counts,
  endOf,
  flowMs,
  lineOf,
  ordered,
  pieces,
  reachLine,
  rowDelay,
  runsTo,
  toggle,
  toneOf,
  withFix,
} from "./funnel";
import { reducedMotion } from "./motion";
import { useInView } from "./useInView";
import styles from "./WhereItGoes.module.css";
import { Icon } from "./Icons";

// Know what made it in, as lanes. One request's sources (your rules, Claude
// Code's memory, a plugin's skills, a memory plugin, something you typed, a
// file that never loaded) each run down a lane in their own colour, through
// the stages: installed, loaded, sent, referenced. Across every lane, between
// loaded and sent, runs the 11:24 summary: a handoff each source passes
// through, or ends at. A lane runs as far as its source got, so the lanes
// shorten left to right as the counts do, and ends on what happened: the
// answer's tick, an empty ring where it stopped, or a cross where the summary
// dropped it, which carries on in peach once it's put back. Beside the lanes,
// each source has a line saying what happened, with its fix. Tapping a lane
// or a line traces it: its lane lights up line by line, the others dim, and
// a note opens with where it came from and the facts that show how far it
// got. A fact is read from the transcript or the files; the one guess, a
// model's, says so, shows the words it rests on, sits lighter, and can be
// overruled. The first time the figure scrolls into view, the lanes draw
// down, once. On a phone the lanes sit over the lines.

const cx = (...names: (string | false | null | undefined)[]) => names.filter(Boolean).join(" ");

const ROWS = ordered(SOURCES);
const COUNTS = counts(SOURCES);
const FLOW_MS = flowMs(ROWS);

/** Each kind of source's colour, from the page's context hues. */
const HUE: Record<Lane, string> = {
  rules: "var(--c-instr)",
  memory: "var(--c-tools)",
  skills: "var(--c-summary)",
  recall: "var(--c-work)",
  you: "var(--c-you)",
};

/** Custom properties, which React's own style type doesn't know. */
const vars = (props: Record<string, string | number>) => props as CSSProperties;

/** Where the flow-in is: at rest (as served, with less motion, and once
 * it's played), waiting below the fold with the lanes undrawn, or playing. */
type Flow = "rest" | "armed" | "play";

/** Flows the lanes in once. Below the fold when the page opens, they wait
 * undrawn; the first time the figure scrolls a little way into view, each
 * lane draws down to where it stopped and its end pops in, and then it's at
 * rest. With less motion, where the browser can't watch for it, or on a
 * page that opens with the figure already in view or passed, it's simply
 * there. */
function useFlowOnce(fig: RefObject<HTMLElement | null>): Flow {
  const [flow, setFlow] = useState<Flow>("rest");
  const seen = useInView(fig, { once: true, margin: "0px 0px -20% 0px" });

  useLayoutEffect(() => {
    const at = fig.current;
    if (!at || reducedMotion() || typeof IntersectionObserver === "undefined") return;
    if (at.getBoundingClientRect().top < window.innerHeight) return;
    setFlow("armed");
  }, [fig]);

  useEffect(() => {
    if (seen && flow === "armed") setFlow("play");
  }, [seen, flow]);

  useEffect(() => {
    if (flow !== "play") return;
    const done = setTimeout(() => setFlow("rest"), FLOW_MS);
    return () => clearTimeout(done);
  }, [flow]);

  return flow;
}

/** Words with their `code` set as code. */
function Code({ text }: { text: string }) {
  return <>{pieces(text).map((piece, j) => (j % 2 ? <code key={j}>{piece}</code> : piece))}</>;
}

/** A one-step fix: its button, which says it's done once pressed and stays
 * where it was so focus does too, and what changes because of it. */
function FixButton({ fix, done, onFix }: { fix: Fix; done: boolean; onFix: () => void }) {
  return (
    <>
      <button
        type="button"
        className={styles.fix}
        aria-disabled={done || undefined}
        onClick={done ? undefined : onFix}
      >
        {done ? `✓ ${fix.done}` : fix.label}
      </button>
      <span className={styles.next} role="status">
        {done ? fix.next : ""}
      </span>
    </>
  );
}

/** What a stage's dot is on a lane: reached, the answer's tick, where it
 * stopped (a summary's cross, or put back), or past where it stopped. */
function nodeOf(s: Source, i: number, putBack: boolean): string {
  if (s.reach === STAGES.length && i === STAGES.length - 1) return styles.used;
  if (i < s.reach) return styles.on;
  if (i > s.reach) return styles.after;
  if (!s.dropped) return styles.stop;
  return putBack ? styles.back : styles.gone;
}

/** Where a stage's dot sits on a lane: on its stage's line, except the
 * summary's cross, which sits on the summary. */
function dotLine(s: Source, i: number): number {
  return s.dropped && i === s.reach ? HANDOFF_LINE : lineOf(i);
}

const GLYPH: Record<string, string> = { [styles.used]: "✓", [styles.gone]: "✗", [styles.back]: "↩" };

function NodeGlyph({ kind }: { kind: string }) {
  const name = kind === styles.back ? "restore" : kind === styles.used ? "check" : kind === styles.gone ? "close" : null;
  if (!name) return null;
  return <><span className={styles.textGlyph}>{GLYPH[kind]}</span><span className={styles.vectorGlyph}><Icon name={name} small /></span></>;
}

/** How each tone of a row's line is set. */
const TONE = { used: styles.toneUsed, warn: styles.toneWarn, stop: styles.toneStop, gone: styles.toneGone };

export default function WhereItGoes() {
  const ids = useId();
  const figRef = useRef<HTMLElement>(null);
  const flow = useFlowOnce(figRef);
  const [open, setOpen] = useState<string | null>(null);
  const [peek, setPeek] = useState<string | null>(null);
  const [fixed, setFixed] = useState<readonly string[]>([]);
  const [overruled, setOverruled] = useState<readonly string[]>([]);

  const note = (id: string) => `${ids}-note-${id}`;
  const who = (id: string) => `${ids}-who-${id}`;
  const tap = (id: string) => setOpen((was) => toggle(was, id));
  const fix = (id: string) => setFixed((was) => withFix(was, id));
  const overrule = (id: string) => setOverruled((was) => withFix(was, id));

  /** A tap anywhere on a row traces it; one on its own buttons or in its
   * note doesn't. The name is the row's button, so a keyboard reaches it. */
  const onRow = (e: MouseEvent<HTMLElement>, id: string) => {
    if ((e.target as Element).closest("[data-keep]")) return;
    tap(id);
  };

  /** Escape closes the trace and hands focus back to its row. */
  const onKey = (e: KeyboardEvent<HTMLElement>) => {
    if (e.key !== "Escape" || open === null) return;
    const was = open;
    setOpen(null);
    document.getElementById(who(was))?.focus();
  };

  /** One source's lane: its name over it, its line down through the stages
   * it reached, a dot on each, and what happened at its end. Drawn for the
   * eye; the rows beside it say the same to a screen reader. */
  const lane = (s: Source, n: number) => {
    const done = fixed.includes(s.id);
    const tone = toneOf(s);
    return (
      <div
        key={s.id}
        className={cx(styles.lane, (s.copies ?? 1) > 1 && styles.twice)}
        style={vars({ "--hue": HUE[s.lane], "--row": `${rowDelay(n)}ms`, "--to": runsTo(s), "--end": endOf(s) })}
        data-open={open === s.id || undefined}
        data-peek={peek === s.id || undefined}
        onClick={() => tap(s.id)}
        onMouseEnter={() => setPeek(s.id)}
        onMouseLeave={() => setPeek(null)}
      >
        <span className={styles.laneName}>{s.name}</span>
        <i className={styles.track} />
        <i className={styles.lit} />
        {endOf(s) > runsTo(s) && <i className={styles.stub} />}
        {s.dropped && done && <i className={styles.carry} />}
        {STAGES.map((stage, i) => {
          const kind = nodeOf(s, i, done);
          return (
            <i key={stage.id} className={cx(styles.node, kind)} style={vars({ "--s": i, "--at": dotLine(s, i) })}>
              <NodeGlyph kind={kind} />
            </i>
          );
        })}
        <span className={cx(styles.short, TONE[tone], tone === "gone" && done && styles.putBack)}>
          {tone === "gone" && done ? "put back" : s.short}
        </span>
      </div>
    );
  };

  /** One source's row: its name, its line saying what happened, with its
   * fix, and its note. */
  const row = (s: Source, n: number) => {
    const traced = open === s.id;
    const done = fixed.includes(s.id);
    const tone = toneOf(s);
    const evidence = (
      <>
        <ul className={styles.facts}>
          {s.facts.map((fact) => (
            <li key={fact}>
              <span className={styles.fact}>Fact</span> <Code text={fact} />
            </li>
          ))}
        </ul>
        {s.held && (
          <ul className={styles.held}>
            {s.held.map((said) => (
              <li key={said}>{said}</li>
            ))}
          </ul>
        )}
        {s.guess && (
          <div className={cx(styles.guess, overruled.includes(s.id) && styles.overruled)}>
            <p className={styles.guessed}>
              <span className={styles.guessTag}>A guess</span> {s.guess.text}
            </p>
            <p>
              It rests on the reply: <q>{s.guess.quote}</q>
            </p>
            <div className={styles.fixRow}>
              <FixButton fix={OVERRULE} done={overruled.includes(s.id)} onFix={() => overrule(s.id)} />
            </div>
          </div>
        )}
        {s.fix?.via && (
          <p className={styles.via}>
            <Code text={s.fix.via} />
          </p>
        )}
        {s.tip && (
          <p className={styles.via}>
            <Code text={s.tip} />
          </p>
        )}
      </>
    );
    return (
      <li
        key={s.id}
        className={styles.row}
        style={vars({ "--row": `${rowDelay(n)}ms`, "--reach": s.reach, "--end": endOf(s), "--hue": HUE[s.lane] })}
        data-open={traced || undefined}
        data-peek={peek === s.id || undefined}
        onClick={(e) => onRow(e, s.id)}
        onMouseEnter={() => setPeek(s.id)}
        onMouseLeave={() => setPeek(null)}
      >
        <button type="button" className={styles.who} id={who(s.id)} aria-expanded={traced} aria-controls={note(s.id)}>
          <i className={styles.swatch} aria-hidden="true" />
          <span className={styles.name}>{s.name}</span>
          <span className={styles.kind}>{s.kind}</span>
        </button>

        <div className={cx(styles.end, TONE[tone], tone === "gone" && done && styles.putBack)}>
          <span className={kit.sr}>{reachLine(s)} </span>
          <span className={styles.said}>
            {s.warn && (
              <>
                <span aria-hidden="true">⚠ </span>
                <span className={kit.sr}>Warning: </span>
              </>
            )}
            {s.said}
          </span>
          {s.fix && (
            <span className={styles.put} data-keep>
              <FixButton fix={s.fix} done={done} onFix={() => fix(s.id)} />
            </span>
          )}
        </div>

        <div className={styles.more} id={note(s.id)} hidden={!traced} data-keep>
          <p>
            <span className={styles.tag}>From</span> {s.from}
          </p>
          <div className={styles.desktopEvidence}>{evidence}</div>
          <details className={styles.phoneEvidence} key={traced ? "expanded" : "collapsed"}>
            <summary>View evidence</summary>
            <div className={styles.evidenceContent}>{evidence}</div>
          </details>
        </div>
      </li>
    );
  };

  return (
    <section className={styles.band} id="where-it-goes" aria-labelledby="where-it-goes-title">
      <DotField shape="diagonal" />
      <div className={kit.wrap}>
        <div className={styles.head}>
          <span className={kit.kicker} data-grid-label>Context sources</span>
          <h2 className={cx(kit.h2, styles.title)} id="where-it-goes-title" data-grid-title>
            Know what made it in. <span className={kit.faded}>And where it came from.</span>
          </h2>
          <p className={kit.lede}>
            Follow rules, memory, and plugins into a request, through every handoff on the way. See what loaded,
            what a summary dropped, what was sent, and what the reply explicitly referenced. Presence alone
            doesn&rsquo;t prove the model relied on it.
          </p>
        </div>

        <figure
          className={styles.fig}
          data-grid-panel
          ref={figRef}
          data-flow={flow}
          data-tracing={open !== null || undefined}
          style={vars({ "--stage": `${STAGE_MS}ms`, "--pop": `${POP_MS}ms` })}
          onKeyDown={onKey}
        >
          <figcaption className={styles.cap}>
            Interactive example · turn 7 of a Claude Code session
            <span className={styles.hint}>Tap a lane or a source to trace it</span>
          </figcaption>

          <div className={styles.board}>
            <div className={styles.lanes}>
              {/* The lines across every lane: each stage, with how many sources reached it, and the summary. */}
              <ol className={styles.lines}>
                {STAGES.map((stage, i) => (
                  <Fragment key={stage.id}>
                    <li className={styles.col} style={vars({ "--at": lineOf(i) })}>
                      <span className={cx(styles.count, kit.num)}>{COUNTS[i]}</span>{" "}
                      <span className={styles.stage}>{stage.name}</span>
                      <span className={kit.sr}>: {stage.means}</span>
                    </li>
                    {i === HANDOFF.after && (
                      <li className={cx(styles.col, styles.handoff)} style={vars({ "--at": HANDOFF_LINE })}>
                        <span className={styles.stage}>{HANDOFF.name}</span>
                        <span className={kit.sr}>: {HANDOFF.means}</span>
                      </li>
                    )}
                  </Fragment>
                ))}
              </ol>
              <div className={styles.field} aria-hidden="true">
                {ROWS.map(lane)}
              </div>
            </div>

            <ol className={styles.rows}>{ROWS.map(row)}</ol>
          </div>
        </figure>

        <p className={styles.note}>
          Names belong to their owners; shown to illustrate. illumen isn’t affiliated with or endorsed by any of them.
        </p>
      </div>
    </section>
  );
}
