// How it works: one chat's context, drawn as the object the model reads, and
// what each of the four steps shows of it: that it's read whole, then the
// loop of inspecting it, fixing it and checking the fix. The chat is the
// hero's, "Flaky upload test", at its eighth turn, run on your own Anthropic
// key: there illumen builds each request, so every edit shown here can be
// made, and the next request and what its answer drew on can be shown. The
// parts, their sizes, what the latest answer drew on and the line it quoted,
// the fix illumen suggests and the passages it rests on, the edits and what
// they cost the cache, the next turn, how its work held up and the record of
// every turn are all here, so the figure only draws them. Pure, so a test can
// read it.

/** How much the model can read at once, in tokens. */
export const WINDOW = 200_000;

/** The turn the figure starts at: the eighth. */
export const TURN = 8;

/** One part of what the model reads. `hue` names its colour token. */
export type Part = { id: string; label: string; note: string; tokens: number; hue: string };

/** The chat's context at its eighth turn, in the order the model reads it.
 * The summary stands in for turns 1 to 6, and blames the wrong file for the
 * flake; turn 7 ran the suite ten times; turn 8 asked why, and read two
 * files to answer. */
export const PARTS: Part[] = [
  { id: "instr", label: "Instructions", note: "its rules", tokens: 3_900, hue: "--c-instr" },
  { id: "tools", label: "Tools", note: "read, edit, run, search", tokens: 5_300, hue: "--c-tools" },
  { id: "summary", label: "Summary", note: "blames uploader.ts", tokens: 2_400, hue: "--c-summary" },
  { id: "runs", label: "Its work", note: "the suite, run ten times", tokens: 12_600, hue: "--c-work" },
  { id: "you", label: "Your message", note: "“Why does it still flake?”", tokens: 9, hue: "--c-you" },
  { id: "retry", label: "src/retry.ts", note: "read this turn", tokens: 1_100, hue: "--c-added" },
  { id: "test", label: "upload.test.ts", note: "read this turn", tokens: 2_300, hue: "--c-added" },
];

/** The latest answer: the words it quotes, where they came from (a part,
 * and the line in it), and the files it drew on, named as its receipt
 * names them. The quote's name sits apart from its "(" only so the motion
 * test, which looks for timers, doesn't take this copy for one. */
export const REPLY = {
  lead: "It waits on a real ",
  quote: "setTimeout" + "(r, 200)",
  rest: ": on a slow run, it checks too early.",
  from: { id: "test", line: 41 },
  drew: [
    { id: "test", file: "upload.test.ts" },
    { id: "retry", file: "src/retry.ts" },
  ],
};

/** The part taken out: its ten test runs, read and done with. */
export const OUT = "runs";

/** The part rewritten, and what it says after: the summary, set right
 * about the cause. A few words change, so its size stays the same. */
export const REWRITE = { id: "summary", note: "blames the test’s timer" };

/** What illumen suggests, before the rewrite: a judgment, not a fact read
 * from the chat, so it says so, quotes the two passages it rests on, each
 * from the part it's in, and changes nothing until you use it. The summary
 * still blames uploader.ts; the test, as read this turn, waits on a real
 * timer (the line the latest answer quoted). */
export const SUGGESTION: { kind: string; rests: { id: string; claim: string; line?: number; words: string }[] } = {
  kind: "a judgment",
  rests: [
    { id: "summary", claim: "The summary blames uploader.ts", words: "flake is in uploader.ts" },
    { id: "test", claim: "but the test points to its timer", line: REPLY.from.line, words: REPLY.quote },
  ],
};

/** Fixing it, move by move, in the order the figure makes them: take out
 * its work (the cache line goes in on the row after it), then illumen
 * suggests the summary's rewrite, then you use it and the summary is
 * rewritten (the line moves up to it, earlier). */
export const MOVES = ["out", "suggest", "rewrite"] as const;
export type Move = (typeof MOVES)[number];

/** The moves that change what the model reads: the edits. A suggestion
 * changes nothing until it's used. */
export const EDITS = ["out", "rewrite"] as const satisfies readonly Move[];

/** The next turn, the first sent after the edits: what changes in it, part
 * by part (your new message, and the files, read the turn before and still
 * in it), its answer, with what it drew on (the rewritten summary, and the
 * test it fixed), and how the work held up, as the test's own run reports
 * it: it ran the suite ten times again, as at turn 7, and every run passed. */
