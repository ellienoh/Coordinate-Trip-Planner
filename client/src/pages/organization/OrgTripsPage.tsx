import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router";
import { API_BASE } from "@/config";

type OrganizationTrip = {
    id: number;
    title: string;
    destination: string;
    start_date: string;
    end_date: string;
    is_archived: boolean;
    can_manage: boolean;
};

type TripForm = {
    title: string;
    destination: string;
    start_date: string;
    end_date: string;
};

const empty_form: TripForm = { title: "", destination: "", start_date: "", end_date: "" };

export function OrgTripsPage() {
    const navigate = useNavigate();
    const { org_id } = useParams();
    const [current, set_current] = useState<OrganizationTrip[]>([]);
    const [archived, set_archived] = useState<OrganizationTrip[]>([]);
    const [show_archived, set_show_archived] = useState(false);
    const [form, set_form] = useState<TripForm>(empty_form);
    const [editing_id, set_editing_id] = useState<number | null>(null);
    const [show_form, set_show_form] = useState(false);
    const [loading, set_loading] = useState(true);
    const [saving, set_saving] = useState(false);
    const [error, set_error] = useState<string | null>(null);

    async function load_trips() {
        try {
            const response = await fetch(`${API_BASE}/api/orgs/${org_id}/trips`, { credentials: "include" });
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || "Could not load organization trips.");
            set_current(data.current);
            set_archived(data.archived);
        } catch (err) {
            set_error(err instanceof Error ? err.message : "Could not load organization trips.");
        } finally {
            set_loading(false);
        }
    }

    useEffect(() => { load_trips(); }, [org_id]);

    function begin_edit(trip: OrganizationTrip) {
        set_editing_id(trip.id);
        set_form({
            title: trip.title,
            destination: trip.destination,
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
    const can_manage = [...current, ...archived].some(trip => trip.can_manage);

    return (
        <main>
            <h2>Official Trips</h2>
            {can_manage && (
                <button onClick={() => { set_editing_id(null); set_form(empty_form); set_show_form(true); }}>
                    Create Official Trip
                </button>
            )}
            <button onClick={() => set_show_archived(value => !value)}>
                {show_archived ? "View Current Trips" : "View Archived Trips"}
            </button>
            {error && <p className="error">{error}</p>}
            {show_form && can_manage && (
                <form onSubmit={save_trip}>
                    <h3>{editing_id ? "Edit Official Trip" : "Create Official Trip"}</h3>
                    <label>Name <input required value={form.title} onChange={e => set_form({ ...form, title: e.target.value })} /></label>
                    <label>Destination <input required value={form.destination} onChange={e => set_form({ ...form, destination: e.target.value })} /></label>
                    <label>Start date <input required type="date" value={form.start_date} onChange={e => set_form({ ...form, start_date: e.target.value })} /></label>
                    <label>End date <input required type="date" min={form.start_date} value={form.end_date} onChange={e => set_form({ ...form, end_date: e.target.value })} /></label>
                    <button disabled={saving} type="submit">{saving ? "Saving..." : "Save"}</button>
                    <button type="button" onClick={() => set_show_form(false)}>Cancel</button>
                </form>
            )}
            {loading && <p>Loading trips...</p>}
            {!loading && trips.length === 0 && <p>No {show_archived ? "archived" : "current"} official trips.</p>}
            {trips.map(trip => (
                <article key={trip.id}>
                    <h3>{trip.title} {trip.is_archived && "(Archived)"}</h3>
                    <p>{trip.destination}</p>
                    <p>{trip.start_date} to {trip.end_date}</p>
                    <button onClick={() => navigate(`/trips/${trip.id}`)}>View details and itinerary</button>
                    {trip.can_manage && !trip.is_archived && <button onClick={() => begin_edit(trip)}>Edit</button>}
                    {trip.can_manage && !trip.is_archived && <button onClick={() => archive_trip(trip)}>Archive</button>}
                    {trip.can_manage && !trip.is_archived && <button onClick={() => delete_trip(trip)}>Delete</button>}
                </article>
            ))}
        </main>
    );
}
