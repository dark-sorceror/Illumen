"use client";

import { type RefObject, useEffect, useMemo, useRef } from "react";
import { ChatScroll } from "./chatPlace";
import { connectChatViewport } from "./chatViewport";

export function useChatPlace(scrollRef: RefObject<HTMLElement | null>) {
  const keeper = useRef(new ChatScroll());
  const viewport = useRef<ReturnType<typeof connectChatViewport>>(null);
  useEffect(() => {
    const scroller = scrollRef.current;
    if (!scroller) return;
    const connected = connectChatViewport(scroller, keeper.current);
    viewport.current = connected;
    return () => { connected?.dispose(); viewport.current = null; };
  }, [scrollRef]);
  return useMemo(() => ({
    toEnd: () => viewport.current?.toEnd(),
    toElement: (el: HTMLElement, gap: number, automatic = false) => viewport.current?.toElement(el, gap, automatic),
    canFollow: () => keeper.current.canFollow(),
  }), []);
}
