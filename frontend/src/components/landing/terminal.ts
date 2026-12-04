// The hero's second view, Claude Code with the illumen plugin, drawn: a
// made-up session in ~/invoice-service that summarises itself, after which the
// plugin speaks up, and a prompt that answers the plugin's two commands. The
// pure parts: what the session shows after each step, how long each step
// takes and what Claude Code's spinner says meanwhile, what the status line
// and the pane say, which commands match and what the prompt answers. Nothing
// here runs Claude Code or asks the network; every number is a sample.
import { tokensText } from "@/lib/landing";
import { PREPARE, briefCommand, type BriefAction } from "./taskBrief";

/** The session's model room, in tokens. */
export const ROOM = 200_000;

/** How long the letter at `i` takes to type after the one before it, in ms:
 * a quick typist's pace (about 130 words a minute), a little uneven, and a
 * beat longer after a space. The same on every play. */
export function letterMs(text: string, i: number): number {
  return 65 + ((i * 37) % 31) + (text[i - 1] === " " ? 40 : 0);
}

/** The pause between the last letter typed and Enter, in ms. */
export const ENTER_MS = 450;

/** One model request: what the cache held and served again, and what the
 * model had to read again. */
export type Request = { reused: number; again: number };

/** What Claude Code is busy with while a step waits, as its spinner says:
 * Claude thinking (the token count climbs), /compact writing its summary
 * (it reads the chat first, then the count climbs), or a tool running. */
export type Doing = "think" | "summary" | "tool";

export type Line =
  | { kind: "user"; text: string }
  /** /compact is done: its result under the command, then the plugin's seam row. */
  | { kind: "done" }
  /** A tool call; once it has run, what it printed. */
  | { kind: "tool"; text: string; result?: string }
  | { kind: "reply"; text: string }
  /** Claude Code's permission prompt, right above the prompt box while it
   * asks. `choice` is the option lit (1 to 3), or "no" once it was answered
   * No: the tool's call is left saying the turn was interrupted. */
  | { kind: "ask"; command: string; about: string; rule: string; choice: 1 | 2 | 3 | "no" }
  /** /illumen-forgot's output, drawn inline. */
  | { kind: "forgot" }
  /** A command's one-line answer, printed plain, and a dim line under it if it has one. */
  | { kind: "text"; text: string; note?: string }
  /** The grey line Claude Code leaves when a turn is done: how long it took. */
  | { kind: "worked"; text: string };

export type Step = {
  /** How long before it lands, in ms (before its typing starts, if it types). */
  wait: number;
  /** What Claude Code is busy with during the wait, which its spinner says. */
  doing?: Doing;
  /** Typed into the prompt first, a letter at a time; then it is sent. */
  type?: string;
  /** What it sends starts a turn: the spinner shows, with this verb, until
   * the turn ends (its "Worked for" line, /compact's result, or a No). */
  spin?: string;
  line?: Line;
  /** The last tool call's result: it has run. */
  result?: string;
  /** Moves the permission prompt's choice (2, 3), or answers it ("no"). */
  choose?: 2 | 3 | "no";
  /** The gone messages this step put back for Claude to read, by index. */
  back?: number[];
  request?: Request;
  /** The context's size after the summary. */
  compacted?: number;
  /** The plugin's note shows from here. */
  toast?: boolean;
  /** /illumen-forgot has been viewed from here. */
  forgot?: boolean;
};

/** The requests before the session on screen: a long chat, nearly full. */
export const EARLIER: Request[] = [
  { reused: 141_000, again: 4_200 },
  { reused: 148_000, again: 3_100 },
  { reused: 154_500, again: 5_800 },
  { reused: 163_000, again: 2_400 },
];

/** The two things you typed that the summary dropped. */
export const LEFT_OUT = [
  "Never run the migrations against the shared staging database. Use the local docker one.",
  "Keep the v2 response shape exactly as it is. The mobile app still pins v2.",
] as const;

export const FORGOT = "/illumen-forgot";

/** When it summarised: the plugin names a compaction by its time. */
export const SUMMARISED_AT = "11:24";

