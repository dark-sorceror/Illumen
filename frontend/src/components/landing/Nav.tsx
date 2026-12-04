import kit from "@/app/(landing)/page.module.css";
import IllumenMark from "@/components/IllumenMark";
import Wordmark from "@/components/Wordmark";
import { ComingSoonPill } from "./ComingSoon";

/** The sticky top bar follows the product story, with a quiet launch status. */
export default function Nav() {
  return (
    <header className={kit.nav}>
      <div className={`${kit.wrap} ${kit.navIn}`}>
        <a className={kit.brand} href="#top">
          <IllumenMark size={24} />
          <Wordmark className={kit.brandWord} />
        </a>
        <nav className={kit.links} aria-label="Sections">
          <a href="#how-it-works">How it works</a>
          <a href="#it-learns">Personalization</a>
          <a href="#where-it-goes">Context sources</a>
          <a href="#ways-in">Integrations</a>
        </nav>
        <div className={kit.navAct}>
          <ComingSoonPill />
        </div>
      </div>
    </header>
  );
}
