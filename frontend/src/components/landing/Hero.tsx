"use client";

import { type CSSProperties, type KeyboardEvent, type ReactNode } from "react";
import kit from "@/app/(landing)/page.module.css";
import { ClaudeMark, Icon } from "./Icons";
import HeroReply from "./HeroReply";
import styles from "./Hero.module.css";
import PreviewLink from "./PreviewLink";

export type HeroView = "app" | "plugin";

/** The first screen (the copy beside one footnoted reply), then the shared app/plugin preview. */
export default function Hero({
  window,
  tryRow,
  view,
  onView,
  title,
  replay,
}: {
  window: ReactNode;
  tryRow: ReactNode;
  view: HeroView;
  onView: (view: HeroView, focus?: boolean) => void;
  title: string;
  replay?: ReactNode;
}) {
  const plug = view === "plugin";
  function onKey(e: KeyboardEvent<HTMLButtonElement>, mine: HeroView) {
    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    e.preventDefault();
    onView(mine === "app" ? "plugin" : "app", true);
  }

  return (
    <section className={styles.hero} aria-labelledby="hero-title">
      {/* The first screen: the copy, and a reply with what it drew on. */}
      <div className={styles.first}>
        <div className={`${kit.wrap} ${styles.firstIn}`}>
          <div className={styles.copy} data-hero-copy>
            <p className={styles.eyebrow}>The context layer for AI agents</p>
            <h1 className={styles.h1} id="hero-title">
              <span className={styles.lit}>
                Is your AI behaving?
              </span>
            </h1>
            <p className={`${styles.sub} ${styles.desktopSub}`}>
              See what each reply drew on, and what it missed. Fix what&rsquo;s stale or wrong, and illumen learns
              what matters to your work for the next task.
            </p>
            <p className={`${styles.sub} ${styles.phoneSub}`}>
              See what each reply drew on. Fix what&rsquo;s wrong, and illumen learns for next time.
            </p>
            <div className={styles.actions}>
              <PreviewLink className={styles.demoLink} view={view} desktop="Explore the demo" compact="How it works" compactHref="#how-it-works" />
              <span className={styles.launchNote}>Coming soon</span>
            </div>
          </div>
          <HeroReply />
        </div>
      </div>
      <div className={`${kit.wrap} ${styles.layout}`}>
        <div className={styles.preview} data-demo-area>
          <figure className={styles.shot} aria-label="Interactive demo. No live requests. Try the feature controls below.">
            <div className={plug ? `${styles.win} ${styles.isTerm}` : styles.win} id="win">
              <div className={styles.winBar}>
                <i style={{ "--c": "var(--tl-r)" } as CSSProperties} aria-hidden="true" />
                <i style={{ "--c": "var(--tl-y)" } as CSSProperties} aria-hidden="true" />
                <i style={{ "--c": "var(--tl-g)" } as CSSProperties} aria-hidden="true" />
                <span aria-hidden="true">{title}</span>
                {replay}
              </div>
              {window}
            </div>
          </figure>
          <div className={styles.demoControls}>
            <div className={styles.switch} role="tablist" aria-label="Two ways to use illumen">
              <button
                type="button"
                role="tab"
                id="tab-app"
                aria-selected={!plug}
                aria-controls="app"
                tabIndex={plug ? -1 : 0}
                onClick={() => onView("app")}
                onKeyDown={(e) => onKey(e, "app")}
              >
                <Icon name="laptop" />
                Mac app
              </button>
              <button
                type="button"
                role="tab"
                id="tab-plugin"
                aria-selected={plug}
                aria-controls="view-plugin"
                tabIndex={plug ? 0 : -1}
                onClick={() => onView("plugin")}
                onKeyDown={(e) => onKey(e, "plugin")}
              >
                <ClaudeMark />
                Claude Code plugin
              </button>
            </div>
            {tryRow}
          </div>
        </div>
      </div>
    </section>
  );
}
