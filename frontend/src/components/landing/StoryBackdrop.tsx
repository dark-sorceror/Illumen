"use client";

import { useLayoutEffect, useRef } from "react";
import kit from "@/app/(landing)/page.module.css";
import DotField from "./DotField";
import { observeStoryBackdrop } from "./backdropScroll";

/** The card's sticky container carries its field through entry and exit. */
export default function StoryBackdrop() {
  const ref = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    const backdrop = ref.current;
    const section = backdrop?.closest<HTMLElement>("[data-grid-story]");
    if (backdrop && section) return observeStoryBackdrop(backdrop, section);
  }, []);
  return (
    <div ref={ref} className={kit.storyBackdrop} aria-hidden="true">
      <div className={kit.storyBackdropSurface}>
        <DotField shape="wave" />
      </div>
    </div>
  );
}
