// Where one request's context came from, and how far each source got:
// installed, loaded, sent to the model, used by the answer. Each source is
// a row. It reaches some of the four stages, in order, and its row ends on
// one line: what the answer did with it, or why it stopped, with a health
// check's warning where there is one, and its fix beside it. Each stage's
// count is how many sources reached it, worked out from the rows, so the
// counts narrow from left to right.
//
// What a trace shows is read from the session's transcript and its files,
// and each piece is labelled a fact. A model's reading of how a source bore
// on the answer is allowed in one place, labelled a guess, with the words it
// rests on, and it can be overruled.
//
// The request: turn 7 of a Claude Code session, after a summary at 11:24
// compacted turns 1 to 6. The figure draws each source as a lane running
// down through the stages, with that summary as a handoff across them: a
// source either passes through it or ends there. The numbers are this example's own, not the hero's.
// Pure, so the tests can run it, and so can the flow-in, whose delays are
// worked out here.

export type StageId = "installed" | "loaded" | "sent" | "used";

export type Stage = {
  id: StageId;
  /** As the column's head prints it: one word. */
  name: string;
  /** What reaching it means, said to a screen reader. */
  means: string;
};

/** The four stages, left to right. Each one shows more than the last:
 * there to be read, read in by the harness, sent to the model, and drawn on
 * by the answer. */
export const STAGES: readonly Stage[] = [
  { id: "installed", name: "Installed", means: "set up, or typed" },
  { id: "loaded", name: "Loaded", means: "read in by Claude Code" },
  { id: "sent", name: "Sent", means: "in the request to the model" },
  { id: "used", name: "Referenced", means: "explicitly opened or quoted; not proof of causal influence" },
];

export type Fix = {
  /** The button's words. */
  label: string;
  /** What the button says once it's pressed. */
  done: string;
  /** What changes because of it. */
  next: string;
  /** The same step where it's a command, with `code` between backticks. */
  via?: string;
};

/** A model's reading of how a source bore on the answer: not read from the
 * transcript, so it's labelled a guess, shows the words it rests on, and
 * can be overruled. */
export type Guess = {
  /** What it guesses, hedged as a guess is. */
  text: string;
  /** The answer's own words it rests on. */
  quote: string;
};

/** Overruling a guess: it's set aside, and the facts stay. */
export const OVERRULE: Fix = { label: "Overrule", done: "Overruled", next: "Set aside. The facts stay." };

/** Each lane's colour, by what kind of source it is. */
export type Lane = "rules" | "memory" | "skills" | "recall" | "you";

export type Source = {
  id: string;
  /** What kind of source it is, which sets its lane's colour. */
  lane: Lane;
  /** The word under its lane's end. */
  short: string;
  /** What it is, as the row names it. */
  name: string;
  /** Its small line under the name. */
  kind: string;
  /** Where it came from: a path, or who typed it. */
  from: string;
  /** How many of the four stages it reached, in order: 1 to 4. */
  reach: number;
  /** Its row's one line at the end: what the answer did with it, or why it
   * stopped. */
  said: string;
  /** Whether that line is a health check's warning. */
  warn?: boolean;
  /** A summary left it out. */
  dropped?: boolean;
  /** How many copies loaded: more than one is drawn as a double track. */
  copies?: number;
  /** What shows how far it got, each read from the session's transcript or
   * its files, with `code` between backticks. Facts only: nothing hedged. */
  facts: string[];
  /** A model's guess about it, labelled as one. One source has one. */
  guess?: Guess;
  /** What it held, a line each: the notes a memory tool recalled. */
  held?: string[];
  /** Its one-step fix, beside its line. */
  fix?: Fix;
  /** Where there's no fix illumen makes, what you can do yourself. */
  tip?: string;
};

