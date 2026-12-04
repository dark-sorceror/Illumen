"use client";

import { type RefObject, useEffect, useRef } from "react";
import { reducedMotion } from "./motion";
import { observePageScroll } from "./pageScroll";
import { landAt, pickStep } from "./stepLine";

/** A phone, where the story's figure sits over its steps rather than beside
 * them: StorySection.module.css's own width. */
export const NARROW = "(max-width: 900px)";
/** Short screens leave the figure unpinned and choose steps by button.
 * Taller screens keep the scroll-driven walkthrough. */
export const UNPINNED = "(max-height: 620px), (max-width: 760px) and (max-height: 700px)";

/** The story's parts the scroll is read from. */
export type StoryParts = {
  story: RefObject<HTMLElement | null>;
  steps: RefObject<(HTMLElement | null)[]>;
  stage: RefObject<HTMLElement | null>;
};

/** Which of the story's steps the reader is on, from 0, told to `onStep`
 * as it changes: the last whose words have reached a line across the screen
 * (pickStep, in stepLine.ts). Beside the figure a step's middle counts, at
 * the middle of the figure where it pins; where the figure pins over the
 * steps, a step's top, a fixed distance below the figure's real bottom. `first` is true for the first choice after the
 * page opens or the figure pins again, which the figure takes without
 * travelling there. It listens to the scroll only while the story is near,
 * and not at all where the figure doesn't pin. It coalesces page scroll and resize measurements into one frame,
 * ignoring scrolls inside the chat and terminal. The figure's height goes on the story as --stage-h, so a step that
 * focus scrolls to lands under it. */
export function useActiveStep(
  { story: storyRef, steps: stepRefs, stage: stageRef }: StoryParts,
  onStep: (step: number, first: boolean) => void,
): void {
  const tell = useRef(onStep);
  useEffect(() => {
    tell.current = onStep;
  });

  useEffect(() => {
    const story = storyRef.current;
    if (!story) return;
    const narrow = window.matchMedia(NARROW);
    const unpinned = window.matchMedia(UNPINNED);
    // The step chosen last, for pickStep's hysteresis; null until the first
    // choice, and again while the figure doesn't pin.
    let chosen: number | null = null;
    const pick = () => {
      if (unpinned.matches) {
        chosen = null;
        return;
      }
      const stage = stageRef.current;
      const boxes = stepRefs.current.map((el) => el?.getBoundingClientRect() ?? null);
      const next = pickStep({
        // A step not drawn yet is never reached.
        tops: boxes.map((box) => box?.top ?? Infinity),
        heights: boxes.map((box) => box?.height ?? 0),
        vh: window.innerHeight,
        pinnedBottom: narrow.matches && stage ? stage.getBoundingClientRect().bottom : null,
        figure: stage?.offsetHeight ?? 0,
        current: chosen,
      });
      if (next === chosen) return;
      const first = chosen === null;
      chosen = next;
      tell.current(next, first);
    };
    // Listen only to the landing scroller, not the nested demonstrations.
    let stopListening: (() => void) | null = null;
    const listen = (on: boolean) => {
      if (on && !stopListening) stopListening = observePageScroll(story, pick);
      else if (!on && stopListening) { stopListening(); stopListening = null; }
    };
    pick();
    if (typeof IntersectionObserver === "undefined") {
      listen(true);
      return () => listen(false);
    }
    const observer = new IntersectionObserver(
      (entries) => {
        const near = entries[entries.length - 1].isIntersecting;
        listen(near);
        if (near) pick();
      },
      { rootMargin: "25% 0px 25% 0px" },
    );
    observer.observe(story);
    return () => {
      observer.disconnect();
      listen(false);
    };
  }, [storyRef, stepRefs, stageRef]);

  useEffect(() => {
    const stage = stageRef.current;
    const story = storyRef.current;
    if (!stage || !story || typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver(() => story.style.setProperty("--stage-h", `${stage.offsetHeight}px`));
    observer.observe(stage);
    return () => observer.disconnect();
  }, [storyRef, stageRef]);
}

/** Scrolls the landing so step `i` is the one read (landAt, in stepLine.ts),
 * and says whether it did: where the figure doesn't pin, the step is the
 * caller's to show. The landing scrolls inside its own root, as its links do
 * (useGlideLinks.ts): smoothly, or at once with reduced motion. The figure
 * then follows the scroll, step by step; focus stays where it is. */
export function glideToStep(i: number, { story: storyRef, steps: stepRefs, stage: stageRef }: StoryParts): boolean {
  const story = storyRef.current;
  const stage = stageRef.current;
  const step = stepRefs.current[i];
  if (!story || !stage || !step || window.matchMedia(UNPINNED).matches) return false;
  const scroller = story.closest<HTMLElement>("[data-scroller]");
  // Sticky `top` is from the scroller's top, which the page puts at the
  // window's.
  const pinTop = (scroller?.getBoundingClientRect().top ?? 0) + (parseFloat(getComputedStyle(stage).top) || 0);
  const box = step.getBoundingClientRect();
  // Phone step placeholders follow the complete sticky stage. Their first
  // edge recovers its natural origin even while the stage itself is pinned;
  // the section origin also includes the introduction above the card.
  const firstTop = window.matchMedia("(max-width: 760px)").matches
    ? stepRefs.current[0]?.getBoundingClientRect().top : undefined;
  const top = landAt({
    top: box.top,
    height: box.height,
    vh: window.innerHeight,
    pinnedBottom: window.matchMedia(NARROW).matches ? pinTop + stage.offsetHeight : null,
    figure: stage.offsetHeight,
    storyTop: firstTop === undefined ? story.getBoundingClientRect().top : firstTop - stage.offsetHeight,
    pinTop,
    scrollTop: scroller ? scroller.scrollTop : window.scrollY,
    first: i === 0,
  });
  const behavior: ScrollBehavior = reducedMotion() ? "auto" : "smooth";
  if (scroller) scroller.scrollTo({ top, behavior });
  else window.scrollTo({ top, behavior });
  return true;
}