export const NEXT: {
  n: number;
  parts: Record<string, { note: string; tokens?: number }>;
  said: string;
  drew: { id: string; name: string }[];
  ran: { file: string; passed: number; runs: number };
} = {
  n: TURN + 1,
  parts: {
    you: { note: "“Fix it.”", tokens: 3 },
    retry: { note: `read at turn ${TURN}` },
    test: { note: `read at turn ${TURN}` },
  },
  said: "Done: the test fakes its timer now.",
  drew: [
    { id: "summary", name: "Summary" },
    { id: "test", name: "upload.test.ts" },
  ],
  ran: { file: "upload.test.ts", passed: 10, runs: 10 },
};

export type Step = { t: string; s: string; phone: string };

export const STEPS: Step[] = [
  {
    t: "See the whole request.",
    phone: "See the rules, files and conversation assembled for this request.",
    s:
      "This is the context assembled for one turn. Rules, tools, memories, files, and the conversation " +
      "carried forward all become parts of the request.",
  },
  { t: "Inspect it.", phone: "Find what takes space and which source the answer quoted.",
    s: "What takes the room, and what the last answer drew on, down to the line it quoted." },
  {
    t: "Fix it.",
    phone: "Remove stale work or correct a summary. Review the change before sending.",
    s:
      "Take out what’s stale. illumen spots what’s wrong and suggests a fix, quoting both sides; you decide. " +
      "Before you send, see what it frees and what it costs: change something early, and everything after it is " +
      "read again, uncached.",
  },
  {
    t: "Check it.",
    phone: "Check your edit reached the next request, then verify the result.",
    s:
      "Check that the next request carries your change, then inspect the reply and test output. In this " +
      "example, all ten test runs pass. Each turn stays on record, on your Mac.",
  },
];

/** The loop the last three steps make, a word each, as it's said beside the
 * step numbers: Inspect, Fix, Check, and round again. Step i + 1 is LOOP[i]. */
export const LOOP: string[] = STEPS.slice(1).map((s) => s.t.replace(/ it\.$/, ""));

/** One turn on record: what the model read that turn, part by part. */
export type Turn = { n: number; parts: Record<string, number> };

const BASE = { instr: 3_900, tools: 5_300 };

/** The chat's record: what the model read at each of its nine turns. The
 * chat itself ("chat") fills it to 73% over the first six; the summary
 * stands in for them from the seventh; the eighth is what the figure starts
 * from; the ninth is the next turn, sent after the edits. */
export const TURNS: Turn[] = [
  ...[1_800, 16_400, 38_900, 71_200, 104_600, 136_800].map((chat, i) => ({ n: i + 1, parts: { ...BASE, chat } })),
  { n: 7, parts: { ...BASE, summary: 2_400, runs: 12_600 } },
  { n: 8, parts: { ...BASE, summary: 2_400, runs: 12_600, you: 9, retry: 1_100, test: 2_300 } },
  { n: 9, parts: { ...BASE, summary: 2_400, you: 3, retry: 1_100, test: 2_300 } },
];

/** How full a set of parts leaves the window: their tokens, and the share
 * of the window that is, as a whole percent. */
export function fullness(parts: { tokens: number }[]): { tokens: number; pct: number } {
  const tokens = parts.reduce((sum, p) => sum + p.tokens, 0);
  return { tokens, pct: Math.round((tokens / WINDOW) * 100) };
}

const LARGEST = Math.max(...PARTS.map((p) => p.tokens));

/** How long a part's bar is: its share of the largest part, never less
 * than a sliver, so even a one-line message shows. */
export function barOf(tokens: number): number {
  return Math.min(1, Math.max(0.02, tokens / LARGEST));
}

/** A row as one step shows it. */
export type Row = Part & {
  /** Drawn: it takes a row in the card. */
  shown: boolean;
  /** In the object: counted in how full it is, and read. */
  in: boolean;
  /** Its bar and its count show. */
  sized: boolean;
  /** The latest answer drew on it. */
  drew: boolean;
  /** It shows the line the latest answer quoted. */
  quoted: boolean;
  /** Taken out by the reader. */
  out: boolean;
  /** Quoted by the suggestion, while it waits to be used. */
  cited: boolean;
  /** Rewritten by the reader: `note` is what it says now. */
  rewritten: boolean;
  /** Changed since the turn before, as the next request carries it. */
  changed: boolean;
  /** Its note (and its size) as the next turn has them. */
  next: boolean;
};

