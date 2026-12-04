// The drawing's open layers (the island, the turn's peek, the Context panel),
// newest last. Esc closes the top one only, and focus goes back to its opener.
export type Layer = { id: string; opener: string | null };

/** Opens `id` on top. If it's open already it stays where it is, and what
 * opened it last (when anything did) is where focus goes back to. */
export function openLayer(stack: readonly Layer[], id: string, opener: string | null): Layer[] {
  return stack.some((l) => l.id === id)
    ? stack.map((l) => (l.id === id ? { id, opener: opener ?? l.opener } : l))
    : [...stack, { id, opener }];
}

export function closeLayer(stack: readonly Layer[], id: string): Layer[] {
  return stack.filter((l) => l.id !== id);
}

export function topLayer(stack: readonly Layer[]): Layer | null {
  return stack.length ? stack[stack.length - 1] : null;
}
