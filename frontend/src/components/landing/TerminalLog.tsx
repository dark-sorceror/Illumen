import { memo, Fragment, type Ref, useEffect, useState } from "react";
import { cx } from "./AppParts";
import { reducedMotion } from "./motion";
import {
  BACK_WORDS,
  FORGOT_OUT,
  forgotCaveat,
  GONE_WORDS,
  LEFT_OUT,
  type Line,
  restoreHint,
  SEAM_TEXT,
  type Session,
  type Spin,
  spinWords,
} from "./terminal";
import styles from "./TerminalDrawing.module.css";

// The terminal drawing's transcript: Claude Code's start-up banner, the
// session's lines (the seam row where it summarised), its spinner while a
// turn runs, and what each command you ran printed. Drawn from what it's
// handed; TerminalDrawing keeps the state. Its permission prompt, drawn here
// too, shows under the transcript, right above the prompt box, while it asks.

/** A command you ran and what it printed. */
export type Output = { id: number; ask: string; kind: "forgot" | "text"; text?: string; note?: string; pending?: boolean };

/** Claude Code's start-up banner: its mascot, drawn as the pixels its three
 * rows of block characters make (" ▐▛███▜▌", "▝▜█████▛▘", "  ▘▘ ▝▝"; each
 * pixel half a column wide and half a line tall, the eyes left unlit), then
 * its version, the model and the folder. */
function Banner() {
  return (
    <div className={styles.tHello}>
      <span className={styles.tClawd}>
        <svg viewBox="0 5 24 15" shapeRendering="crispEdges" aria-hidden="true">
          <path
            fill="var(--claude)"
            fillRule="evenodd"
            clipRule="evenodd"
            d="M20.998 10.949H24v3.102h-3v3.028h-1.487V20H18v-2.921h-1.487V20H15v-2.921H9V20H7.488v-2.921H6V20H4.487v-2.921H3V14.05H0V10.95h3V5h17.998v5.949zM6 10.949h1.488V8.102H6v2.847zm10.51 0H18V8.102h-1.49v2.847z"
          />
        </svg>
      </span>
      <div>
        <p>
          <b>Claude Code</b>
          <span className={styles.tDim}> v2.1.316</span>
        </p>
        <p className={styles.tDim}>Opus 5.5 with high effort · Claude Max</p>
        <p className={styles.tDim}>~/invoice-service</p>
      </div>
    </div>
  );
}

/** Claude Code's permission prompt for a Bash command, right above the
 * prompt box: a rule in its own colour, what the command is for, the command
 * between dashed lines, and three options, the lit one pointed at. A
 * drawing, not a control: the session answers it. */
export function Ask({ line }: { line: Extract<Line, { kind: "ask" }> }) {
  const options = ["Yes", `Yes, and don’t ask again for: ${line.rule}`, "No"];
  return (
    <div className={styles.tAsk} role="group" aria-label="Claude Code asks permission">
      <p className={styles.tAskTitle}>Bash command</p>
      <p className={styles.tDim}>{line.about}</p>
      <p className={styles.tAskCmd}>{line.command}</p>
      <p>This command requires approval</p>
      <p className={styles.tAskGap}>Do you want to proceed?</p>
      {options.map((text, i) => {
        const lit = line.choice === i + 1;
        return (
          <p key={text} className={cx(styles.tAskOpt, lit && styles.lit)}>
            <span aria-hidden="true">{lit ? "❯" : " "}</span> <span className={styles.tDim}>{i + 1}.</span> {text}
          </p>
        );
      })}
      <p className={cx(styles.tDim, styles.tAskGap)}>Esc to cancel · Tab to amend</p>
    </div>
  );
}

/** Claude Code's spinner under the transcript while a turn runs: its glyph
 * turning, the verb, and how long the turn has run, its tokens and what
 * Claude is doing, counted as it goes from `since` (when this wait began). */
