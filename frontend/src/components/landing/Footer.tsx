"use client";

import { useEffect, useRef, useState } from "react";
import DotField from "./DotField";
import PreviewLink from "./PreviewLink";
import kit from "@/app/(landing)/page.module.css";
import IllumenMark from "@/components/IllumenMark";
import Wordmark from "@/components/Wordmark";
import { Icon } from "./Icons";
import { reducedMotion } from "./motion";

/** The brand and what illumen does, its links (the sections, the demos to
 * try, and one for agents, to the plain-text summary at /llms.txt), then the
 * name drawn large, lit from the left as it comes into view. */
export default function Footer() {
  const giant = useRef<HTMLDivElement>(null);
  const [lit, setLit] = useState(false);

  useEffect(() => {
    const el = giant.current;
    if (!el) return;
    if (reducedMotion() || typeof IntersectionObserver === "undefined") {
      setLit(true);
      return;
    }
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[entries.length - 1].isIntersecting) {
          setLit(true);
          observer.disconnect();
        }
      },
      { threshold: 0.4 },
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  return (
    <footer className={kit.footBar} aria-label="illumen" data-grid-footer>
      <DotField shape="diagonal" />
      <div className={`${kit.wrap} ${kit.footGrid}`}>
        <div className={kit.footBrand}>
          <a className={kit.brand} href="#top" aria-label="illumen, back to the top">
            <IllumenMark size={30} />
            <Wordmark className={kit.footWord} />
          </a>
          <p>Everything your AI reads, as one object you can see and shape.</p>
        </div>
        <nav className={kit.footCols} aria-label="Footer">
          <div className={kit.footCol}>
            <p className={kit.footH} data-grid-label>Product</p>
            <a href="#how-it-works">How it works</a>
            <a href="#it-learns">Personalization</a>
            <a href="#where-it-goes">Context sources</a>
            <a href="#ways-in">Integrations</a>
          </div>
          <div className={kit.footCol}>
            <p className={kit.footH} data-grid-label>Explore</p>
            <PreviewLink view="app" desktop="The app" compact="Context walkthrough" arrow={false} />
            <PreviewLink view="plugin" desktop="The terminal" compact="Trace sources" arrow={false} />
            <a href="#plugin">The plugin</a>
          </div>
          <div className={kit.footCol}>
            <p className={kit.footH} data-grid-label>Project</p>
            <a href="https://github.com/dark-sorceror/Lumen" target="_blank" rel="noopener">
              GitHub
              <Icon name="arrow" small />
            </a>
            <a href="https://github.com/dark-sorceror/Lumen/issues" target="_blank" rel="noopener">
              Report a problem
              <Icon name="arrow" small />
            </a>
            <a href="/llms.txt">For agents: llms.txt</a>
          </div>
        </nav>
      </div>
      <div ref={giant} className={lit ? `${kit.footGiant} ${kit.lit}` : kit.footGiant} data-footer-mark data-revealed={lit} aria-hidden="true">
        <span>illumen</span>
      </div>
      <div className={`${kit.wrap} ${kit.footBase}`} data-footer-base>
        <span>© 2026 illumen</span>
        <a href="#top" className={kit.footUp}>
          Back to top
          <Icon name="up" small />
        </a>
      </div>
    </footer>
  );
}
