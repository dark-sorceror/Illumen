// The types of the images it imports (castIcons/), which next-env.d.ts
// brings in too, once a build has written it.
/// <reference types="next/image-types/global" />
"use client";

import { type CSSProperties, useLayoutEffect, useRef, useState } from "react";
import DotField from "./DotField";
import PreviewLink from "./PreviewLink";
import kit from "@/app/(landing)/page.module.css";
import chatgpt from "./castIcons/chatgpt.svg";
import claudeCode from "./castIcons/claude-code.svg";
import claudeSpark from "./castIcons/claude-spark.png";
import codex from "./castIcons/codex.svg";
import geminiSpark from "./castIcons/gemini-spark.png";
import grok from "./castIcons/grok.svg";
import { reducedMotion } from "./motion";
import styles from "./Sections.module.css";
import { useInView } from "./useInView";
import { CATALOG, type Tile, type TileIcon } from "./waysIn";

/** Claude Code's mascot, peeking over the top of the plugin's card: its head
 * above the card's edge, the rest of it behind, and its two hands on the
 * edge. It rises into view as the card scrolls in, blinks now and then, and
 * every so often stretches up for a better look. Decorative. */
function Peek() {
  return (
    <svg className={styles.peek} viewBox="0 3.6 24 11" aria-hidden="true">
      <defs>
        <clipPath id="plugin-peek-ledge">
          <rect x="-2" y="0" width="28" height="13.6" />
        </clipPath>
        <clipPath id="plugin-peek-hands">
          <rect x="-2" y="0" width="28" height="14.6" />
        </clipPath>
      </defs>
      <g clipPath="url(#plugin-peek-ledge)">
        <g className={styles.peekIn}>
          <g className={styles.peekLook}>
            <path
              fillRule="evenodd"
              clipRule="evenodd"
              d="M20.998 10.949H24v3.102h-3v3.028h-1.487V20H18v-2.921h-1.487V20H15v-2.921H9V20H7.488v-2.921H6V20H4.487v-2.921H3V14.05H0V10.95h3V5h17.998v5.949zM6 10.949h1.488V8.102H6v2.847zm10.51 0H18V8.102h-1.49v2.847z"
            />
            <rect className={styles.lid} x="6" y="8.102" width="1.488" height="2.847" />
            <rect className={styles.lid} x="16.51" y="8.102" width="1.49" height="2.847" />
          </g>
        </g>
      </g>
      <g clipPath="url(#plugin-peek-hands)">
        <g className={styles.peekIn}>
          <rect x="0" y="12.6" width="3" height="2" />
          <rect x="21" y="12.6" width="3" height="2" />
        </g>
      </g>
    </svg>
  );
}

/** A chip, for a model that runs on your Mac: a 16px line icon. */
const CHIP =
  "M5.7 4.5h4.6a1.2 1.2 0 0 1 1.2 1.2v4.6a1.2 1.2 0 0 1-1.2 1.2H5.7a1.2 1.2 0 0 1-1.2-1.2V5.7a1.2 1.2 0 0 1 1.2-1.2z" +
  "M6.5 2.5v2M9.5 2.5v2M6.5 11.5v2M9.5 11.5v2M2.5 6.5h2M2.5 9.5h2M11.5 6.5h2M11.5 9.5h2";

/** Each file in castIcons/ the catalog shows, where the build put it. */
const FILES: Record<Exclude<TileIcon, "chip">, string> = {
  "claude-code.svg": claudeCode.src,
  "codex.svg": codex.src,
  "claude-spark.png": claudeSpark.src,
  "chatgpt.svg": chatgpt.src,
  "gemini-spark.png": geminiSpark.src,
  "grok.svg": grok.src,
};

/** A tile's mark, large: the product's own, exactly as supplied in
 * castIcons/, or the chip's line icon for a model with no logo. A one-colour
 * mark (ChatGPT's, Grok's) takes the words' colour through a mask: ink on
 * paper, light in the dark. Decorative: the name under it says it. */
export function TileMark({ tile }: { tile: Tile }) {
  if (tile.icon === "chip")
    return (
      <svg className={styles.markLine} viewBox="0 0 16 16" aria-hidden="true">
        <path d={CHIP} />
      </svg>
    );
  const src = FILES[tile.icon];
  if (tile.mono) {
    const art = `url(${src})`;
    return <span className={styles.markMono} style={{ WebkitMaskImage: art, maskImage: art }} aria-hidden="true" />;
  }
  return <img className={styles.mark} src={src} alt="" draggable={false} />;
}

/** One integration: its mark, name, and how it connects. */
function TileCard({ tile, i }: { tile: Tile; i: number }) {
  const place = { "--i": i } as CSSProperties;
  return (
    <li
      className={styles.tile}
      data-id={tile.id}
      style={place}
    >
      <span className={styles.photo} data-grid-cell role="img" aria-label={tile.name} tabIndex={0}>
        <TileMark tile={tile} />
        <span className={styles.tileName} aria-hidden="true">{tile.name}</span>
      </span>
      <span className={styles.tileTooltip} aria-hidden="true">{tile.name}</span>
    </li>
  );
}

/** The catalog, in an even grid. Each item lifts under the pointer.
 * The first time the board comes into view the items ease in one by one. The server render, a board already on screen
 * when the page opens, and a reader who asked for less motion all see it
 * landed. */
function Board() {
  const ref = useRef<HTMLUListElement>(null);
  // Below the fold when the page opens, with motion allowed: the tiles wait
  // off the board until it's in view.
  const [waiting, setWaiting] = useState(false);
  // In view: its top in the upper 80% of the screen.
  const seen = useInView(ref, { once: true, margin: "0px 0px -20% 0px" });
  useLayoutEffect(() => {
    const board = ref.current;
    if (!board || reducedMotion() || typeof IntersectionObserver === "undefined") return;
    if (board.getBoundingClientRect().top < window.innerHeight) return;
    setWaiting(true);
  }, []);
  const land = waiting ? (seen ? "go" : "wait") : undefined;
  return (
    <ul ref={ref} className={`${styles.connections} ${styles.collage}`} data-land={land} data-grid-keypad aria-label="Compatible AI tools and models">
      {CATALOG.map((tile, i) => <TileCard key={tile.id} tile={tile} i={i} />)}
    </ul>
  );
}

/** A simple keypad of compatible models, followed by the terminal plugin. */
export default function WaysIn() {
  return (
    <section className={`${kit.sec} ${styles.section}`} id="ways-in" aria-labelledby="ways-title">
      <DotField shape="crossing" />
      <div className={kit.wrap}>
        <div className={styles.integrationLayout}>
          <div className={kit.head}>
            <span className={kit.kicker} data-grid-label>Integrations</span>
            <h2 className={kit.h2} id="ways-title" data-grid-title>Bring your own AI.</h2>
            <PreviewLink className={styles.appPreview} view="app" desktop="Explore the app" compact="See how it works" />
          </div>
          <Board />
        </div>
        <article className={styles.plugin} data-grid-panel id="plugin" aria-labelledby="plugin-title">
          <Peek />
          <div className={styles.words}>
            <span className={kit.kicker} data-grid-label>In your terminal</span>
            <h3 className={styles.lead} id="plugin-title" data-grid-title>The Claude Code plugin</h3>
            <p className={styles.say}>Review what a summary left out. Choose what to put back.</p>
          </div>
          <PreviewLink className={styles.preview} view="plugin" desktop="Preview the plugin" compact="Trace context sources" />
        </article>
      </div>
    </section>
  );
}