function Spinner({ spin, since, live }: { spin: Spin; since: number; live: boolean }) {
  const [now, setNow] = useState(since);
  useEffect(() => {
    if (!live || reducedMotion()) return;
    const tick = setInterval(() => setNow(performance.now()), 200);
    return () => clearInterval(tick);
  }, [live]);
  const { verb, rest } = spinWords(spin, now - since);
  return (
    <p>
      <span className={styles.tSpin} aria-hidden="true" /> <span className={styles.tClaude}>{verb}</span>
      {rest && <span className={styles.tDim}> {rest}</span>}
    </p>
  );
}

/** What Claude Code leaves under a tool call whose prompt was answered No: the turn stopped. */
const STOPPED = "Interrupted · What should Claude do instead?";

/** What Claude Code prints under a tool call or a command: "  ⎿  " and the result. */
function Under({ text, attached = false }: { text: string; attached?: boolean }) {
  return <p className={cx(styles.tDim, styles.tRes, attached && styles.tUnder)}>{`⎿  ${text}`}</p>;
}

/** A tool call: its dot (green once it has run, blinking while it runs),
 * then under it what it printed, that it's running, or that it was stopped. */
function Tool({ line, said, running }: { line: Extract<Line, { kind: "tool" }>; said?: string; running: boolean }) {
  return (
    <div>
      <p className={styles.tHang}>
        <span className={line.result !== undefined ? styles.tOk : cx(styles.tDim, running && styles.tRun)}>
          ⏺
        </span>{" "}
        {line.text}
      </p>
      {said !== undefined && <Under text={said} />}
    </div>
  );
}

/** A command's answer as it prints it, and the dim line under it if it has one. */
function Said({ text, note }: { text?: string; note?: string }) {
  return (
    <div className={styles.body}>
      <pre>{text}</pre>
      {note && <p className={styles.tDim}>{note}</p>}
    </div>
  );
}

function SessionLine({ line }: { line: Exclude<Line, { kind: "done" | "ask" | "tool" }> }) {
  if (line.kind === "forgot")
    return (
      <div className={styles.tOut}>
        <Forgot restored={[]} />
      </div>
    );
  if (line.kind === "text")
    return (
      <div className={styles.tOut}>
        <Said text={line.text} note={line.note} />
      </div>
    );
  if (line.kind === "user")
    return (
      <p className={cx(styles.tYou, styles.tHang)}>
        <span className={styles.tDim}>❯ </span>
        {line.text}
      </p>
    );
  if (line.kind === "reply") return <p className={styles.tHang}>⏺ {line.text}</p>;
  return <p className={styles.tDim}>✻ {line.text}</p>;
}

type GoneProps = {
  /** The gone messages put back, by the script or by you. */
  restored: readonly number[];
  /** Which one says "[ Copied ]" now. */
  copied: number | null;
  onCopy: (i: number) => void;
  onPutBack: (i: number) => void;
};

/** Where Claude Code summarised: one line that opens to the two things you
 * typed that are gone, each to copy, or to put back as /illumen-forgot
 * restore does (Claude reads it with your next message; the prompt is left
 * alone). */
function Seam({ open, onToggle, restored, copied, onCopy, onPutBack }: GoneProps & { open: boolean; onToggle: () => void }) {
  return (
    <div>
      <button type="button" className={styles.tSeam} aria-expanded={open} onClick={onToggle}>
        {SEAM_TEXT}
        <span className={styles.tRed}>{GONE_WORDS}</span>
        {open ? " ▾" : " ▸"}
      </button>
      {open && (
        <div className={styles.tSeamBody}>
          {LEFT_OUT.map((text, i) => {
            const back = restored.includes(i);
            return (
              <div key={text} className={cx(styles.tGone, back && styles.back)}>
                <q>{text}</q>
                <span className={styles.tActs}>
                  <button type="button" className={styles.tBtn} onClick={() => onCopy(i)}>
                    {copied === i ? "[ Copied ]" : "[ Copy ]"}
                  </button>
                  {/* Once it's put back it stays a button, done, so focus stays where it was. */}
                  <button
                    type="button"
                    className={styles.tBtn}
                    aria-disabled={back || undefined}
                    onClick={() => {
                      if (!back) onPutBack(i);
                    }}
                  >
                    {back ? BACK_WORDS : "[ Put back ]"}
                  </button>
                </span>
              </div>
            );
          })}
          <p className={styles.tDim}>illumen looks for each one word for word in the summary.</p>
        </div>
      )}
    </div>
  );
}

