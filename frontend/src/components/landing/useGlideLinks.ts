"use client";

import { useEffect, useRef } from "react";
import { demoGlideY, glideY, inPageId } from "./glide";
import { reducedMotion } from "./motion";

/** In-page links glide to their section and stop just under the sticky nav
 * (`navSelector`); the logo's "#top" goes to the very top. The page scrolls
 * inside its own root (the nearest `[data-scroller]`), not the document.
 * A link with `data-show="app" | "plugin"` first asks `onShow` to switch the
 * hero's view. Focus lands on the section's heading, without scrolling.
 * Modified clicks and links to ids that aren't on the page are left alone. */
export function useGlideLinks(navSelector: string, onShow: (view: "app" | "plugin") => void) {
  const show = useRef(onShow);
  useEffect(() => {
    show.current = onShow;
  });

  useEffect(() => {
    let pending: number | null = null;
    function onClick(e: MouseEvent) {
      const a = (e.target as Element | null)?.closest?.('a[href^="#"]');
      if (!a || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      const id = inPageId(a.getAttribute("href"));
      if (id === null) return;
      let target = id === "top" ? null : document.getElementById(id);
      if (id !== "top" && !target) return;
      let preview = id === "win";
      // A desktop link activated after resizing still has a useful destination.
      if (preview && target?.getClientRects().length === 0) {
        target = document.getElementById("how-it-works");
        preview = false;
      }
      if (preview) target = target?.closest<HTMLElement>("[data-demo-area]") ?? target;
      if (id !== "top" && !target) return;
      e.preventDefault();
      const view = (a as HTMLElement).dataset.show;
      if (preview && (view === "app" || view === "plugin")) show.current(view);

      if (pending !== null) window.cancelAnimationFrame(pending);
      const scroll = () => {
        pending = null;
        const nav = document.querySelector(navSelector);
        const scroller = nav?.closest("[data-scroller]") ?? null;
        const navHeight = nav?.getBoundingClientRect().height ?? 0;
        const behavior: ScrollBehavior = reducedMotion() ? "auto" : "smooth";
        const phone = window.matchMedia("(max-width: 760px)").matches;
        // Sections include generous top padding. Land on their content on
        // phones, keeping the heading directly below the navigation.
        const content = !preview && phone ? target?.querySelector<HTMLElement>("[data-grid-label]") ?? target : target;
        const rect = content?.getBoundingClientRect();
        const top = rect ? rect.top - (scroller?.getBoundingClientRect().top ?? 0) : null;
        const scrollY = scroller?.scrollTop ?? window.scrollY;
        const destination = preview && rect && top !== null
          ? demoGlideY(top, scrollY, navHeight, scroller?.clientHeight ?? window.innerHeight, rect.height)
          : glideY(top, scrollY, navHeight, phone ? 20 : 12);
        if (scroller) scroller.scrollTo({ top: destination, behavior });
        else window.scrollTo({ top: destination, behavior });
        const land = (target ? target.querySelector<HTMLElement>("h2, h1") || target : document.getElementById("hero-title")) as HTMLElement | null;
        if (land) {
          land.setAttribute("tabindex", "-1");
          land.focus({ preventScroll: true });
        }
      };
      // Wait for an app/terminal switch to commit before centering its content.
      if (preview) pending = window.requestAnimationFrame(scroll);
      else scroll();
    }
    document.addEventListener("click", onClick);
    return () => {
      if (pending !== null) window.cancelAnimationFrame(pending);
      document.removeEventListener("click", onClick);
    };
  }, [navSelector]);
}
