"use client";

import { memo, useEffect, useRef, useState } from "react";
import IllumenMark from "@/components/IllumenMark";
import { AppIcon, cx } from "./AppParts";
import { briefFor, currentRun, feedbackLine, type BriefAction, type BriefState } from "./taskBrief";
import styles from "./ContextSuggestion.module.css";

/** A one-line context shelf. Source review never resizes the transcript. */
function ContextSuggestion({ scope, state, onAction, onReview, paused, onResume, deliveryStatus, responding = false, onReviewChange }: {
  scope: "app" | "plugin";
  state: BriefState;
  onAction: (action: BriefAction) => void;
  onReview?: () => void;
  paused: boolean;
  onResume: () => void;
  deliveryStatus?: string;
  responding?: boolean;
  onReviewChange?: (open: boolean) => void;
}) {
  const [expanded, setExpanded] = useState(false);
  useEffect(() => { onReviewChange?.(expanded); }, [expanded, onReviewChange]);
  const reviewButton = useRef<HTMLButtonElement>(null);
  const brief = briefFor(scope, state);
  const ran = currentRun(state);
  const choice = state.choices[state.target];
  const terminal = scope === "plugin";
  const review = () => {
    if (onReview) onReview();
    else { onAction({ activate: true }); setExpanded(value => !value); }
  };
  const act = (action: BriefAction) => { setExpanded(false); onAction(action); };
  const label = ran ? "Context recorded" : choice === "use" ? `${brief.sources.length} sources attached`
    : choice === "skip" ? "Dismissed for this task" : `${brief.sources.length} relevant sources`;
  return (
    <section className={cx(styles.suggestion, terminal && styles.terminal)} aria-label="Personalized context suggestion"
      onKeyDown={event => {
        if (expanded && event.key === "Escape") {
          event.stopPropagation(); event.preventDefault(); setExpanded(false); reviewButton.current?.focus();
        }
      }}>
      <div className={styles.strip}>
        <span className={styles.mark}>{terminal ? "✦" : <IllumenMark size={15} />}</span>
        <button ref={reviewButton} className={styles.summary} type="button" onClick={review} title={`${brief.title} — ${brief.why}`}
          aria-label={`Review context sources: ${brief.title}`} aria-expanded={onReview ? undefined : expanded}
          aria-controls={onReview ? "app-aside" : `suggestion-sources-${scope}`}>
          <span aria-live="polite">{deliveryStatus ?? label}</span><small>{choice === "use" ? `+${brief.tokens} tok` : "illumen"}</small>
          <AppIcon name="down" small />
        </button>
        <div className={styles.actions}>
          {ran ? <>
            {state.target === "task" && <button type="button" className={styles.primary} disabled={responding} onClick={() => act({ target: "reviewer" })}>Reviewer</button>}
            {state.taskIndex === 0 && <button type="button" disabled={responding} onClick={() => act({ next: true })}>Next task</button>}
          </> : choice === null ? <>
            <button type="button" className={styles.primary} onClick={() => act({ choice: "use" })}><AppIcon name="plus" small />Add<span className={styles.desktop}> context</span></button>
          </> : <>
            {(terminal || choice === "skip") && <button type="button" className={styles.primary} onClick={() => act({ run: true })} aria-label="Run the sample task" title="Run the sample task"><AppIcon name="right" small /><span className={styles.desktop}>Try task</span></button>}
            {choice === "skip" && <button type="button" onClick={() => act({ choice: null })}>Undo</button>}
          </>}
          {!ran && choice !== "skip" && <button type="button" onClick={() => act({ choice: choice === "use" ? null : "skip" })}
            aria-label={choice === "use" ? "Remove added context" : "Dismiss context suggestion"}
            title={choice === "use" ? "Remove added context" : "Dismiss for this task"}><AppIcon name="close" small /></button>}
          {paused && <button type="button" className={styles.resume} onClick={() => { setExpanded(false); onResume(); }}
            aria-label="Resume walkthrough from this point" title="Walkthrough paused — resume from this point">
            <AppIcon name="right" small /><span className={styles.desktop}>Resume</span>
          </button>}
        </div>
      </div>
      {expanded && <div className={styles.sources} id={`suggestion-sources-${scope}`} role="region" aria-label="Context sources">
        <header><b>Selected for this task</b><button type="button" aria-label="Close source review" onClick={() => { setExpanded(false); reviewButton.current?.focus(); }}><AppIcon name="close" small /></button></header>
        <p><b>{brief.title}</b></p>
        <p>{feedbackLine(state)}</p><p>{brief.why}</p>
        {ran && <p>{ran.included ? "Included in the recorded request:" : "The suggested excerpts were skipped. Project rules stayed in context."}</p>}
        {(ran ? ran.sources : brief.sources).map(source => <blockquote key={source.name}><cite>{source.name}</cite><p>{source.quote}</p></blockquote>)}
        <p>Left out: {brief.leftOut}.</p>
      </div>}
    </section>
  );
}

export default memo(ContextSuggestion);
