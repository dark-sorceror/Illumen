/** Scripted product preview. No inference, training, or persistence happens here.
 * A proposed task brief is separate from the context until explicitly accepted.
 * Source excerpts remain the authority; feedback never changes their words. */
export type Answer = "use" | "skip" | null;
export type Part = {
  id: string;
  name: string;
  note: string;
  tokens: number;
  hue: string;
  proposed?: boolean;
};
export type Lesson = { id: string; looksFor: string; fixes: number };
export type Source = { path: string; quote: string; origin: "project" | "approved" };
export type Task = {
  id: string;
  label: string;
  message: string;
  lesson: string;
  reason: string;
  parts: readonly Part[];
  sources: readonly Source[];
  leftOut: string;
};

export const LESSONS: readonly Lesson[] = [
  { id: "safeguards", looksFor: "Payment safeguards", fixes: 3 },
  { id: "conventions", looksFor: "Existing UI conventions", fixes: 2 },
];

export const TASKS: readonly Task[] = [
  {
    id: "refunds", label: "Refund worker", lesson: "safeguards",
    message: "Add retries to the refund worker.",
    reason: "You’ve kept payment safeguards in similar tasks. These two sources cover retry safety.",
    parts: [
      { id: "rules", name: "Project rules", note: "CLAUDE.md", tokens: 640, hue: "--c-instr" },
      { id: "files", name: "Working files", note: "refund-worker.ts + tests", tokens: 1_120, hue: "--c-work" },
      { id: "brief", name: "Task brief", note: "2 relevant excerpts", tokens: 180, hue: "--c-summary", proposed: true },
    ],
    sources: [
      { path: "decisions/refunds.md", origin: "project", quote: "Reuse the original idempotency key when retrying a refund." },
      { path: "Earlier refund task", origin: "approved", quote: "Always test that a retry cannot create a second refund." },
    ],
    leftOut: "UI conventions · unrelated to this task",
  },
  {
    id: "settings", label: "Settings shortcut", lesson: "conventions",
    message: "Add a keyboard shortcut to open Settings.",
    reason: "You’ve kept existing UI conventions in similar tasks. These sources cover app shortcuts.",
    parts: [
      { id: "rules", name: "Project rules", note: "CLAUDE.md", tokens: 640, hue: "--c-instr" },
      { id: "files", name: "Working files", note: "shortcuts.ts + Settings", tokens: 980, hue: "--c-work" },
      { id: "brief", name: "Task brief", note: "2 relevant excerpts", tokens: 140, hue: "--c-summary", proposed: true },
    ],
    sources: [
      { path: "docs/keyboard.md", origin: "project", quote: "App shortcuts must be remappable from Settings." },
      { path: "Earlier navigation task", origin: "approved", quote: "Use the shortcut registry instead of adding a window key listener." },
    ],
    leftOut: "Payment safeguards · unrelated to this task",
  },
];

/** Mandatory existing context stays in place, even when a brief is dismissed. */
export function contextFor(task: Task, answer: Answer): readonly Part[] {
  return task.parts.filter((part) => !part.proposed || answer === "use");
}
export function tokensFor(task: Task, answer: Answer): number {
  return contextFor(task, answer).reduce((total, part) => total + part.tokens, 0);
}

/** Feedback stays task-scoped. A dismissal is not a global negative preference. */
export function tally(lesson: Lesson, answers: Record<string, Answer>): { yes: number; no: number } {
  const relevant = TASKS.filter((task) => task.lesson === lesson.id);
  return {
    yes: lesson.fixes + relevant.filter((task) => answers[task.id] === "use").length,
    no: relevant.filter((task) => answers[task.id] === "skip").length,
  };
}
export const ANSWERS = {
  use: { label: "Use this brief", done: "Brief added", next: "Added to this task’s context. Nothing has been sent." },
  skip: { label: "Skip this time", done: "Skipped for this task", next: "Existing context stays unchanged. This is feedback for this task, not a global rule." },
} as const;

export const ROW_H = 44;
export const STEP_MS = 340;
export const HOLD_MS = 480;
export const FLAG_MS = 320;
export function targetOf(parts: readonly Part[]): number {
  return parts.findIndex((part) => part.proposed);
}
export function scanMs(parts: readonly Part[]): number {
  return Math.max(0, targetOf(parts)) * STEP_MS + HOLD_MS;
}
export function playMs(parts: readonly Part[]): number {
  return scanMs(parts) + FLAG_MS;
}
