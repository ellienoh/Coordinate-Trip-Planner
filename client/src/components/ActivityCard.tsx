import { useEffect, useRef, useState, type ReactNode } from "react";
import type { Activity } from "../types/Activity";
import styles from "./ActivityCard.module.css";
import { formatDate, formatTimeRange } from "../utils/TimeFormatter";
import ActivityNote from "./ActivityNote";

interface Props {
  activity: Activity;
  on_edit?: (id: number) => void;
  on_delete?: (id: number) => void;
  drag_handle?: ReactNode;
  show_date?: boolean;
  can_edit: boolean;
}

export default function ActivityCard({
  activity,
  on_edit,
  on_delete,
  drag_handle,
  show_date = true,
  can_edit,
}: Props) {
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

  const has_time = activity.start_time || activity.end_time;
  const when = [
    show_date ? formatDate(activity.date) : "",
    has_time ? formatTimeRange(activity.start_time, activity.end_time) : "",
  ].filter(Boolean).join(" · ");

  return (
    <div className={styles.activity_card}>
      {drag_handle}
      <div className={styles.content}>
        <div className={styles.header}>
          <h3 className={styles.title}>{activity.title}</h3>
          {activity.has_conflict && <span className={styles.conflict_badge}>⚠ Overlap</span>}
          {(on_edit || on_delete) && (
            <div className={styles.menu_wrapper} ref={wrapper_ref}>
              <button className={styles.menu_button} aria-label="Activity options"
                onClick={() => set_menu_open(o => !o)}>⋯</button>
              {menu_open && (
                <ul className={styles.menu}>
                  {on_edit && (
                    <li><button className={styles.menu_item}
                      onClick={() => { on_edit(activity.id); set_menu_open(false); }}>Edit</button></li>
                  )}
                  {on_delete && (
                    <li><button className={`${styles.menu_item} ${styles.menu_item_danger}`}
                      onClick={() => { on_delete(activity.id); set_menu_open(false); }}>Delete</button></li>
                  )}
                </ul>
              )}
            </div>
          )}
        </div>

        <p className={styles.meta}>
          <span>{activity.location}</span>
          {when && <span>{when}</span>}
        </p>

        <ActivityNote
          trip_id={activity.trip_id}
          activity_id={activity.id}
          initial_note={activity.note}
          can_edit={can_edit}
        />
      </div>
    </div>
  );
}