/** What /illumen-forgot restore answers, in the plugin's own words. */
export function restoredText(picks: readonly number[]): string {
  const n = picks.length;
  return `Put back ${n} ${n === 1 ? "message" : "messages"} from before the ${SUMMARISED_AT} compaction.`;
}

/** The dim line under it. The plugin hands what it put back to Claude as a
 * note it doesn't show, so Claude reads it with the next request: the one
 * your next message makes. The prompt is left as it is. */
export function restoredNote(picks: readonly number[]): string {
  return `Claude reads ${picks.length === 1 ? "it" : "them"} with your next message.`;
}

/** The verb Claude Code's spinner says while /compact writes its summary. */
const COMPACTING = "Compacting conversation";

// Paced as Claude Code runs, a little quicker: /compact takes 8 s (it can
// take tens), each first think 4 to 6 s, a tool a second or two, and the
// prompts are typed at a person's pace. Skip jumps to the end. After the
// restore, nothing goes in the prompt: you ask again in your own words, and
// Claude, reading what was put back, keeps to it.
export const SCRIPT: Step[] = [
  { wait: 700, type: "/compact", spin: COMPACTING },
  { wait: 8000, doing: "summary", line: { kind: "done" }, compacted: 26_000, toast: true },
  { wait: 1800, type: "run the migrations so I can test the new column", spin: "Pondering" },
  {
    wait: 5500,
    doing: "think",
    line: { kind: "tool", text: "Bash(npm run migrate -- --env staging)" },
    request: { reused: 26_000, again: 1_200 },
  },
  {
    wait: 500,
    line: {
      kind: "ask",
      command: "npm run migrate -- --env staging",
      about: "Run the database migrations on staging",
      rule: "npm run migrate *",
      choice: 1,
    },
  },
  { wait: 2000, choose: 2 },
  { wait: 350, choose: 3 },
  { wait: 700, choose: "no" },
  { wait: 1100, type: FORGOT },
  { wait: 300, line: { kind: "forgot" }, forgot: true },
  { wait: 2200, type: `${FORGOT} restore 1` },
  { wait: 300, line: { kind: "text", text: restoredText([0]), note: restoredNote([0]) }, back: [0] },
  { wait: 900, type: "ok, run the migrations", spin: "Percolating" },
  {
    wait: 4000,
    doing: "think",
    line: {
      kind: "reply",
      text: "You asked me never to use shared staging, so I'll run them on the local docker database.",
    },
    request: { reused: 27_200, again: 1_500 },
  },
  {
    wait: 900,
    line: { kind: "tool", text: "Bash(npm run migrate -- --env local)" },
    request: { reused: 28_700, again: 2_100 },
  },
  { wait: 1600, doing: "tool", result: "Applied 3 migrations" },
  {
    wait: 2400,
    doing: "think",
    line: { kind: "reply", text: "Migrations applied to the local docker database. The new column is there." },
    request: { reused: 30_800, again: 3_600 },
  },
  { wait: 300, line: { kind: "worked", text: "Worked for 9s · done 11:25 AM" } },
];

/** How long step `i` takes, in ms: its wait, then any typing and the Enter after it. */
export function stepMs(i: number): number {
  const st = SCRIPT[i];
  if (st.type === undefined) return st.wait;
  let ms = st.wait + ENTER_MS;
  for (let k = 1; k < st.type.length; k++) ms += letterMs(st.type, k);
  return ms;
}

/** Whether a step ends the turn that's running. */
const endsTurn = (st: Step) => st.line?.kind === "done" || st.line?.kind === "worked" || st.choose === "no";

/** Claude Code's spinner, as it stands when a step's wait begins. */
export type Spin = {
  verb: string;
  /** What it's busy with during this wait; null between a tool's call and its prompt. */
  doing: Doing | null;
  /** How much of the turn had passed when this wait began, and how long the wait is, in ms. */
  before: number;
  wait: number;
  /** The tokens counted when this wait began. */
  tokens: number;
  /** How long Claude last thought this turn, in ms, once it has and isn't thinking again. */
  thought: number | null;
};

/** Tokens a second while Claude thinks. */
const THINK_RATE = 190;
/** How long /compact reads the chat before its summary's tokens come, in ms. */
const SUMMARY_READ_MS = 1500;

