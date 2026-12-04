"use client";

import { memo, Fragment } from "react";
import kit from "@/app/(landing)/page.module.css";
import { cx, Work } from "./AppParts";
import { type BriefState } from "./taskBrief";
import styles from "./AppDrawing.module.css";

/** Only actual scripted sends become conversation turns. Context suggestions live beside the input. */
function TaskTurns({ state, responding }: { state: BriefState; responding?: string | null }) {
  return (
    <>
      {state.runs.map(run => (
        <Fragment key={run.id}>
          <div className={cx(styles.you, styles.messageEnter)}>{run.target === "reviewer" ? "Reviewer: " : ""}{run.title}</div>
          <article className={cx(styles.ai, styles.messageEnter)}>
            {responding === run.id ? <div className={styles.live} role="status"><span className={styles.spin} aria-hidden="true" /><span>Working with your selected context…</span></div> : <div className={styles.responseEnter}>
            <span className={kit.label}>Example {run.target === "reviewer" ? "reviewer" : "agent"} response</span>
            <Work summary={`Context supplied · project rules + working files${run.included ? ` + ${run.tokens}-token brief` : " · brief skipped"}`}>
              {run.steps.map(step => <span key={step}>{step}</span>)}
              {run.rules.map(rule => <span key={rule}>Project rule: {rule}</span>)}
              {run.sources.map(source => <span key={source.name}>{source.name}: <q>{source.quote}</q></span>)}
            </Work>
            <p>{run.result}</p>
            </div>}
          </article>
        </Fragment>
      ))}
    </>
  );
}

export default memo(TaskTurns);
