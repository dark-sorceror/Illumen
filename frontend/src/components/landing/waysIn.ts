// The keypad of compatible tools and models. Product routes are separate.
export type TileIcon =
  | "claude-code.svg"
  | "codex.svg"
  | "claude-spark.png"
  | "chatgpt.svg"
  | "gemini-spark.png"
  | "grok.svg"
  | "chip";

export type Tile = {
  id: string;
  name: string;
  icon: TileIcon;
  mono?: boolean;
};

export const CATALOG: Tile[] = [
  { id: "claude-code", name: "Claude Code", icon: "claude-code.svg" },
  { id: "codex", name: "Codex", icon: "codex.svg" },
  { id: "claude", name: "Claude", icon: "claude-spark.png" },
  { id: "chatgpt", name: "OpenAI", icon: "chatgpt.svg", mono: true },
  { id: "gemini", name: "Gemini", icon: "gemini-spark.png" },
  { id: "grok", name: "Grok", icon: "grok.svg", mono: true },
  { id: "local", name: "Local models", icon: "chip" },
];

export const LAND = { step: 90, ms: 640 };
export const landTotal = (tiles = CATALOG.length) => (tiles - 1) * LAND.step + LAND.ms;