/** The tokens counted `ms` into a wait of `wait` ms: while Claude thinks,
 * at its rate; while /compact writes, steadily up to the summary's size. */
function tokensIn(doing: Doing | null | undefined, ms: number, wait: number): number {
  if (doing === "think") return (ms * THINK_RATE) / 1000;
  if (doing === "summary") {
    return (SUMMARY_TOKENS * Math.max(0, ms - SUMMARY_READ_MS)) / Math.max(1, wait - SUMMARY_READ_MS);
  }
  return 0;
}

/** The spinner while step `n` waits (once `n` steps have landed): null when
 * no turn is running, and while the permission prompt asks (it takes the
 * spinner's place). */
export function spinAt(n: number): Spin | null {
  if (n >= SCRIPT.length) return null;
  let turn: { verb: string; from: number } | null = null;
  let asking = false;
  for (let i = 0; i < n; i++) {
    const st = SCRIPT[i];
    if (st.spin) turn = { verb: st.spin, from: i + 1 };
    if (st.line?.kind === "ask") asking = true;
    if (st.choose === "no") asking = false;
    if (endsTurn(st)) turn = null;
  }
  if (!turn || asking) return null;
  let before = 0;
  let tokens = 0;
  let thought: number | null = null;
  for (let i = turn.from; i < n; i++) {
    before += stepMs(i);
    tokens += tokensIn(SCRIPT[i].doing, SCRIPT[i].wait, SCRIPT[i].wait);
    if (SCRIPT[i].doing === "think") thought = SCRIPT[i].wait;
  }
  const doing = SCRIPT[n].doing ?? null;
  return { verb: turn.verb, doing, before, wait: SCRIPT[n].wait, tokens, thought: doing === "think" ? null : thought };
}

/** A token count as the spinner spells it: 940, 1.2k. */
const spinTokens = (n: number) => (n < 1000 ? String(n) : `${(n / 1000).toFixed(1)}k`);

/** A length of time as Claude Code spells it: 9s, 1m 4s. */
const spinClock = (s: number) => (s < 60 ? `${s}s` : `${Math.floor(s / 60)}m ${s % 60}s`);

/** The spinner's words `ms` into its wait: the verb, then in brackets how
 * long the turn has run, the tokens so far and whether Claude is thinking or
 * how long it thought (each once there's something to say). */
export function spinWords(sp: Spin, ms: number): { verb: string; rest: string } {
  const into = Math.min(Math.max(ms, 0), sp.wait);
  const secs = Math.floor((sp.before + into) / 1000);
  const tokens = Math.round(sp.tokens + tokensIn(sp.doing, into, sp.wait));
  const parts: string[] = [];
  if (secs > 0) parts.push(spinClock(secs));
  if (tokens > 0) parts.push(`↓ ${spinTokens(tokens)} tokens`);
  if (sp.doing === "think") parts.push("thinking with high effort");
  else if (sp.thought !== null) parts.push(`thought for ${Math.max(1, Math.floor(sp.thought / 1000))}s`);
  return { verb: `${sp.verb}…`, rest: parts.length ? `(${parts.join(" · ")})` : "" };
}

/** The summary: from how many tokens to how many, and when. */
export const SUMMARY_FROM = 165_400;
export const SUMMARY_TO = 26_000;
/** The summary's own size, in tokens: /compact's spinner counts up to it. */
const SUMMARY_TOKENS = 7_400;

/** The plugin's commands, as it registers them. */
export const COMMANDS = [
  { name: "/illumen", about: "Open illumen's pane: how full it is, and what it forgot" },
  { name: FORGOT, about: "What the last summary dropped of what you typed, and a way to put it back" },
  { name: PREPARE, about: "Preview a sourced brief for the next task or reviewer" },
] as const;

const total = (r: Request) => r.reused + r.again;
const pct = (n: number) => Math.round(n * 100);

/** A token count as the status line spells it: 999, 26k, 165k. */
export const compactTokens = (n: number) => (n >= 1000 ? `${Math.round(n / 1000)}k` : String(Math.round(n)));

const SUMMARY = `${compactTokens(SUMMARY_FROM)} → ${compactTokens(SUMMARY_TO)}`;

