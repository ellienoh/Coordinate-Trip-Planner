import { useState } from "react";
import { API_BASE } from "../config";
import styles from "./DeleteAccountModal.module.css";
import PasswordInput from "./PasswordInput";

type Props = {
    on_cancel: () => void;
};

export default function DeleteAccountModal({ on_cancel }: Props) {
    const [password, set_password] = useState("");
    const [error, set_error] = useState("");
    const [submitting, set_submitting] = useState(false);

    async function handleDelete(e: React.FormEvent<HTMLFormElement>) {
        e.preventDefault();
        if (!password) {
            set_error("Please enter your password to confirm.");
            return;
        }

        set_submitting(true);
        set_error("");

        try {
            const res = await fetch(`${API_BASE}/api/profile`, {
                method: "DELETE",
                headers: { "Content-Type": "application/json" },
                credentials: "include",
                body: JSON.stringify({ password }),
            });
            const data = await res.json();
            if (!res.ok) {
                set_error(data.error || "Couldn't delete your account.");
                return;
            }
            // Full page load so no old user info stays in memory
            window.location.assign("/login?deleted=1");
        } catch {
            set_error("An error occurred. Please try again.");
        } finally {
            set_submitting(false);
        }
    }

    return (
        <div className={styles.backdrop} role="presentation">
            <form
                className={styles.modal}
                onSubmit={handleDelete}
                role="dialog"
                aria-modal="true"
                aria-labelledby="delete-title"
            >
                <h2 id="delete-title">Delete your account?</h2>
                <p>
                    This permanently deletes your profile, trips, activities, wish
                    list, organizations, invitations and friend requests. It cannot
                    be undone.
                </p>

                <label htmlFor="delete-password">Enter your password to confirm</label>
                <PasswordInput
                    id="delete-password"
                    autoComplete="current-password"
                    value={password}
                    onChange={(e) => set_password(e.target.value)}
                    disabled={submitting}
                    autoFocus
                />

                <p className={styles.error}>{error}</p>

                <div className={styles.buttons}>
                    <button type="button" onClick={on_cancel} disabled={submitting}>
                        Cancel
                    </button>
                    <button type="submit" className={styles.danger} disabled={submitting}>
                        {submitting ? "Deleting..." : "Delete my account"}
                    </button>
                </div>
            </form>
        </div>
    );
}