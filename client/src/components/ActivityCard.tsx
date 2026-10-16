import { useEffect, useRef, useState } from "react";
import type { Activity } from "../types/Activity";
import styles from "./ActivityCard.module.css";
import { formatTimeRange } from "../utils/TimeFormatter";
import ActivityNote from "./ActivityNote";

function format_date(iso: string): string {
    const [y, m, d] = iso.split("-").map(Number);
    return new Date(y, m - 1, d).toLocaleDateString("en-US", {
        month: "short", day: "numeric", year: "numeric",
    });
}

interface Props {
  activity: Activity;
  on_edit?: (id: number) => void;
  on_delete?: (id: number) => void;
}

export default function ActivityCard({ activity, on_edit, on_delete}: Props) {
  const [menu_open, set_menu_open] = useState(false);

  const wrapper_ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!menu_open) return;

    const handle_click = (e: MouseEvent) => {
      if (wrapper_ref.current && !wrapper_ref.current.contains(e.target as Node)) {
        set_menu_open(false);
      }
    };

    document.addEventListener("mousedown", handle_click);
    return () => document.removeEventListener("mousedown", handle_click);
  }, [menu_open]);

  return (
    <div className={styles.activity_card}>
      <div>
        <h3>{activity.title}</h3>
        {activity.has_conflict && (
            <span className={styles.conflict_badge}>⚠ Overlaps another activity</span>
        )}
        <p>@{activity.location}</p>
        <p>{format_date(activity.date)} · {formatTimeRange(activity.start_time, activity.end_time)}</p>
        <ActivityNote trip_id={activity.trip_id} activity_id={activity.id} initial_note={activity.note} />
      </div>
      {(on_edit || on_delete) && (
        <div className={styles.menu_wrapper} ref={wrapper_ref}>
          <button className={styles.menu_button} aria-label="Activity options"
              onClick={() => set_menu_open(o => !o)}>☰</button>
          {menu_open && (
            <ul className={styles.menu}>
              {on_edit && (
                <li><button className={styles.menu_item}
                    onClick={() => {
                        on_edit(activity.id)
                        set_menu_open(false);
                    }
                }>Edit</button></li>
              )}
              {on_delete && (
                <li><button className={styles.menu_item + " " + styles.menu_item_danger}
                    onClick={() => {
                        on_delete(activity.id)
                        set_menu_open(false);
                    }
                }>Delete</button></li>
              )}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}