export type Session = {
  requests: Request[];
  /** Each keyed by its step, so a line that follows another (Compacted after
   * Compacting) comes in as a line of its own. */
  lines: { key: string; line: Line }[];
  tokens: number;
  fill: number;
  /** Which request came first after the summary, once there was one. */
  compactedAt: number | null;
  toast: boolean;
  /** Whether /illumen-forgot has been viewed by the script. */
  forgotSeen: boolean;
  /** The gone messages the script put back, by index. */
  restored: number[];
  /** Whether a request has reported how full it is since the summary. */
  measured: boolean;
};

/** What the session shows once `n` steps of the script have landed. */
export function sessionAt(n: number): Session {
  const requests = [...EARLIER];
  const lines: Session["lines"] = [];
  let tokens = total(EARLIER[EARLIER.length - 1]);
  let compactedAt: number | null = null;
  let toast = false;
  let forgotSeen = false;
  const restored: number[] = [];
  let measured = true;
  SCRIPT.slice(0, n).forEach((st, i) => {
    if (st.type !== undefined) lines.push({ key: `${i}t`, line: { kind: "user", text: st.type } });
    if (st.line) lines.push({ key: `${i}l`, line: st.line });
    for (const n of st.back ?? []) if (!restored.includes(n)) restored.push(n);
    if (st.choose !== undefined) {
      const at = lines.map((l) => l.line.kind).lastIndexOf("ask");
      const ask = lines[at]?.line;
      if (ask?.kind === "ask") lines[at] = { key: lines[at].key, line: { ...ask, choice: st.choose } };
    }
    if (st.result !== undefined) {
      const at = lines.map((l) => l.line.kind).lastIndexOf("tool");
      const tool = lines[at]?.line;
      if (tool?.kind === "tool") lines[at] = { key: lines[at].key, line: { ...tool, result: st.result } };
    }
    if (st.forgot) forgotSeen = true;
    if (st.compacted !== undefined) {
      tokens = st.compacted;
      compactedAt = requests.length;
      measured = false;
    }
    if (st.request) {
      requests.push(st.request);
      tokens = total(st.request);
      measured = true;
    }
    if (st.toast) toast = true;
  });
  return { requests, lines, tokens, fill: tokens / ROOM, compactedAt, toast, forgotSeen, restored, measured };
}

/** The plugin's line under the prompt: how full, once measured, and "2 gone"
 * until you've looked (/illumen-forgot) or put both back. */
export function statusText(s: Session, { forgotSeen, putBack }: { forgotSeen: boolean; putBack: number }): string {
  const parts: string[] = [];
  if (s.measured) parts.push(`${pct(s.fill)}% full`);
  if (s.compactedAt !== null && !forgotSeen && !s.forgotSeen && putBack < LEFT_OUT.length) parts.push("2 gone", FORGOT);
  return parts.length ? "⚠ illumen: " + parts.join(" · ") : "";
}

/** Whether Claude Code lists commands above the prompt: once you type "/",
 * and only until a space. */
export function showsMenu(ask: string): boolean {
  const said = ask.trim();
  return said.startsWith("/") && !/\s/.test(said);
}

/** The commands the menu lists for what's typed, the one Enter runs first. */
export function matches(ask: string): { name: string; about: string }[] {
  if (!showsMenu(ask)) return [];
  const name = ask.trim();
  return COMMANDS.filter((c) => c.name.startsWith(name));
}

/** What Enter runs: a part of a command's name runs the command the menu
 * lights (the first, unless `highlighted` moved it); anything else as it's typed. */
export function resolve(ask: string, highlighted = 0): string {
  const said = ask.trim();
  const name = said.split(/\s+/)[0];
  if (!said.startsWith("/") || COMMANDS.some((c) => c.name === name)) return said;
  const list = COMMANDS.filter((c) => c.name.startsWith(name));
  const pick = showsMenu(said) ? list[highlighted] : undefined;
  const first = pick ?? list[0];
  return first ? first.name + said.slice(name.length) : said;
}

/** What Tab types: the highlighted match's name, or null when there's nothing
 * to complete (no match, or the prompt already says it), so Tab moves focus. */
