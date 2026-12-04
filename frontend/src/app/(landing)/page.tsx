"use client";

import { useCallback, useRef, useState } from "react";
import AppDrawing, {
  type AppDrawingHandle,
  type AppTry,
  AppTryRow,
} from "@/components/landing/AppDrawing";
import Close from "@/components/landing/Close";
import DotField from "@/components/landing/DotField";
import Footer from "@/components/landing/Footer";
import Hero, { type HeroView } from "@/components/landing/Hero";
import ItLearns from "@/components/landing/ItLearns";
import Nav from "@/components/landing/Nav";
import Stance from "@/components/landing/Stance";
import StorySection from "@/components/landing/StorySection";
import WaysIn from "@/components/landing/WaysInSection";
import WhereItGoes from "@/components/landing/WhereItGoes";
import { AppIcon } from "@/components/landing/AppParts";
import TerminalDrawing, {
  type TerminalDrawingHandle,
  TerminalTryRow,
} from "@/components/landing/TerminalDrawing";
import { ToastProvider } from "@/components/landing/Toast";
import { useGlideLinks } from "@/components/landing/useGlideLinks";
import { FORWARD_SCRIPT } from "@/lib/landing";
import styles from "./page.module.css";
import lookStyles from "@/components/landing/GridLook.module.css";

// The landing page at /: what illumen is, the window it draws, and the ways
// in. It opens no socket; nothing here imports the chat app. Until the app
// and the plugin are out, every way into them says "Coming soon".

const DEMOS = {
  app: { title: "illumen", skip: "Skip to the end", replay: "Play it again" },
  plugin: { title: "invoice-service — claude", skip: "Skip to the end of the session", replay: "Replay the session" },
};

export default function Landing() {
  const [view, setView] = useState<HeroView>("app");
  const app = useRef<AppDrawingHandle>(null);
  // The try row's button that's pressed: the one whose layer is open.
  const [tried, setTried] = useState<AppTry | null>(null);
  // Whether the app drawing is still playing: its window-bar button skips, then replays.
  const [playing, setPlaying] = useState(false);
  // The same for the terminal, in the plugin view.
  const term = useRef<TerminalDrawingHandle>(null);
  const [termPlaying, setTermPlaying] = useState(false);
  const demo = view === "app" ? app : term;
  const demoPlaying = view === "app" ? playing : termPlaying;

  const showView = useCallback((next: HeroView, focus = false) => {
    setView(next);
    if (focus)
      requestAnimationFrame(() =>
        document.getElementById(`tab-${next}`)?.focus(),
      );
  }, []);
  useGlideLinks("header", showView);

  return (
    <div className={`${styles.page} ${lookStyles.grid}`} data-scroller>
      {/* First, before anything is drawn: an old /#c=<id> goes on to /chat/. */}
      <script dangerouslySetInnerHTML={{ __html: FORWARD_SCRIPT }} />
      <ToastProvider>
        <Nav />
        <main id="top">
          <div className={styles.heroIntro}>
            <DotField shape="orbit" />
            <Hero
              view={view}
              onView={showView}
              title={DEMOS[view].title}
              window={
                <>
                  <AppDrawing
                    ref={app}
                    hidden={view !== "app"}
                    onLayerClose={() => setTried(null)}
                    onPlayingChange={setPlaying}
                  />
                  <TerminalDrawing
                    ref={term}
                    hidden={view !== "plugin"}
                    onPlayingChange={setTermPlaying}
                  />
                </>
              }
              replay={
                <button
                  type="button"
                  aria-label={DEMOS[view][demoPlaying ? "skip" : "replay"]}
                  onClick={() => demoPlaying ? demo.current?.skip() : demo.current?.replay()}
                >
                  <AppIcon name={demoPlaying ? "right" : "undo"} small />
                  <span>{demoPlaying ? "Skip" : "Replay"}</span>
                </button>
              }
              tryRow={
                view === "app" ? (
                  <AppTryRow app={app} pressed={tried} onPress={setTried} />
                ) : (
                  <TerminalTryRow term={term} />
                )
              }
            />
            <Stance />
          </div>
          <div className={styles.bandGrid} data-grid-story>
            <StorySection />
          </div>
          <ItLearns />
          <WhereItGoes />
          <WaysIn />
          <div className={styles.bandGlow}>
            <Close />
          </div>
        </main>
        <Footer />
      </ToastProvider>
    </div>
  );
}
