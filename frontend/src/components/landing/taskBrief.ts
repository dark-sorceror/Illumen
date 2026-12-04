/** Scripted task preparation inside the app and terminal previews. */
export type BriefTarget = "task" | "reviewer";
export type BriefChoice = "use" | "skip" | null;
export type BriefSource = { name: string; quote: string };
export type BriefRun = {
  id: string; target: BriefTarget; taskIndex: number; title: string;
  included: boolean; tokens: number; sources: readonly BriefSource[];
  rules: readonly string[]; result: string; steps: readonly string[];
};
export type BriefState = {
  target: BriefTarget; choices: Record<BriefTarget, BriefChoice>; active: boolean;
  taskIndex: 0 | 1; decisions: Record<string, BriefChoice>; runs: readonly BriefRun[];
};
export const initialBrief = (): BriefState => ({ target: "task", choices: { task: null, reviewer: null },
  active: false, taskIndex: 0, decisions: {}, runs: [] });
export type BriefAction = { target?: BriefTarget; choice?: BriefChoice; activate?: boolean; run?: boolean; next?: boolean };
export function changeBrief(state: BriefState, action: BriefAction, scope: "app" | "plugin" = "app"): BriefState {
  if (action.next) {
    if (state.taskIndex === 1 || !state.runs.some(run => run.target === "task")) return state;
    return { ...state, taskIndex: 1, target: "task", active: true, choices: { task: null, reviewer: null } };
  }
  const target = action.target ?? state.target;
  if (action.choice !== undefined && state.runs.some(run => run.id === `${state.taskIndex}-${target}`)) return state;
  let next = { ...state, target, active: true,
    choices: action.choice === undefined ? { ...state.choices } : { ...state.choices, [target]: action.choice },
    decisions: action.choice === undefined ? { ...state.decisions }
      : { ...state.decisions, [`${state.taskIndex}-${target}`]: action.choice },
  };
  if (action.run) {
    const id = `${state.taskIndex}-${target}`;
    if (next.choices[target] === null || state.runs.some(run => run.id === id)) return state;
    const brief = briefFor(scope, next);
    const included = next.choices[target] === "use";
    const file = scope === "app" ? (state.taskIndex ? "test/progress.test.ts" : "test/resume.test.ts")
      : (state.taskIndex ? "billing/reconcile.ts" : "billing/export.ts");
    const result = target === "reviewer"
      ? included ? "The handoff records a focused check, but not the required full verification. Review stays open until that evidence is recorded."
        : "No handoff brief included. I’ll inspect the diff and verification record before reviewing."
      : included ? scope === "app"
        ? `Applied the earlier fake-clock approach to ${file}. Production retry logic stays unchanged. The example focused check passes; full-suite verification is still open.`
        : `Prepared ${file} using the existing v2 contract and local database setup. The example compatibility check passes; full verification is still open.`
        : `No suggested brief included. I’ll read ${file} and the project rules before choosing an approach.`;
    const run: BriefRun = { id, target, taskIndex: state.taskIndex, title: brief.title, included,
      tokens: included ? brief.tokens : 0, sources: included ? brief.sources.map(source => ({ ...source })) : [],
      rules: [BRIEFS[scope].task.sources[0].quote, BRIEFS[scope].reviewer.sources[0].quote], result,
      steps: ["Project rules stay in the request", `Working files: ${file}`,
        included ? `Included ${brief.sources.length} selected excerpts · ${brief.tokens} illustrative tokens` : "No suggested excerpts added",
        "Scripted preview only · no files changed or model called"],
    };
    next = { ...next, active: false, runs: [...state.runs, run] };
  }
  return next;
}
export const BRIEFS = {
  app: {
    task: {
      title: "Check the resume test for timer flakiness.", tokens: 146,
      why: "You’ve kept production behavior unchanged in similar test fixes.",
      sources: [
        { name: "Project rule · your instruction", quote: "Don't touch the retry logic. The team wants it kept as it is." },
        { name: "Prior work · upload test fix", quote: "Use test/helpers/clock.ts to advance a fake clock past the retry delay." },
      ], leftOut: "Upload debugging logs and unrelated UI notes",
    },
    reviewer: {
      title: "Review the resume test fix.", tokens: 118,
      why: "Prepare a separate reviewer context from the implementation and its constraints.",
      sources: [
        { name: "Project rule · your instruction", quote: "Run the full suite ten times before you call it fixed." },
        { name: "Handoff · upload fix precedent", quote: "Verify the fix is in the test, and src/retry.ts is unchanged." },
      ], leftOut: "The implementer’s full exploration and terminal logs",
    },
  },
  plugin: {
    task: {
      title: "Add a billing export endpoint.", tokens: 154,
      why: "You’ve kept compatibility constraints in similar API work.",
      sources: [
        { name: "Project rule · API compatibility", quote: "Keep the v2 response shape exactly as it is. The mobile app still pins v2." },
        { name: "Prior work · local migrations", quote: "Use the local Docker database when validating schema changes." },
      ], leftOut: "Earlier migration output and unrelated frontend work",
    },
    reviewer: {
      title: "Review the billing export change.", tokens: 126,
      why: "Give the reviewer the contract and checks, with its own working context.",
      sources: [
        { name: "Project rule · database scope", quote: "Never run the migrations against the shared staging database. Use the local docker one." },
        { name: "Handoff · API compatibility", quote: "Check that the existing v2 response shape is unchanged." },
      ], leftOut: "The implementer’s full transcript and unrelated UI notes",
    },
  },
} as const;
/** A later task reuses recorded work; reviewers get the handoff rather than the whole chat. */
export function briefFor(scope: "app" | "plugin", state: BriefState): {
  title: string; tokens: number; why: string; sources: readonly BriefSource[]; leftOut: string;
} {
  const base = BRIEFS[scope][state.target];
  const lastTask = [...state.runs].reverse().find(run => run.target === "task" && run.taskIndex === state.taskIndex);
  if (state.target === "reviewer" && lastTask) return { ...base,
    title: `Review: ${lastTask.title}`,
    sources: [base.sources[0], { name: "Handoff · this task’s recorded result", quote: lastTask.result }],
  };
  if (state.target === "task" && state.taskIndex === 1) {
    const previous = state.runs.find(run => run.target === "task" && run.taskIndex === 0 && run.included);
    return { ...base,
      title: scope === "app" ? "Check the progress bar test for timer flakiness." : "Add a billing reconciliation endpoint.",
      why: previous ? "Your accepted brief led to a relevant recorded approach. Offer it for this related task, keeping its verification limits attached."
        : `${base.why} The earlier skip stays scoped to that task; it does not become a global rule.`,
      sources: previous ? [base.sources[0], { name: "Prior work · earlier example task", quote: previous.result }] : base.sources,
    };
  }
  return base;
}
export function feedbackLine(state: BriefState): string {
  const entries = Object.entries(state.decisions).filter(([key]) => key.endsWith(`-${state.target}`));
  const kept = entries.filter(([,choice]) => choice === "use").length;
  const skipped = entries.filter(([,choice]) => choice === "skip").length;
  return `Example profile · ${state.target === "task" ? 3 + kept : 2 + kept} related briefs kept${skipped ? ` · ${skipped} skipped for a task` : ""}`;
}
export function currentRun(state: BriefState): BriefRun | undefined {
  return state.runs.find(run => run.id === `${state.taskIndex}-${state.target}`);
}
export const PREPARE = "/illumen-prepare";
export function briefCommand(text: string): BriefAction | null {
  switch (text.trim().replace(/\s+/g, " ")) {
    case PREPARE: case `${PREPARE} task`: return { target: "task" };
    case `${PREPARE} reviewer`: return { target: "reviewer" };
    case `${PREPARE} use`: return { choice: "use" };
    case `${PREPARE} skip`: return { choice: "skip" };
    case `${PREPARE} run`: return { run: true };
    case `${PREPARE} next`: return { next: true };
    default: return null;
  }
}
export function briefText(scope: "app" | "plugin", state: BriefState): string {
  const brief = briefFor(scope, state);
  const choice = state.choices[state.target];
  const run = currentRun(state);
  if (run) return ["Scripted task run · context received", run.title, "", ...run.steps,
    ...run.rules.map(rule => `Rule: ${rule}`), ...run.sources.flatMap(source => [source.name, `“${source.quote}”`]),
    "", run.result, "", `Next: ${PREPARE} reviewer, or ${PREPARE} next.`].join("\n");
  return [
    `Task context · ${state.target === "reviewer" ? "reviewer" : "next task"}`,
    brief.title, "", feedbackLine(state), brief.why, "",
    ...brief.sources.flatMap(source => [source.name, `“${source.quote}”`, ""]),
    `Left out: ${brief.leftOut}.`, "",
    choice === "use" ? `✓ ${brief.tokens} tokens queued for ${state.target === "reviewer" ? "the reviewer" : "your next task"}. Nothing sent.`
      : choice === "skip" ? "Skipped for this task. Existing context stays unchanged."
        : `Suggested · ${brief.tokens} tokens · outside context until accepted.`,
    choice ? `Try ${PREPARE} run to see the example request and response.` : "",
  ].filter(line => line !== undefined).join("\n");
}

export const BRIEF_SEND_DELAY = 1500;
/** One staged draft, one deadline and one send. Busy/review states hold the
 * draft without resetting its delay; removing it invalidates the deadline. */
export class BriefDelivery {
  key: string | null = null;
  private due = 0;
  private delivered = false;
  stage(key: string | null, now: number) {
    if (key === this.key) return;
    this.key = key;
    this.due = now + BRIEF_SEND_DELAY;
    this.delivered = false;
  }
  remaining(now: number): number | null {
    return this.key && !this.delivered ? Math.max(0, this.due - now) : null;
  }
  claim(now: number, busy: boolean, reviewing: boolean): boolean {
    if (!this.key || this.delivered || now < this.due || busy || reviewing) return false;
    this.delivered = true;
    return true;
  }
  retry() { this.delivered = false; }
}