export function complete(ask: string, highlighted: number): string | null {
  const list = matches(ask);
  if (!list.length) return null;
  const name = (list[highlighted] ?? list[0]).name;
  return name === ask ? null : name;
}

/** The highlight after an arrow key: one step through `n` matches, wrapping. */
export function moveHighlight(i: number, n: number, dir: 1 | -1): number {
  return n > 0 ? (i + dir + n) % n : 0;
}

export type Answer = {
  brief?: BriefAction;
  /** "forgot" draws /illumen-forgot's receipt; "text" prints `text`, and `note` dim under it. */
  kind: "forgot" | "text";
  text?: string;
  note?: string;
  /** Which gone messages are put back after this, by index. */
  back?: number[];
  /** What happens to the plugin's pane. */
  pane?: "open" | "close";
  /** Whether it was /illumen-forgot: the note goes, the status line drops "2 gone". */
  forgot?: boolean;
};

const USAGE = `Usage: ${FORGOT}, or ${FORGOT} restore [n…]`;

/** What the prompt answers. No model runs here, so anything but the plugin's
 * commands gets an honest answer, never a made-up one. `putBack` is what's
 * been put back already. A restore, as the plugin's does, hands its messages
 * to Claude and leaves the prompt alone. */
export function answer(said: string, opts: { putBack: readonly number[]; paneOpen?: boolean }): Answer {
  const [name, ...args] = said.trim().split(/\s+/);
  if (name === PREPARE) {
    const brief = briefCommand(said);
    return brief ? { kind: "text", brief }
      : { kind: "text", text: `Usage: ${PREPARE} [task | reviewer | use | skip | run | next]` };
  }
  if (name === "/illumen") {
    return opts.paneOpen
      ? { kind: "text", text: "Closed the illumen pane. /illumen opens it again.", pane: "close" }
      : { kind: "text", text: "Opened the illumen pane. /illumen or Esc closes it.", pane: "open" };
  }
  if (name === FORGOT) {
    if (args[0] === "restore") {
      const all = LEFT_OUT.map((_, i) => i);
      const asked = args.slice(1).map((a) => parseInt(a, 10) - 1);
      const pick = args.length > 1 ? all.filter((i) => asked.includes(i)) : all;
      if (!pick.length) return { kind: "text", text: USAGE, forgot: true };
      return {
        kind: "text",
        text: restoredText(pick),
        note: restoredNote(pick),
        back: allBack(pick, opts.putBack),
        forgot: true,
      };
    }
    if (args.length) return { kind: "text", text: USAGE, forgot: true };
    return { kind: "forgot", forgot: true };
  }
  if (name.startsWith("/"))
    return { kind: "text", text: `Unknown slash command: ${name}. This drawing answers /illumen and ${FORGOT}.` };
  return { kind: "text", text: "This is a drawing, so no model answers here. Type / for the plugin's commands." };
}

/** The gone messages in either list, in order, each once: what the script
 * put back and what you did. */
export function allBack(a: readonly number[], b: readonly number[]): number[] {
  return LEFT_OUT.flatMap((_, i) => (a.includes(i) || b.includes(i) ? [i] : []));
}

/** What the seam row and the receipt say of yours is gone. */
export const GONE_WORDS = "2 things you typed are gone";

/** What the seam row's Put back says once it's done. */
export const BACK_WORDS = "put back";

/** /illumen-forgot's output, part by part: the drawing styles each. */
export const FORGOT_OUT = {
  before: `The summary at ${SUMMARISED_AT} left out `,
  gone: "2 things you told Claude",
  after: ":",
  caveat: "Claude can't see these any more. They weren't found word for word in the summary.",
  /** After an item that was put back, as the plugin's receipt marks it. */
  restored: "  (restored)",
} as const;

const ORDINALS = ["first", "second"] as const;

/** The line naming the command that puts an item back: for the first one not
 * put back yet, or null when none is left. */
export function restoreHint(restored: readonly number[] = []): string | null {
  const i = LEFT_OUT.findIndex((_, n) => !restored.includes(n));
  return i < 0 ? null : `${FORGOT} restore ${i + 1}    puts the ${ORDINALS[i]} one back`;
}

