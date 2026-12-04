"use client";

import { useId, useRef } from "react";
import DotField from "./DotField";
import PreviewLink from "./PreviewLink";
import kit from "@/app/(landing)/page.module.css";
import styles from "./Close.module.css";
import { LitMark } from "./ComingSoon";
import { ClaudeMark, Icon } from "./Icons";
import { useInView } from "./useInView";

const ORBIT = "M10 250a490 240 0 1 1 980 0a490 240 0 1 1 -980 0";

/** Launch status for the product preview. */
export default function Close() {
  const ref = useRef<HTMLElement>(null);
  const lit = useInView(ref, { threshold: 0.12 });
  const id = useId();
  const fade = `${id}-fade`;
  const mask = `${id}-mask`;
  return (
    <section ref={ref} className={styles.close} id="start" aria-labelledby="close-title" data-lit={lit} data-grid-launch>
      <DotField shape="launch" />
      <svg className={styles.orbit} data-orbit viewBox="0 0 1000 500" fill="none" aria-hidden="true" focusable="false">
        <defs>
          <linearGradient id={fade} x1="0" y1="0" x2="0" y2="1" gradientUnits="objectBoundingBox">
            <stop stopColor="white" />
            <stop offset="0.85" stopColor="white" stopOpacity="0" />
          </linearGradient>
          <mask id={mask} x="0" y="0" width="1000" height="500" maskUnits="userSpaceOnUse">
            <rect width="1000" height="500" fill={`url(#${fade})`} />
          </mask>
        </defs>
        <g mask={`url(#${mask})`}>
          <path className={styles.orbitTrack} d={ORBIT} vectorEffect="non-scaling-stroke" />
          <path className={styles.orbitShine} d={ORBIT} pathLength="100" vectorEffect="non-scaling-stroke" />
        </g>
      </svg>
      <div className={`${kit.wrap} ${styles.inner}`}>
        <div className={styles.copy}>
          <div className={styles.identity}>
            <p className={styles.status} data-grid-label>In development</p>
            <LitMark size={56} glintClassName={styles.markGlint} />
          </div>
          <h2 className={styles.line} id="close-title" data-grid-title>Coming soon.</h2>
          <p className={styles.lede}>Your AI&rsquo;s context, finally in your hands.</p>
          <PreviewLink className={styles.demo} view="app" desktop="Explore the demo" compact="How it works" />
        </div>
        <div className={styles.release}>
          <div className={styles.platforms} aria-label="Planned releases">
            <span><Icon name="laptop" /> The Mac app</span>
            <span><ClaudeMark /> A Claude Code plugin</span>
          </div>
          <p className={styles.fine}>
            We&rsquo;re building illumen. These previews show what&rsquo;s ahead.
          </p>
        </div>
      </div>
    </section>
  );
}
