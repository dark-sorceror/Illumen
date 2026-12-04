"use client";

import { type CSSProperties, type ReactNode, useEffect, useRef, useState } from "react";
import { reducedMotion } from "./motion";
import styles from "./HeroReply.module.css";
import { useDocumentVisible } from "./useDocumentVisible";
import { useInView } from "./useInView";

// The first screen's picture: one Claude Code reply in a terminal, with
// illumen's footnotes under it. They name what the reply drew on, what it
// was handed and never used, and the line a summary dropped that illumen
// put back.

/** What the reply drew on, in the order its footnotes are numbered. */
const NOTES = [
  { what: "upload.test.ts", why: "read at 11:31", hue: "var(--c-work)" },
  { what: "CLAUDE.md", why: "“tests use the fake clock”", hue: "var(--c-instr)" },
  { what: "your note, 11:02", why: "dropped by the 11:24 summary · put back", hue: "var(--c-you)" },
] as const;

/** The beats, in ms from the start: the footnotes light, the receipt
 * prints, then the line that was put back is marked. */
const BEATS = [400, 1500, 3600];
/** How long a run holds before it fades out and plays again. */
const HOLD = 9000;
/** How long the fade takes; the reset happens while it's out of sight. */
const FADE = 420;

const hue = (c: string, delay: number) => ({ "--c": c, "--d": `${delay}s` }) as CSSProperties;

function Note({ n, children }: { n: 1 | 2 | 3; children: ReactNode }) {
  return (
    <span className={styles.fn} style={hue(NOTES[n - 1].hue, (n - 1) * 0.2)}>
      {children}
      <sup>{n}</sup>
    </span>
  );
}

export default function HeroReply() {
  const ref = useRef<HTMLElement>(null);
  const seen = useInView(ref, { threshold: 0.3 });
  const visible = useDocumentVisible();
  const [beat, setBeat] = useState(0);
  const [faded, setFaded] = useState(false);

  useEffect(() => {
    const timers: number[] = [];
    const later = (fn: () => void, ms: number) => timers.push(window.setTimeout(fn, ms));
    if (reducedMotion()) {
      // Finished, with nothing moving.
      later(() => setBeat(BEATS.length), 0);
    } else if (seen && visible) {
      const run = () => {
        setFaded(false);
        BEATS.forEach((at, i) => later(() => setBeat(i + 1), at));
        later(() => {
          setFaded(true);
          later(() => setBeat(0), FADE);
          later(run, FADE * 2.5);
        }, HOLD);
      };
      later(run, 0);
    } else {
      // Off screen or in a hidden tab it rests at the start.
      later(() => {
        setBeat(0);
        setFaded(false);
      }, 0);
    }
    return () => timers.forEach(clearTimeout);
  }, [seen, visible]);

  return (
    <figure
      ref={ref}
      className={styles.reply}
      data-faded={faded || undefined}
      aria-label="A Claude Code reply with illumen's footnotes: the test file and CLAUDE.md rule it drew on, and your note that a summary dropped and illumen put back."
    >
      <div className={styles.bar} aria-hidden="true">
        <i style={{ "--c": "var(--tl-r)" } as CSSProperties} />
        <i style={{ "--c": "var(--tl-y)" } as CSSProperties} />
        <i style={{ "--c": "var(--tl-g)" } as CSSProperties} />
        <span>claude · ~/upload-service</span>
      </div>
      <div className={styles.body}>
        <p className={styles.prompt}>
          &gt; <b>Now make the fix.</b>
        </p>
        <p className={styles.said} data-lit={beat >= 1 || undefined}>
          <span>
            Fixed. The <Note n={1}>upload test</Note> now waits on the <Note n={2}>fake clock</Note> instead of real
            time, and I <Note n={3}>left the retry logic alone</Note>, as you asked at 11:02.
          </span>
        </p>
        <div className={styles.receipt} data-printed={beat >= 2 || undefined}>
          <p className={styles.head}>⎿ illumen · what this reply drew on</p>
          <ol>
            {NOTES.map((note, i) => (
              <li
                key={note.what}
                data-back={(i === NOTES.length - 1 && beat >= 3) || undefined}
                style={hue(note.hue, i * 0.15)}
              >
                <b>{i + 1}</b>
                <span>{note.what}</span>
                <small>{note.why}</small>
              </li>
            ))}
          </ol>
          <p className={styles.unused} style={hue("var(--ink-3)", 0.45)}>
            given, not used: refunds.yaml, 2 memories
          </p>
        </div>
      </div>
    </figure>
  );
}