/** /illumen-forgot's output: the two things the summary left out, each
 * marked once it's put back, and how to put one back. */
function Forgot({ restored }: { restored: readonly number[] }) {
  const hint = restoreHint(restored);
  return (
    <div className={styles.body}>
      <p>
        {FORGOT_OUT.before}
        <span className={styles.tRed}>{FORGOT_OUT.gone}</span>
        {FORGOT_OUT.after}
      </p>
      <div className={styles.gap} />
      {LEFT_OUT.map((text, i) => (
        <div key={text} className={styles.item}>
          <span className={styles.tDim}>{i + 1}</span>
          <span className={restored.includes(i) ? styles.tInk : styles.tFaded}>
            {text}
            {restored.includes(i) && <span className={styles.tDim}>{FORGOT_OUT.restored}</span>}
          </span>
        </div>
      ))}
      <div className={styles.gap} />
      <p className={styles.tDim}>{forgotCaveat(restored)}</p>
      {hint && <pre className={styles.tDim}>{hint}</pre>}
    </div>
  );
}

function TerminalLog({
  logRef,
  s,
  spin,
  since,
  live,
  outputs,
  seamOpen,
  onSeam,
  ...gone
}: GoneProps & {
  logRef: Ref<HTMLDivElement>;
  s: Session;
  /** Claude Code's spinner while a turn runs, if one is: what it says, when
   * this wait began (performance.now()), and whether the clock is running. */
  spin: Spin | null;
  since: number;
  live: boolean;
  outputs: readonly Output[];
  seamOpen: boolean;
  onSeam: () => void;
}) {
  const lastAt = s.lines.length - 1;
  return (
    <div ref={logRef} className={styles.tlog} aria-live="off">
      <Banner />
      {s.lines.map(({ key, line }, i) => {
        const next = s.lines[i + 1]?.line;
        // Asking, the prompt is drawn above the prompt box (TerminalDrawing);
        // answered No, it's left as the line under its tool call.
        if (line.kind === "ask") return null;
        if (line.kind === "tool") {
          const running = i === lastAt && spin?.doing === "tool";
          const stopped = next?.kind === "ask" && next.choice === "no";
          const said = line.result ?? (stopped ? STOPPED : running ? "Running…" : undefined);
          return <Tool key={key} line={line} said={said} running={running} />;
        }
        if (line.kind !== "done") return <SessionLine key={key} line={line} />;
        // /compact's result goes under the command, then the plugin's seam row.
        return (
          <Fragment key={key}>
            <Under text="Compacted (ctrl+o to see full summary)" attached />
            <Seam open={seamOpen} onToggle={onSeam} {...gone} />
          </Fragment>
        );
      })}
      {spin && <Spinner spin={spin} since={since} live={live} />}
      {outputs.map((o) => (
        <div key={o.id} className={styles.tOut}>
          <p className={cx(styles.tYou, styles.tHang)}>
            <span className={styles.tDim}>❯ </span>
            {o.ask}
          </p>
          {o.pending ? <p className={styles.tDim} role="status"><span className={styles.tSpin} aria-hidden="true" /> Working with selected context…</p>
            : o.kind === "forgot" ? <Forgot restored={gone.restored} /> : <Said text={o.text} note={o.note} />}
        </div>
      ))}
      {/* The selected cells of these lines (useCellSelection draws them). */}
      <div className={styles.tSel} aria-hidden="true" />
    </div>
  );
}

export default memo(TerminalLog);
