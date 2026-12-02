import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router";
import { API_BASE } from "@/config";
import styles from "./OrgTripsPage.module.css";

type Attendee = {
    id: number;
    username: string;
    display_name: string;
    role: string;
};

type OrganizationTrip = {
    id: number;
    title: string;
    start_date: string;
    end_date: string;
    is_archived: boolean;
    is_restricted: boolean;
    can_manage: boolean;
    attendees: Attendee[];
    is_attending: boolean;
    is_host: boolean;
};

type AccessMember = {
    id: number;
    username: string;
    display_name: string;
    role: string;
    has_access: boolean;
};

type TripForm = {
    title: string;
    start_date: string;
    end_date: string;
};

const empty_form: TripForm = { title: "", start_date: "", end_date: "" };

export default function OrgTripsPage() {
    const navigate = useNavigate();
    const { org_id } = useParams();
    const [current, set_current] = useState<OrganizationTrip[]>([]);
    const [archived, set_archived] = useState<OrganizationTrip[]>([]);
    const [can_manage, set_can_manage] = useState(false);
    const [show_archived, set_show_archived] = useState(false);
    const [form, set_form] = useState<TripForm>(empty_form);
    const [editing_id, set_editing_id] = useState<number | null>(null);
    const [show_form, set_show_form] = useState(false);
    const [loading, set_loading] = useState(true);
    const [saving, set_saving] = useState(false);
    const [error, set_error] = useState<string | null>(null);
    const [access_trip_id, set_access_trip_id] = useState<number | null>(null);
    const [access_members, set_access_members] = useState<AccessMember[]>([]);

    async function load_trips() {
        set_loading(true);
        set_error(null);
        try {
            const response = await fetch(`${API_BASE}/api/orgs/${org_id}/trips`, {
                credentials: "include",
            });
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || "Could not load trips.");
            set_current(data.current);
            set_archived(data.archived);
            set_can_manage(data.can_manage);
        } catch (err) {
            set_error(err instanceof Error ? err.message : "Could not load trips.");
        }
        set_loading(false);
    }

    useEffect(() => {
        load_trips();
    }, [org_id]);

    function begin_edit(trip: OrganizationTrip) {
        set_editing_id(trip.id);
        set_form({
            title: trip.title,
            start_date: trip.start_date,
            end_date: trip.end_date,
        });
        set_show_form(true);
    }

    async function save_trip(event: React.FormEvent<HTMLFormElement>) {
        event.preventDefault();
        set_saving(true);
        set_error(null);
        try {
            const response = await fetch(
                editing_id
                    ? `${API_BASE}/api/orgs/${org_id}/trips/${editing_id}`
                    : `${API_BASE}/api/orgs/${org_id}/trips`,
                {
                    method: editing_id ? "PATCH" : "POST",
                    headers: { "Content-Type": "application/json" },
                    credentials: "include",
                    body: JSON.stringify(form),
                },
            );
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || "Could not save trip.");
            set_show_form(false);
            set_editing_id(null);
            set_form(empty_form);
            await load_trips();
        } catch (err) {
            set_error(err instanceof Error ? err.message : "Could not save trip.");
        } finally {
            set_saving(false);
        }
    }

    async function change_attendance(trip: OrganizationTrip, action: "join" | "leave") {
        set_error(null);
        const response = await fetch(
            `${API_BASE}/api/orgs/${org_id}/trips/${trip.id}/${action}`,
            { method: "POST", credentials: "include" },
        );
        if (!response.ok) {
            const data = await response.json();
            set_error(data.error || `Could not ${action} trip.`);
            return;
        }
        await load_trips();
    }

    async function open_access(trip: OrganizationTrip) {
        if (access_trip_id === trip.id) {
            set_access_trip_id(null);
            return;
        }
        set_error(null);
        const response = await fetch(
            `${API_BASE}/api/orgs/${org_id}/trips/${trip.id}/access`,
            { credentials: "include" },
        );
        const data = await response.json();
        if (!response.ok) {
            set_error(data.error || "Could not load access.");
            return;
        }
        set_access_members(data.members);
        set_access_trip_id(trip.id);
    }

    async function change_access(request: Promise<Response>) {
        set_error(null);
        const response = await request;
        const data = await response.json();
        if (!response.ok) {
            set_error(data.error || "Could not change access.");
            return;
        }
        set_access_members(data.members);
        await load_trips();
    }

    function toggle_restricted(trip: OrganizationTrip) {
        return change_access(
            fetch(`${API_BASE}/api/orgs/${org_id}/trips/${trip.id}/access`, {
                method: "PUT",
                headers: { "Content-Type": "application/json" },
                credentials: "include",
                body: JSON.stringify({ is_restricted: !trip.is_restricted }),
            }),
        );
    }

    function set_member_access(trip: OrganizationTrip, member: AccessMember) {
        return change_access(
            fetch(`${API_BASE}/api/orgs/${org_id}/trips/${trip.id}/access/${member.id}`, {
                method: member.has_access ? "DELETE" : "POST",
                credentials: "include",
            }),
        );
    }

    async function archive_trip(trip: OrganizationTrip) {
        const action = trip.is_archived ? "restore" : "archive";
        if (!window.confirm(`${action[0].toUpperCase()}${action.slice(1)} this trip?`)) return;
        const response = await fetch(
            `${API_BASE}/api/orgs/${org_id}/trips/${trip.id}/archive`,
            { method: "POST", credentials: "include" },
        );
        if (!response.ok) {
            const data = await response.json();
            set_error(data.error || `Could not ${action} trip.`);
            return;
        }
        await load_trips();
    }

    async function delete_trip(trip: OrganizationTrip) {
        if (!window.confirm(`Delete "${trip.title}" and its itinerary permanently?`)) return;
        const response = await fetch(`${API_BASE}/api/orgs/${org_id}/trips/${trip.id}`, {
            method: "DELETE",
            credentials: "include",
        });
        if (!response.ok) {
            const data = await response.json();
            set_error(data.error || "Could not delete trip.");
            return;
        }
        await load_trips();
    }

    const trips = show_archived ? archived : current;

    return (
        <main>
            <div className={styles.actions}>
                {can_manage && (
                    <button 
                        className={styles.create_button}
                        onClick={() => { set_editing_id(null); set_form(empty_form); set_show_form(true); }}
                    >
                        Create Official Trip
                    </button>
                )}
                <button 
                    onClick={() => set_show_archived(value => !value)}
                    className={styles.toggle_button}
                >
                    {show_archived ? "View Current Trips" : "View Archived Trips"}
                </button>
            </div>
            {error && <p className="error">{error}</p>}
            {show_form && can_manage && (
                <div>
                    <form className={styles.trip_form} onSubmit={save_trip}>
                        <h3>{editing_id ? "Edit Official Trip" : "Create Official Trip"}</h3>
                        <div className={styles.form_fields}>
                            <div className={styles.form_field}>
                                <label>Name </label><input required value={form.title} onChange={e => set_form({ ...form, title: e.target.value })} />
                            </div>
                            <div className={styles.form_field}>
                                <label>Start date </label><input required type="date" value={form.start_date} onChange={e => set_form({ ...form, start_date: e.target.value })} />
                            </div>
                            <div className={styles.form_field}>
                                <label>End date </label><input required type="date" min={form.start_date} value={form.end_date} onChange={e => set_form({ ...form, end_date: e.target.value })} />
                            </div>
                            <div className={styles.form_actions}>
                                <button className={styles.save_button} disabled={saving} type="submit"><strong>{saving ? "Saving..." : "Save"}</strong></button>
                                <button className={styles.cancel_button} type="button" onClick={() => set_show_form(false)}><strong>Cancel</strong></button>
                            </div>
                        </div>
                    </form>
                    <hr className={styles.divider} />
                </div>
            )}
            {loading && <p>Loading trips...</p>}
            {!loading && trips.length === 0 && <p>No {show_archived ? "archived" : "current"} official trips.</p>}
            {trips.map(trip => (
                <article className={styles.trip_item} key={trip.id}>
                    <div className={styles.trip_item_header}>
                        <h3 className={styles.trip_title}><strong>{trip.title}</strong> {trip.is_archived && "(Archived)"} {trip.is_restricted && "(Restricted)"}</h3>
                        <p className={styles.trip_dates}><strong>{trip.start_date}</strong> to <strong>{trip.end_date}</strong></p>
                        <p className={styles.attendees_title}><strong>Attending ({trip.attendees.length})</strong></p>
                        {trip.attendees.length === 0 ? (
                            <p className={styles.attendees_empty}>No one has joined yet.</p>
                        ) : (
                            <ul className={styles.attendees}>
                                {trip.attendees.map(attendee => (
                                    <li key={attendee.id}>{attendee.display_name} ({attendee.role})</li>
                                ))}
                            </ul>
                        )}
                    </div>
                    <div className={styles.org_item_actions}>
                        {trip.is_host && <span className={styles.host_label}>You are the host</span>}
                        {!trip.is_host && !trip.is_archived && !trip.is_attending && (
                            <button className={styles.join_button} onClick={() => change_attendance(trip, "join")}>Join trip</button>
                        )}
                        {!trip.is_host && trip.is_attending && (
                            <button className={styles.leave_button} onClick={() => change_attendance(trip, "leave")}>Leave trip</button>
                        )}
                        <button
                            className={styles.view_details_button}
                            onClick={() => navigate(`/trips/${trip.id}`, {
                                state: { back_to: `/orgs/${org_id}/trips` },
                            })}
                        >
                            View details and itinerary
                        </button>
                        <div className={styles.org_item_actions_owner_organizer}>
                            {trip.can_manage && !trip.is_archived && <button className={styles.edit_button} onClick={() => begin_edit(trip)}>Edit</button>}
                            {trip.can_manage && !trip.is_archived && <button className={styles.edit_button} onClick={() => open_access(trip)}>Access</button>}
                            {trip.can_manage && !trip.is_archived && <button className={styles.archive_button} onClick={() => archive_trip(trip)}>Archive</button>}
                            {trip.can_manage && !trip.is_archived && <button className={styles.delete_button} onClick={() => delete_trip(trip)}>Delete</button>}
                            {trip.can_manage && trip.is_archived && <button className={styles.restore_button} onClick={() => archive_trip(trip)}>Unarchive</button>}
                        </div>
                    </div>
                    {access_trip_id === trip.id && (
                        <div className={styles.access_panel}>
                            <label>
                                <input
                                    type="checkbox"
                                    checked={trip.is_restricted}
                                    onChange={() => toggle_restricted(trip)}
                                />{" "}
                                Restrict this trip to selected members
                            </label>
                            {trip.is_restricted && (
                                <ul className={styles.access_list}>
                                    {access_members.map(member => (
                                        <li key={member.id}>
                                            {member.display_name} ({member.role})
                                            {member.role === "member" ? (
                                                <button onClick={() => set_member_access(trip, member)}>
                                                    {member.has_access ? "Revoke access" : "Grant access"}
                                                </button>
                                            ) : (
                                                <span> always has access</span>
                                            )}
                                        </li>
                                    ))}
                                </ul>
                            )}
                        </div>
                    )}
                </article>
            ))}
        </main>
    );
}
