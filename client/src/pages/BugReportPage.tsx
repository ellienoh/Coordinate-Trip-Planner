import { useState } from "react";
import { API_BASE } from "@/config";
import styles from "./BugReportPage.module.css";

const MAX_TITLE_LENGTH = 150;
const MAX_DESCRIPTION_LENGTH = 5000;

export default function BugReportPage() {
    const [title, set_title] = useState("");
    const [description, set_description] = useState("");
    const [submitting, set_submitting] = useState(false);
    const [error, set_error] = useState("");
    const [submitted, set_submitted] = useState(false);

    async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
        e.preventDefault();
        const trimmed_title = title.trim();
        const trimmed_description = description.trim();

        if (!trimmed_title) {
            set_error("Please enter a title.");
            return;
        }
        if (!trimmed_description) {
            set_error("Please enter a description.");
            return;
        }

        set_submitting(true);
        set_error("");

        try {
            const res = await fetch(`${API_BASE}/api/bug-reports`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                credentials: "include",
                body: JSON.stringify({ title: trimmed_title, description: trimmed_description }),
            });
            const data = await res.json();
            if (!res.ok) {
                set_error(data.error || "Submission failed. Please try again.");
                return;
            }
            set_submitted(true);
            set_title("");
            set_description("");
        } catch {
            set_error("An error occurred. Please try again.");
        } finally {
            set_submitting(false);
        }
    }

    if (submitted) {
        return (
            <div className={styles.page}>
                <h1>Report a Bug</h1>
                <div className={styles.success}>
                    <p>Your report has been submitted. Thank you for the feedback!</p>
                    <button
                        type="button"
                        onClick={() => set_submitted(false)}
                    >
                        Submit Another Report
                    </button>
                </div>
            </div>
        );
    }

    return (
        <div className={styles.page}>
            <h1>Report a Bug</h1>
            <p>Describe the issue you encountered and we'll look into it.</p>

            <form onSubmit={handleSubmit} className={styles.form}>
                <label htmlFor="title">Title</label>
                <input
                    id="title"
                    type="text"
                    className={styles.input}
                    value={title}
                    onChange={e => set_title(e.target.value)}
                    maxLength={MAX_TITLE_LENGTH}
                    placeholder="Brief summary of the issue"
                    disabled={submitting}
                />
                <p className={styles.counter}>
                    {title.length} / {MAX_TITLE_LENGTH}
                </p>

                <label htmlFor="description">Description</label>
                <textarea
                    id="description"
                    className={styles.textarea}
                    value={description}
                    onChange={e => set_description(e.target.value)}
                    maxLength={MAX_DESCRIPTION_LENGTH}
                    rows={8}
                    placeholder="Describe the bug in detail, including steps to reproduce it..."
                    disabled={submitting}
                />
                <p className={styles.counter}>
                    {description.length} / {MAX_DESCRIPTION_LENGTH}
                </p>

                {error && <p className={styles.error}>{error}</p>}

                <button type="submit" disabled={submitting}>
                    {submitting ? "Submitting..." : "Submit Report"}
                </button>
            </form>
        </div>
    );
}
