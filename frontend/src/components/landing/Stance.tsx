"use client";

import { type CSSProperties, useEffect, useRef, useState } from "react";
import kit from "@/app/(landing)/page.module.css";
import { reducedMotion } from "./motion";
import DotField from "./DotField";
import styles from "./Stance.module.css";

/** A few of the things that decide what a coding agent reads: its rules and
 * memory files, and the memory tools, skills and plugins people add. */
const SOURCES = ["CLAUDE.md", "MEMORY.md", "claude-mem", "Superpowers", "Context7"];

/** Where illumen stands, between the hero and how it works: one line on what
 * memory tools do out of sight and what illumen does about it (lets you see
 * it and fix it), the sources it means, and the promise that what it shows
 * is read, not guessed. The second
 * half of the line waits in faded ink until the line comes into view, and
 * then the hero's light passes over it once, leaving it lit, and picks out
 * each source as it goes. With reduced motion it is lit from the start.
 * Nothing here takes a click. */
export default function Stance() {
  const line = useRef<HTMLHeadingElement>(null);
  const [lit, setLit] = useState(false);
  const [armed, setArmed] = useState(false);

  useEffect(() => {
    const el = line.current;
    if (!el) return;
    if (reducedMotion() || typeof IntersectionObserver === "undefined") {
      setLit(true);
      return;
    }
    if (el.getBoundingClientRect().top >= window.innerHeight * 0.88) setArmed(true);
    // Most of the line in view, above the bottom of the screen, so the light
    // is seen passing rather than caught at the edge.
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[entries.length - 1].isIntersecting) {
          setLit(true);
          observer.disconnect();
        }
      },
      { rootMargin: "0px 0px -12% 0px", threshold: 0.75 },
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  return (
    <section
      className={lit ? `${styles.stance} ${styles.on}` : styles.stance}
      id="stance"
      aria-labelledby="stance-title"
      data-reveal={armed || undefined}
    >
      <DotField shape="leaves" />
      <div className={`${kit.wrap} ${styles.content}`}>
        <h2 className={styles.line} id="stance-title" ref={line} data-grid-statement>
          Your rules, memory, files, and tools.{" "}
          <span className={styles.second}>
            <span className={styles.lit}>One context you can see and shape.</span>
          </span>
        </h2>
        <ul className={styles.sources} aria-label="Some of what decides what it reads">
          {SOURCES.map((name, i) => (
            <li key={name} className={styles.source} style={{ "--i": i } as CSSProperties}>
              {name}
            </li>
          ))}
        </ul>
        <p className={styles.promise}>
          See what was sent. Review what to change. Suggestions show their evidence and stay yours to accept.
        </p>
      </div>
    </section>
  );
}
