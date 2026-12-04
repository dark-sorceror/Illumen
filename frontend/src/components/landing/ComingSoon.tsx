import IllumenMark from "@/components/IllumenMark";
import styles from "./ComingSoon.module.css";

export function LitMark({ size, glintClassName = "" }: { size: number; glintClassName?: string }) {
  return (
    <span className={styles.mark} style={{ width: size, height: size }}>
      <IllumenMark size={size} />
      <span className={`${styles.glint} ${glintClassName}`} aria-hidden="true" />
    </span>
  );
}

/** A quiet text-only launch status, with no navigation or action. */
export function ComingSoonPill() {
  return (
    <span className={styles.pill}>
      Coming soon
    </span>
  );
}
