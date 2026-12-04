/** A single scroll writer with a live destination. DOM and frame callbacks
 * are injected so growth, rounded scroll positions and cancellation can be tested. */
export type GlideOptions = {
  top: () => number;
  max: () => number;
  write: (top: number) => void;
  visible: () => boolean;
  reduced: () => boolean;
  now: () => number;
  frame: (callback: (time: number) => void) => number;
  cancel: (id: number) => void;
  settled: () => void;
};
export function createChatGlide(options: GlideOptions) {
  let target: (() => number) | null = null;
  let frame: number | null = null;
  let running = false;
  let last = 0;
  let steady = 0;
  const goal = () => Math.max(0, Math.min(options.max(), target?.() ?? options.top()));
  const write = (top: number) => options.write(Math.max(0, Math.min(options.max(), top)));
  const stop = () => {
    if (frame !== null) options.cancel(frame);
    frame = null;
    running = false;
    target = null;
  };
  const finish = () => { stop(); options.settled(); };
  const tick = (time: number) => {
    frame = null;
    if (!running || !target) return;
    if (!options.visible()) { stop(); return; }
    const destination = goal();
    const distance = destination - options.top();
    const dt = Math.max(1, Math.min(64, time - last));
    last = time;
    if (options.reduced() || Math.abs(distance) < 0.75) {
      // Snap the last fraction too: the scrollbar must reach the real end.
      write(destination);
      steady++;
      if (options.reduced() || steady >= 2) { finish(); return; }
    } else {
      steady = 0;
      const eased = Math.abs(distance) * (1 - Math.exp(-dt / 105));
      // A minimum pixel prevents rounded scrollTop implementations stalling.
      write(options.top() + Math.sign(distance) * Math.min(Math.abs(distance), Math.max(1, eased)));
    }
    frame = options.frame(tick);
  };
  return {
    to(destination: () => number) {
      target = destination;
      steady = 0;
      if (!options.visible()) { stop(); return; }
      if (options.reduced()) { write(goal()); finish(); return; }
      if (!running) {
        running = true;
        last = options.now();
        frame = options.frame(tick);
      }
    },
    stop,
    running: () => running,
  };
}
