import { useState } from "react";
import styles from "./ActivityNote.module.css";

interface Props {
    trip_id: number;
    activity_id: number;
    initial_note?: string | null;
}

export default function ActivityNote({ trip_id, activity_id, initial_note }: Props) {
    const [open, set_open] = useState(false);
    const [saved_note, set_saved_note] = useState(initial_note ?? "");
    const [draft, set_draft] = useState(initial_note ?? "");
    const [saving, set_saving] = useState(false);
    const [error, set_error] = useState("");

    const changed = draft !== saved_note;

    async function save() {
        set_saving(true);
        set_error("");
        try {
            // add with PATCH method to update the note for the activity
            set_saved_note(draft.trim());
            set_draft(draft.trim());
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

            {open && (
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