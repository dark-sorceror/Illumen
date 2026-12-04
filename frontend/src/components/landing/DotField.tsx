"use client";

import { useRef } from "react";
import { useInView } from "./useInView";
import { useDocumentVisible } from "./useDocumentVisible";
import styles from "./DotField.module.css";

type Shape = "orbit" | "wave" | "aperture" | "diagonal" | "crossing" | "launch" | "leaves";

/** Full-width, grid-aligned texture with irregular clusters and sparse strays. */
export default function DotField({ shape }: { shape: Shape }) {
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref);
  const visible = useDocumentVisible();
  return (
    <div ref={ref} className={`${styles.field} ${styles[shape]}`} data-dot-field={shape} data-playing={inView && visible} aria-hidden="true">
      <i className={styles.clusters}><i className={styles.sweep} /></i>
      <i className={styles.strays}><i className={styles.sweep} /></i>
    </div>
  );
}
