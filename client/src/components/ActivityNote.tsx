import { useState } from "react";
import styles from "./ActivityNote.module.css";
import { API_BASE } from "../config";

interface Props {
    trip_id: number;
    activity_id: number;
    initial_note?: string | null;
    can_edit: boolean;
}

export default function ActivityNote({ trip_id, activity_id, initial_note, can_edit }: Props) {
    const [open, set_open] = useState(false);
    const [saved_note, set_saved_note] = useState(initial_note ?? "");
    const [draft, set_draft] = useState(initial_note ?? "");
    const [saving, set_saving] = useState(false);
    const [error, set_error] = useState("");

    const changed = draft !== saved_note;

    if (!can_edit && !saved_note) return null;

    async function save() {
        set_saving(true);
        set_error("");
        try {
            const res = await fetch(`${API_BASE}/api/trips/${trip_id}/activities/${activity_id}/note`, {
                method: "PATCH",
                headers: { "Content-Type": "application/json" },
                credentials: "include",
                body: JSON.stringify({
                    note: draft.trim() || null,
                }),
            });

            const data = await res.json();
            if (!res.ok) throw new Error(data.error || "Couldn't save your note.");

            set_saved_note(draft.trim());
            set_draft(draft.trim());
        } catch (err) {
            set_error(err instanceof Error ? err.message : "Something went wrong.");
        } finally {
            set_saving(false);
        }
    }

    async function remove() {
        if (!window.confirm("Remove this note?")) return;
        set_saving(true);
        set_error("");
        try {
            const res = await fetch(`${API_BASE}/api/trips/${trip_id}/activities/${activity_id}/note`, {
                method: "PATCH",
                headers: { "Content-Type": "application/json" },
                credentials: "include",
                body: JSON.stringify({ note: null }),
            });

            const data = await res.json();
            if (!res.ok) throw new Error(data.error || "Couldn't remove your note.");

            set_saved_note("");
            set_draft("");
        } catch (err) {
            set_error(err instanceof Error ? err.message : "Something went wrong.");
        } finally {
            set_saving(false);
        }
    }

    return (
        <div className={styles.note}>
            <button className={styles.toggle} onClick={() => set_open(o => !o)}>
                {open ? "▾ Hide note" : saved_note ? "▸ Note" : "▸ Add note"}
            </button>

            {open && !can_edit && (
                <div className={styles.body}>
                    <p>{saved_note}</p>
                </div>
            )}

            {open && can_edit && (
                <div className={styles.body}>
                    <textarea
                        className={styles.textarea}
                        value={draft}
                        onChange={e => set_draft(e.target.value)}
                        placeholder="Add a note…"
                        rows={3}
                    />
                    {error && <p className="error">{error}</p>}
                    <div className={styles.actions}>
                        {saved_note && (
                            <button onClick={remove} disabled={saving}>
                                Remove note
                            </button>
                        )}
                        <button onClick={() => set_draft(saved_note)} disabled={!changed || saving}>
                            Cancel
                        </button>
                        <button onClick={save} disabled={!changed || saving}>
                            {saving ? "Saving…" : "Save"}
                        </button>
                    </div>
                </div>
            )}
        </div>
    );
}