import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router";
import { API_BASE } from "@/config";
import styles from "./OrgDetailsPage.module.css";

type Announcement = {
    id: number;
    title: string;
    message: string;
    created_at: string;
    updated_at: string | null;
    author: { id: number; username: string; display_name: string } | null;
};

type OrgTrip = {
    id: number;
    title: string;
    start_date: string;
    end_date: string;
};

type AnnouncementForm = { title: string; message: string };

const empty_form: AnnouncementForm = { title: "", message: "" };

export default function OrgDetailsPage() {
    const navigate = useNavigate();
    const { org_id } = useParams();
    const [announcements, set_announcements] = useState<Announcement[]>([]);
    const [can_manage, set_can_manage] = useState(false);
    const [trips, set_trips] = useState<OrgTrip[]>([]);
    const [form, set_form] = useState<AnnouncementForm>(empty_form);
    const [editing_id, set_editing_id] = useState<number | null>(null);
    const [saving, set_saving] = useState(false);
    const [loading, set_loading] = useState(true);
    const [error, set_error] = useState<string | null>(null);

    async function load_announcements() {
        const response = await fetch(`${API_BASE}/api/orgs/${org_id}/announcements`, {
            credentials: "include",
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Could not load announcements.");
        set_announcements(data.announcements);
        set_can_manage(data.can_manage);
    }

    async function load_trips() {
        const response = await fetch(`${API_BASE}/api/orgs/${org_id}/trips`, {
            credentials: "include",
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Could not load trips.");
        // Upcoming means the trip has not ended yet. Archived trips are not in data.current.
        const today = new Date().toLocaleDateString("en-CA");
        set_trips(data.current.filter((trip: OrgTrip) => trip.end_date >= today));
    }

    useEffect(() => {
        async function load_page() {
            set_loading(true);
            set_error(null);
            try {
                await Promise.all([load_announcements(), load_trips()]);
            } catch (err) {
                set_error(err instanceof Error ? err.message : "Could not load organization.");
            }
            set_loading(false);
        }
        load_page();
    }, [org_id]);

    function begin_edit(announcement: Announcement) {
        set_editing_id(announcement.id);
        set_form({ title: announcement.title, message: announcement.message });
    }

    function cancel_edit() {
        set_editing_id(null);
        set_form(empty_form);
    }

    async function save_announcement(event: React.FormEvent<HTMLFormElement>) {
        event.preventDefault();
        set_saving(true);
        set_error(null);
        try {
            const response = await fetch(
                editing_id
                    ? `${API_BASE}/api/orgs/${org_id}/announcements/${editing_id}`
                    : `${API_BASE}/api/orgs/${org_id}/announcements`,
                {
                    method: editing_id ? "PATCH" : "POST",
                    headers: { "Content-Type": "application/json" },
                    credentials: "include",
                    body: JSON.stringify(form),
                },
            );
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || "Could not save announcement.");
            cancel_edit();
            await load_announcements();
        } catch (err) {
            set_error(err instanceof Error ? err.message : "Could not save announcement.");
        }
        set_saving(false);
    }

    async function delete_announcement(announcement: Announcement) {
        if (!window.confirm(`Delete the announcement "${announcement.title}"?`)) return;
        set_error(null);
        try {
            const response = await fetch(
                `${API_BASE}/api/orgs/${org_id}/announcements/${announcement.id}`,
                { method: "DELETE", credentials: "include" },
            );
            if (!response.ok) {
                const data = await response.json();
                throw new Error(data.error || "Could not delete announcement.");
            }
            if (editing_id === announcement.id) cancel_edit();
            await load_announcements();
        } catch (err) {
            set_error(err instanceof Error ? err.message : "Could not delete announcement.");
        }
    }

    return (
        <main>
            {error && <p className="error">{error}</p>}
            {loading && <p>Loading...</p>}

            <section className={styles.section}>
                <h2>Announcements</h2>
                {can_manage && (
                    <form className={styles.form} onSubmit={save_announcement}>
                        <h3>{editing_id ? "Edit announcement" : "Post an announcement"}</h3>
                        <input
                            required
                            maxLength={200}
                            placeholder="Title"
                            aria-label="Announcement title"
                            value={form.title}
                            onChange={e => set_form({ ...form, title: e.target.value })}
                        />
                        <textarea
                            required
                            maxLength={2000}
                            rows={4}
                            placeholder="Message"
                            aria-label="Announcement message"
                            value={form.message}
                            onChange={e => set_form({ ...form, message: e.target.value })}
                        />
                        <div className={styles.form_actions}>
                            <button className={styles.primary_button} disabled={saving} type="submit">
                                {saving ? "Saving..." : editing_id ? "Save changes" : "Post"}
                            </button>
                            {editing_id && (
                                <button className={styles.secondary_button} type="button" onClick={cancel_edit}>
                                    Cancel
                                </button>
                            )}
                        </div>
                    </form>
                )}
                {!loading && announcements.length === 0 && <p>No announcements yet.</p>}
                {announcements.map(announcement => (
                    <article className={styles.card} key={announcement.id}>
                        <h3 className={styles.card_title}>{announcement.title}</h3>
                        <p className={styles.meta}>
                            Posted by {announcement.author ? announcement.author.display_name : "a former member"} on{" "}
                            {new Date(announcement.created_at).toLocaleString()}
                            {announcement.updated_at && " (edited)"}
                        </p>
                        <p className={styles.message}>{announcement.message}</p>
                        {can_manage && (
                            <div className={styles.card_actions}>
                                <button className={styles.secondary_button} onClick={() => begin_edit(announcement)}>
                                    Edit
                                </button>
                                <button className={styles.danger_button} onClick={() => delete_announcement(announcement)}>
                                    Delete
                                </button>
                            </div>
                        )}
                    </article>
                ))}
            </section>

            <section className={styles.section}>
                <h2>Upcoming trips</h2>
                {!loading && trips.length === 0 && <p>No upcoming trips.</p>}
                {trips.map(trip => (
                    <article className={styles.card} key={trip.id}>
                        <h3 className={styles.card_title}>{trip.title}</h3>
                        <p className={styles.meta}>
                            {trip.start_date} to {trip.end_date}
                        </p>
                        <button
                            className={styles.primary_button}
                            onClick={() => navigate(`/trips/${trip.id}`, {
                                state: { back_to: `/orgs/${org_id}` },
                            })}
                        >
                            View details and itinerary
                        </button>
                    </article>
                ))}
            </section>
        </main>
    );
}