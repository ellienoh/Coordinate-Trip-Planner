import { useEffect, useState } from "react";
import { API_BASE } from "@/config";
import styles from "./AdminDashboardPage.module.css";

interface BugReport {
    id: number;
    title: string;
    description: string;
    submitted_by: string;
    created_at: string;
}

export default function AdminDashboardPage() {
    const [reports, set_reports] = useState<BugReport[]>([]);
    const [loading, set_loading] = useState(true);
    const [error, set_error] = useState<string | null>(null);
    const [deleting_id, set_deleting_id] = useState<number | null>(null);
    const [delete_errors, set_delete_errors] = useState<Record<number, string>>({});

    useEffect(() => {
        async function loadReports() {
            try {
                const res = await fetch(`${API_BASE}/api/bug-reports`, {
                    credentials: "include",
                });
                const data = await res.json();
                if (res.status === 401) {
                    set_error("You must be logged in to view this page.");
                    return;
                }
                if (res.status === 403) {
                    set_error("You do not have permission to view this page.");
                    return;
                }
                if (!res.ok) {
                    set_error(data.error || "Failed to load bug reports.");
                    return;
                }
                set_reports(data.reports);
            } catch {
                set_error("An error occurred. Please try again.");
            } finally {
                set_loading(false);
            }
        }
        loadReports();
    }, []);

    async function handleDelete(id: number) {
        if (!window.confirm("Permanently delete this bug report?")) return;
        if (deleting_id !== null) return;

        set_deleting_id(id);
        set_delete_errors(prev => {
            const next = { ...prev };
            delete next[id];
            return next;
        });

        try {
            const res = await fetch(`${API_BASE}/api/bug-reports/${id}`, {
                method: "DELETE",
                credentials: "include",
            });
            if (!res.ok) {
                const data = await res.json().catch(() => ({}));
                set_delete_errors(prev => ({
                    ...prev,
                    [id]: (data as { error?: string }).error || "Failed to delete report.",
                }));
                return;
            }
            set_reports(prev => prev.filter(r => r.id !== id));
        } catch {
            set_delete_errors(prev => ({
                ...prev,
                [id]: "An error occurred. Please try again.",
            }));
        } finally {
            set_deleting_id(null);
        }
    }

    function formatDate(iso: string): string {
        return new Date(iso).toLocaleString(undefined, {
            year: "numeric",
            month: "short",
            day: "numeric",
            hour: "2-digit",
            minute: "2-digit",
        });
    }

    return (
        <div className={styles.page}>
            <h1>Admin Dashboard</h1>

            <section>
                <h2>Bug Reports</h2>

                {loading && <p className={styles.status}>Loading...</p>}

                {!loading && error && (
                    <p className={styles.error}>{error}</p>
                )}

                {!loading && !error && reports.length === 0 && (
                    <p className={styles.status}>No bug reports have been submitted yet.</p>
                )}

                {!loading && !error && reports.length > 0 && (
                    <ul className={styles.report_list}>
                        {reports.map(report => (
                            <li key={report.id} className={styles.report_card}>
                                <div className={styles.report_header}>
                                    <h3 className={styles.report_title}>{report.title}</h3>
                                    <span className={styles.report_meta}>
                                        {report.submitted_by} &middot; {formatDate(report.created_at)}
                                    </span>
                                    <button
                                        className={styles.delete_btn}
                                        onClick={() => handleDelete(report.id)}
                                        disabled={deleting_id !== null}
                                        aria-label="Delete report"
                                    >
                                        {deleting_id === report.id ? "Deleting…" : "Delete"}
                                    </button>
                                </div>
                                <p className={styles.report_description}>{report.description}</p>
                                {delete_errors[report.id] && (
                                    <p className={styles.report_error}>{delete_errors[report.id]}</p>
                                )}
                            </li>
                        ))}
                    </ul>
                )}
            </section>
        </div>
    );
}