/** The line under the items: what Claude still can't see, once some are back. */
export function forgotCaveat(restored: readonly number[] = []): string {
  const left = LEFT_OUT.flatMap((_, n) => (restored.includes(n) ? [] : [n]));
  if (left.length === LEFT_OUT.length) return FORGOT_OUT.caveat;
  if (left.length === 0) return "Claude reads both again.";
  return `Claude still can't see the ${ORDINALS[left[0]]} one. It wasn't found word for word in the summary.`;
}

/** /illumen-forgot's output as lines of text; `restored` marks the ones put
 * back, which Claude reads again. */
export function forgotLines(restored: readonly number[] = []): string[] {
  const hint = restoreHint(restored);
  return [
    FORGOT_OUT.before + FORGOT_OUT.gone + FORGOT_OUT.after,
    "",
    ...LEFT_OUT.map((text, i) => `${i + 1}  ${text}${restored.includes(i) ? FORGOT_OUT.restored : ""}`),
    "",
    forgotCaveat(restored),
    ...(hint ? [hint] : []),
  ];
}

/** What a screen reader hears for the receipt: the same lines, read through. */
export function forgotSaid(restored: readonly number[] = []): string {
  return forgotLines(restored)
    .filter(Boolean)
    .map((l) => l.replace(/\s{2,}/g, " "))
    .join(" ");
}

/** The seam row's words before its "2 things you typed are gone". */
export const SEAM_TEXT = `─ Claude Code summarised the chat · ${SUMMARY} · `;

/** The note the plugin shows once the summary lands, before its link. */
export const NOTE_TEXT = "It summarised the chat. 2 things you typed are gone · ";

// ---------- the pane ----------

/** How many characters wide the pane's bars are. */
export const PANE_CELLS = 34;
const CUT = Math.round(0.92 * PANE_CELLS);

/** How full, as the pane says it. */
export function paneFull(s: Session): { big: string; small: string } {
  return s.measured
    ? { big: `${pct(s.fill)}% full`, small: `${tokensText(s.tokens)} of ${tokensText(ROOM)}` }
    : { big: "Summarised", small: "how full it is shows after the next reply" };
}

/** The pane's bar of block characters, lit to how full it is, with ┊ where
 * Claude Code summarises: [the lit part, the rest]. */
export function fullBar(s: Session): [string, string] {
  const filled = s.measured ? Math.round(s.fill * PANE_CELLS) : 0;
  let bar = "";
  for (let i = 0; i < PANE_CELLS; i++) bar += i === CUT ? "┊" : i < filled ? "█" : "░";
  return [bar.slice(0, filled), bar.slice(filled)];
}

/** Under the bar once it has summarised: a ╵ where it stood before, and what that means. */
export const PEAK = {
  mark: " ".repeat(Math.round((SUMMARY_FROM / ROOM) * PANE_CELLS)) + "╵",
  note: `${pct(SUMMARY_FROM / ROOM)}% before the summary · ┊ where it summarises`,
} as const;

/** What takes the room, each part with its terminal colour and its share of the bar. */
export function roomParts(s: Session): { label: string; tokens: number; hue: string; cells: number }[] {
  const parts = (
    [
      ["Instructions", 9_400, "--tc-instr"],
      ["Tools", 6_800, "--tc-tools"],
      ["Added", 2_400, "--tc-added"],
      ["Summary", SUMMARY_TOKENS, "--tc-summary"],
      ["Its work", Math.max(0, s.tokens - SUMMARY_TO), "--tc-work"],
    ] as const
  ).filter((p) => p[1] > 0);
  const sum = parts.reduce((n, p) => n + p[1], 0);
  let used = 0;
  return parts.map(([label, tokens, hue], i) => {
    const cells = i === parts.length - 1 ? PANE_CELLS - used : Math.round((tokens / sum) * PANE_CELLS);
    used += cells;
    return { label, tokens, hue: `var(${hue})`, cells: Math.max(0, cells) };
  });
}

/** How full it is once the session ends, in percent: the try row's ring. */
export const END_PCT = pct(sessionAt(SCRIPT.length).fill);
