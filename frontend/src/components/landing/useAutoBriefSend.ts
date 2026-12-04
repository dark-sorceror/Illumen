"use client";

import { useEffect, useRef, useState } from "react";
import { BriefDelivery } from "./taskBrief";

/** Functional send delay, rather than an animation. Hidden previews do not send. */
export function useAutoBriefSend(key: string | null, busy: boolean, reviewing: boolean, hidden: boolean, send: () => boolean | void) {
  const [readyKey, setReadyKey] = useState<string | null>(null);
  const queue = useRef(new BriefDelivery());
  const latestSend = useRef(send);
  useEffect(() => { latestSend.current = send; });
  useEffect(() => {
    setReadyKey(null);
    queue.current.stage(hidden ? null : key, performance.now());
    if (!key || hidden) return;
    let timer: ReturnType<typeof setTimeout>;
    const mature = () => {
      if (queue.current.key !== key) return;
      const remaining = queue.current.remaining(performance.now());
      if (remaining === null) return;
      if (remaining > 0) timer = setTimeout(mature, Math.ceil(remaining));
      else setReadyKey(key);
    };
    mature();
    return () => clearTimeout(timer);
  }, [key, hidden]);
  useEffect(() => {
    if (key && readyKey === key && !hidden && queue.current.claim(performance.now(), busy, reviewing)) {
      if (latestSend.current() === false) queue.current.retry();
    }
  }, [key, readyKey, busy, reviewing, hidden]);
  if (!key) return undefined;
  if (reviewing) return "Queued · reviewing sources";
  if (readyKey !== key) return "Sending in 1.5s";
  return busy ? "Queued · finishing current reply" : "Sending…";
}