// In the order they're listed before they're sorted (ordered): your rules,
// Claude Code's memory, a plugin's skills, a memory plugin, something you
// typed, and a file that never loaded.
export const SOURCES: readonly Source[] = [
  {
    id: "claude-md",
    lane: "rules",
    short: "quoted",
    name: "CLAUDE.md",
    kind: "your rules",
    from: "./CLAUDE.md",
    reach: 4,
    said: "quoted in the answer",
    facts: [
      "re-read from disk after the 11:24 summary",
      "sent at turn 7: 2.3k tokens",
      "quoted in the reply: “Store money as integer cents.”",
    ],
  },
  {
    id: "memory-md",
    lane: "memory",
    short: "12 lines cut",
    name: "MEMORY.md",
    kind: "Claude Code’s auto-memory",
    from: "~/.claude/projects/…/memory/MEMORY.md",
    reach: 4,
    said: "its newest 12 lines didn’t load",
    warn: true,
    facts: [
      "212 lines, 200 loaded: Claude Code loads the first 200 lines (or 25KB) when a session starts",
      "lines 201 to 212, the newest, didn’t load",
      "quoted in the reply: “The API tests need a local Redis.”",
    ],
    fix: {
      label: "Open at line 201",
      done: "Opened at line 201",
      next: "Move what matters above line 200, or trim the file, and all of it loads next session.",
    },
  },
  {
    id: "superpowers",
    lane: "skills",
    short: "loaded twice",
    name: "Superpowers",
    kind: "a plugin of skills",
    from: "~/.claude/plugins/…/superpowers/6.0.3 and /7.0.0",
    reach: 4,
    copies: 2,
    said: "loaded twice",
    warn: true,
    facts: [
      "6.0.3 and 7.0.0 both switched on",
      "sent at turn 7: each skill listed twice",
      "opened `systematic-debugging/SKILL.md`, from 7.0.0",
    ],
    fix: {
      label: "Turn 6.0.3 off",
      done: "6.0.3 is off here",
      next: "Next turn, each skill is listed once.",
    },
  },
  {
    id: "claude-mem",
    lane: "recall",
    short: "not referenced",
    name: "claude-mem",
    kind: "a memory plugin",
    from: "~/.claude-mem/, through its session-start hook",
    reach: 3,
    said: "4 notes recalled, none referenced",
    warn: true,
    facts: [
      "4 of its 214 notes recalled at session start",
      "sent at turn 7: 1.1k tokens",
      "none opened or quoted in the reply",
    ],
    held: [
      "The dashboard’s chart colors",
      "Why the Safari checkout timed out",
      "You prefer pnpm to npm",
      "Invoices moved to a nightly job",
    ],
  },
  {
    id: "instruction",
    lane: "you",
    short: "dropped",
    name: "Your instruction",
    kind: "“Don’t touch the retry logic.”",
    from: "You typed it in turn 3.",
    reach: 2,
    said: "dropped by the 11:24 summary",
    dropped: true,
    facts: [
      "sent at turns 3 to 6",
      "not in the 11:24 summary, nor in any memory file",
      "not sent at turn 7",
    ],
    guess: {
      text: "With it gone, the answer may have touched the retry logic.",
      quote: "I also shortened the retry delay in src/retry.ts.",
    },
    fix: {
      label: "Put back",
      done: "Put back",
      next: "Claude reads it with your next message.",
      via: "In Claude Code, the plugin’s `/illumen-forgot restore` does this.",
    },
  },
  {
    id: "agents-md",
    lane: "rules",
    short: "skipped",
    name: "AGENTS.md",
    kind: "shared project rules",
    from: "./AGENTS.md",
    reach: 1,
    said: "skipped: CLAUDE.md is read instead",
    facts: ["this session uses the default CLAUDE.md-or-AGENTS.md setting", "CLAUDE.md is present, so AGENTS.md did not load", "not sent at turn 7"],
    tip:
      "With the default setting, CLAUDE.md takes precedence here. To load both, select " +
      "`claude-md-and-agents-md` in Project instructions, or import `@AGENTS.md` from CLAUDE.md.",
  },
];

/** How its row's line is set: used by the answer, a warning, stopped, or
 * left out by a summary. */
export type Tone = "used" | "warn" | "stop" | "gone";

export function toneOf(source: Source): Tone {
  if (source.dropped) return "gone";
  if (source.warn) return "warn";
  return source.reach >= STAGES.length ? "used" : "stop";
}

