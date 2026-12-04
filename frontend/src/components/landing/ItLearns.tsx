"use client";

import { type CSSProperties, useEffect, useLayoutEffect, useRef, useState } from "react";
import DotField from "./DotField";
import kit from "@/app/(landing)/page.module.css";
import { AppIcon, cx } from "./AppParts";
import { Icon } from "./Icons";
import styles from "./ItLearns.module.css";
import {
  type Answer, ANSWERS, FLAG_MS, HOLD_MS, LESSONS, TASKS,
  ROW_H, STEP_MS, playMs, tally, targetOf, tokensFor,
} from "./learns";
import { reducedMotion } from "./motion";
import { useInView } from "./useInView";

const vars = (props: Record<string, string | number>) => props as CSSProperties;
type Scan = "rest" | "armed" | "play";

function Dots({ yes, no }: { yes: number; no: number }) {
  return (
    <span className={styles.dots} aria-hidden="true">
      {Array.from({ length: yes }, (_, i) => <i key={`y${i}`} />)}
      {Array.from({ length: no }, (_, i) => <i key={`n${i}`} className={styles.no} />)}
    </span>
  );
}

/** Two ordinary tasks demonstrate source selection, explicit acceptance, and
 * task-scoped feedback. This preview does not call or train a model. */
export default function ItLearns() {
  const requestRef = useRef<HTMLDivElement>(null);
  const animationFrame = useRef<number | null>(null);
  const [scan, setScan] = useState<Scan>("rest");
  const [taskId, setTaskId] = useState(TASKS[0].id);
  const [answers, setAnswers] = useState<Record<string, Answer>>({});
  const task = TASKS.find((item) => item.id === taskId) ?? TASKS[0];
  const answer = answers[task.id] ?? null;
  const seen = useInView(requestRef, { once: true, margin: "0px 0px -25% 0px" });

  useLayoutEffect(() => {
    const at = requestRef.current;
    if (!at || reducedMotion() || typeof IntersectionObserver === "undefined") return;
    if (at.getBoundingClientRect().top < window.innerHeight) return;
    setScan("armed");
  }, []);

  useEffect(() => {
    if (seen && scan === "armed") setScan("play");
  }, [seen, scan]);

  useEffect(() => {
    if (scan !== "play") return;
    const done = setTimeout(() => setScan("rest"), playMs(task.parts));
    return () => clearTimeout(done);
  }, [scan, task]);

  useEffect(() => () => {
    if (animationFrame.current !== null) cancelAnimationFrame(animationFrame.current);
  }, []);

  const restartScan = () => {
    if (animationFrame.current !== null) cancelAnimationFrame(animationFrame.current);
    setScan("rest");
    if (!reducedMotion()) animationFrame.current = requestAnimationFrame(() => setScan("play"));
  };
  const replay = () => {
    setAnswers((previous) => ({ ...previous, [task.id]: null }));
    restartScan();
  };
  const changeTask = (id: string) => {
    if (id === taskId) return;
    setTaskId(id);
    restartScan();
  };
  const included = answer === "use";
  const open = scan === "rest";

  return (
    <section className={`${kit.sec} ${styles.section}`} id="it-learns" aria-labelledby="it-learns-title">
      <DotField shape="aperture" />
      <div className={kit.wrap}>
        <div className={kit.head}>
          <span className={kit.kicker} data-grid-label>Personalization</span>
          <h2 className={cx(kit.h2, styles.title)} id="it-learns-title" data-grid-title>
            The right context for the task. <span className={kit.faded}>Less explaining, every time.</span>
          </h2>
          <p className={kit.lede}>
            Our model learns what you choose to keep, then helps prepare a focused brief from your project
            and past decisions. Relevant rules, useful precedents, original sources. You review what goes in.
          </p>
        </div>

        <div className={styles.fig} data-scan={scan} data-answer={answer ?? undefined}
          style={vars({ "--row-h": `${ROW_H}px`, "--step": `${STEP_MS}ms`, "--hold": `${HOLD_MS}ms`,
            "--flag": `${FLAG_MS}ms`, "--target": targetOf(task.parts) })}>
          <div className={cx(styles.card, styles.taught)} data-grid-panel>
            <p className={styles.cardHead}>Patterns from your choices</p>
            <ul className={styles.lessons}>
              {LESSONS.map((lesson) => {
                const { yes, no } = tally(lesson, answers);
                return (
                  <li key={lesson.id} className={cx(styles.lesson, lesson.id === task.lesson && styles.guide)}>
                    <span className={styles.looks}>{lesson.looksFor}</span>
                    <span className={styles.taughtBy}>
                      <Dots yes={yes} no={no} />
                      <span className={kit.num}>{yes} kept{no ? ` · ${no} skipped for a task` : ""}</span>
                    </span>
                  </li>
                );
              })}
            </ul>
            <p className={styles.cardFoot}>
              Scoped to this project. A choice helps rank future suggestions; it never rewrites a project rule.
            </p>
            <p className={styles.preview}>Interactive concept · example choices</p>
          </div>

          <div ref={requestRef} className={cx(styles.card, styles.next)} data-grid-panel>
            <div className={styles.cardBar}>
              <p className={styles.cardHead}>Prepare this task</p>
              <button type="button" className={styles.again} disabled={!open} onClick={replay}>
                <AppIcon name="undo" small /><span>Replay</span>
              </button>
            </div>
            <div className={styles.taskChoices} role="group" aria-label="Try a different task">
              {TASKS.map((item) => (
                <button key={item.id} type="button" aria-pressed={task.id === item.id}
                  onClick={() => changeTask(item.id)}>{item.label}</button>
              ))}
            </div>
            <div className={styles.composer} aria-label="Your task, not sent">
              <span className={styles.message}>{task.message}</span>
              <span className={styles.send} aria-hidden="true"><Icon name="up" small /></span>
            </div>

            <div className={styles.partsWrap}>
              <i className={styles.beam} aria-hidden="true" />
              <ol className={styles.parts} aria-label="Existing context and proposed task brief">
                {task.parts.map((part) => (
                  <li key={part.id} className={cx(styles.part, part.proposed && (included ? styles.putBack : styles.proposed))}
                    style={vars({ "--hue": `var(${part.hue})` })}>
                    <i className={styles.swatch} aria-hidden="true" />
                    <span className={styles.name}>{part.name}</span>
                    <span className={styles.note}>{part.note}</span>
                    <span className={cx(styles.size, kit.num)}>
                      {part.proposed && !included ? (answer === "skip" ? "skipped" : "proposed") : (
                        <>{part.proposed && <span className={styles.backMark}>✓ </span>}{part.tokens.toLocaleString("en-US")} tok</>
                      )}
                    </span>
                  </li>
                ))}
              </ol>
            </div>

            <div className={styles.flag} role="group" aria-label="Review the proposed task brief" inert={!open || undefined}>
              <p className={styles.flagTag}><span className={styles.flagged}>Suggested brief</span></p>
              <p className={styles.found}>{task.reason}</p>
              <ul className={styles.sources}>
                {task.sources.map((source) => (
                  <li key={source.path}>
                    <p className={styles.sourcePath}>{source.path} <span>· {source.origin === "approved" ? "previously approved" : "project source"}</span></p>
                    <p className={styles.quote}><q>{source.quote}</q></p>
                  </li>
                ))}
              </ul>
              <div className={styles.answers}>
                {(["use", "skip"] as const).map((which) => answer && answer !== which ? null : (
                  <button key={which} type="button" className={cx(styles.answer, which === "use" && styles.primary)}
                    aria-disabled={answer === which || undefined}
                    onClick={answer ? undefined : () => setAnswers((previous) => ({ ...previous, [task.id]: which }))}>
                    {answer === which ? `✓ ${ANSWERS[which].done}` : ANSWERS[which].label}
                  </button>
                ))}
                <span className={styles.said} role="status">{answer ? ANSWERS[answer].next : ""}</span>
              </div>
            </div>
            <div className={styles.briefFoot}>
              <p>Left out: {task.leftOut}</p>
              <p className={kit.num} aria-live="polite">{tokensFor(task, answer).toLocaleString("en-US")} tokens in context</p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
