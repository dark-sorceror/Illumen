import kit from "@/app/(landing)/page.module.css";
import { Icon } from "./Icons";

/** On phones, lead into the real product explanations rather than a tiny demo. */
export default function PreviewLink({ className = "", view, desktop, compact, compactHref, arrow = true }: {
  className?: string;
  view: "app" | "plugin";
  desktop: string;
  compact: string;
  compactHref?: "#how-it-works" | "#where-it-goes";
  arrow?: boolean;
}) {
  return <>
    <a className={`${className} ${kit.demoOnly}`} href="#win" data-show={view}>
      {desktop}{arrow && <Icon name="arrow" small />}
    </a>
    <a className={`${className} ${kit.compactOnly}`} href={compactHref ?? (view === "plugin" ? "#where-it-goes" : "#how-it-works")}>
      {compact}{arrow && <Icon name="arrow" small />}
    </a>
  </>;
}
