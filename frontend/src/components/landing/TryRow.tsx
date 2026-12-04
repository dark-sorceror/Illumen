"use client";

import { type ReactNode, useState } from "react";
import styles from "./Hero.module.css";

/** The row of ways into the drawing under the window, for either view: `lead`
 * heads it, and its buttons are the drawing's own. Its styles are the hero's,
 * which owns the slot under the window. */
export default function TryRow({
  id,
  label,
  lead,
  children,
  more,
}: {
  id: string;
  label: string;
  lead: string;
  children: ReactNode;
  more?: ReactNode;
}) {
  const [expanded, setExpanded] = useState(false);
  return (
    <div className={styles.try} id={id} role="group" aria-label={label}>
      <div className={styles.tryActions}>
        {children}
        {more && (
          <button type="button" className={styles.tryMore} aria-expanded={expanded} aria-controls={`${id}-more`} onClick={() => setExpanded(value => !value)}>
            More actions <span aria-hidden="true">{expanded ? "−" : "+"}</span>
          </button>
        )}
      </div>
      {more && <div className={styles.tryMenu} id={`${id}-more`} hidden={!expanded}>{more}</div>}
      <span className={styles.tryLbl}><span className={styles.tryLead}>{lead} · </span>No live requests</span>
    </div>
  );
}