/** Where an edit breaks the cache. `at` is the first row read again (null
 * if nothing changed), and `index` how many shown rows come before it,
 * which is where the figure draws the line. Everything read before it stays
 * cached (`cached` tokens); from it on, everything is read again, uncached
 * (`reread`). */
export type Cut = { at: string | null; index: number; cached: number; reread: number };

/** The cache line for a set of rows: at the first row that changed. A part
 * taken out changes the place it leaves, so the line sits on the row after
 * it; a part rewritten changes itself. */
export function cutOf(rows: Row[]): Cut {
  let at: string | null = null;
  let pending = false;
  for (const r of rows) {
    if (r.out) pending = true;
    else if (r.shown && (pending || r.rewritten)) {
      at = r.id;
      break;
    }
  }
  const shown = rows.filter((r) => r.shown);
  const index = at === null ? shown.length : shown.findIndex((r) => r.id === at);
  const counted = (list: Row[]) => list.filter((r) => r.in).reduce((sum, r) => sum + r.tokens, 0);
  return { at, index, cached: counted(shown.slice(0, index)), reread: counted(shown.slice(index)) };
}

/** The figure at one step. */
export type Shown = {
  rows: Row[];
  tokens: number;
  pct: number;
  /** What the latest answer drew on (step 2, and the next turn's at step 4). */
  drew: string[];
  /** From step 3: illumen's suggestion, once it's made: waiting for you
   * ("open"), or used. */
  suggestion: "open" | "used" | null;
  /** From step 3: how many of the edits are made, what they free, and
   * where they break the cache. */
  edits: { made: number; frees: number; cut: Cut } | null;
  /** The record of every turn (step 4). */
  turns: Turn[] | null;
};

/** The figure at step `step`, from 0, with the first `made` of the moves
 * made (all of them unless the figure is partway through fixing). Each step
 * keeps what the one before it did: sizes from step 2 on, the moves from
 * step 3 on. Step 4 is the next turn, sent with the edits: the rewritten
 * summary marked as changed, the parts that moved on with the turn as it
 * has them, and what its answer drew on. A part taken out folds away, and
 * the card gives the room it took to the tray under the rows
 * (StorySection.module.css, .roomy), so it keeps its height. */
export function stateAt(step: number, made: number = MOVES.length): Shown {
  const sized = step >= 1;
  const next = step >= 3;
  const n = step >= 2 ? Math.max(0, Math.min(MOVES.length, made)) : 0;
  const did = (m: Move) => MOVES.indexOf(m) < n;
  const suggestion = did("suggest") ? (did("rewrite") ? "used" : "open") : null;
  const cites = suggestion === "open" ? SUGGESTION.rests.map((q) => q.id) : [];
  const drew = step === 1 ? REPLY.drew.map((d) => d.id) : next ? NEXT.drew.map((d) => d.id) : [];
  const rows = PARTS.map((part) => {
    const out = did("out") && part.id === OUT;
    const rewritten = did("rewrite") && part.id === REWRITE.id;
    const turned = next ? NEXT.parts[part.id] : undefined;
    return {
      ...part,
      note: rewritten ? REWRITE.note : (turned?.note ?? part.note),
      tokens: turned?.tokens ?? part.tokens,
      shown: !out,
      in: !out,
      sized,
      drew: drew.includes(part.id),
      quoted: step === 1 && part.id === REPLY.from.id,
      out,
      cited: cites.includes(part.id),
      rewritten,
      changed: next && rewritten,
      next: turned !== undefined,
    };
  });
  const full = fullness(rows.filter((r) => r.in));
  const frees = fullness(rows.filter((r) => r.out)).tokens;
  return {
    rows,
    ...full,
    drew,
    suggestion: step >= 2 ? suggestion : null,
    edits: step >= 2 ? { made: EDITS.filter(did).length, frees, cut: cutOf(rows) } : null,
    turns: step >= 3 ? TURNS : null,
  };
}