// ---- the handoff ----------------------------------------------------------

/** The 11:24 summary, drawn as a line across every lane between loaded and
 * sent: a handoff each source passes through, or ends at. */
export const HANDOFF = {
  /** The stage it comes after. */
  after: 1,
  name: "11:24 summary",
  means: "Claude Code summarized turns 1 to 6; what it left out wasn't sent",
} as const;

/** Where the handoff sits among the lines across the figure. */
export const HANDOFF_LINE = HANDOFF.after + 1;

/** Where a stage's line sits across the figure: the handoff takes one place,
 * after loaded. */
export function lineOf(stage: number): number {
  return stage > HANDOFF.after ? stage + 1 : stage;
}

/** How far its lane runs: through the last stage it reached, or, for what
 * the summary dropped, to the summary. */
export function runsTo(source: Source): number {
  return source.dropped ? HANDOFF_LINE : lineOf(source.reach - 1);
}

/** Where its lane ends: the answer's tick, the line it stopped at, or the
 * summary that dropped it. */
export function endOf(source: Source): number {
  if (source.dropped) return HANDOFF_LINE;
  return lineOf(Math.min(source.reach, STAGES.length - 1));
}

/** How far it got, as a screen reader hears it before the row's line:
 * "Installed, loaded and sent; not used." */
export function reachLine(source: Source): string {
  const got = STAGES.slice(0, source.reach).map((s) => s.name.toLowerCase());
  const said = got.length > 1 ? `${got.slice(0, -1).join(", ")} and ${got[got.length - 1]}` : got[0];
  const missed = STAGES[source.reach];
  const line = missed ? `${said}; not ${missed.name.toLowerCase()}.` : `${said}.`;
  return line[0].toUpperCase() + line.slice(1);
}

/** How many sources reached each stage. */
export function counts(sources: readonly Source[]): number[] {
  return STAGES.map((_, i) => sources.filter((s) => s.reach > i).length);
}

/** The counts as one line, as a screen reader hears the heads. */
export function countsLine(sources: readonly Source[]): string {
  const n = counts(sources);
  return STAGES.map((stage, i) => `${n[i]} ${stage.name.toLowerCase()}`).join(", ");
}

/** The rows in the order the figure draws them: those that got furthest
 * first, so the rows step down left to right as the counts do. Sources that
 * got as far keep the order they're listed in. */
export function ordered(sources: readonly Source[]): Source[] {
  return [...sources].sort((a, b) => b.reach - a.reach);
}

/** The health checks' warnings: each source whose line is one, and what it
 * says. */
export function warnings(sources: readonly Source[]): { id: string; said: string }[] {
  return sources.filter((s) => s.warn).map((s) => ({ id: s.id, said: s.said }));
}

/** Which source is traced after one is tapped: that one, or none if it was
 * already traced. One at a time. */
export function toggle(open: string | null, id: string): string | null {
  return open === id ? null : id;
}

/** The fixes made, with one more. Each is made once. */
export function withFix(fixed: readonly string[], id: string): string[] {
  return fixed.includes(id) ? [...fixed] : [...fixed, id];
}

/** Words split at their backticks: even pieces are words, odd pieces code. */
export function pieces(text: string): string[] {
  return text.split("`");
}

// ---- the flow-in --------------------------------------------------------

/** Each row starts this long after the one above it, in ms. */
export const ROW_MS = 110;

/** A lane takes this long to draw from one line to the next, in ms. */
export const STAGE_MS = 300;

/** How long the end of a row (its line, and its fix) takes to pop in, with
 * its little bounce, in ms. */
export const POP_MS = 420;

/** When the nth row starts to draw, in ms. */
export function rowDelay(n: number): number {
  return n * ROW_MS;
}

/** When the nth row's end pops in: once its lane has reached it. */
export function endDelay(n: number, source: Source): number {
  return rowDelay(n) + endOf(source) * STAGE_MS;
}

/** How long the whole flow-in takes, in ms: until the last end has popped. */
export function flowMs(rows: readonly Source[]): number {
  return Math.max(0, ...rows.map((s, n) => endDelay(n, s) + POP_MS));
}
