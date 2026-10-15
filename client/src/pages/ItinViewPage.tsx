import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router";
import ActivityCard from "../components/ActivityCard";
import type { Activity } from "../types/Activity";
import { API_BASE } from "../config";

export default function ItineraryPage() {
    const navigate = useNavigate();
    const { trip_id } = useParams();
    const [trip_name, set_trip_name] = useState("");
    const [is_owner, set_is_owner] = useState(false);
    const [activities, set_activities] = useState<Activity[]>([]);
    const [loading, set_loading] = useState(true);
    const [error, set_error] = useState("");
    const [delete_error, set_delete_error] = useState("");

    const MOCK_NOTES = [
    "Bring sunscreen and a water bottle",
    "Reservation under Nathaniel, 4 people",
    ];


    useEffect(() => {
        let cancelled = false;

        async function loadActivities() {
            set_loading(true);
            set_error("");
            try {
                const [trip_res, acts_res, me_res] = await Promise.all([
                    fetch(`${API_BASE}/api/trips/${trip_id}`, { credentials: "include" }),
                    fetch(`${API_BASE}/api/trips/${trip_id}/activities`, { credentials: "include" }),
                    fetch(`${API_BASE}/api/auth/me`, { credentials: "include" }),
                ]);

                if (trip_res.status === 401 || acts_res.status === 401) {
                    throw new Error("Please log in to view this itinerary.");
                }
                if (trip_res.status === 403 || acts_res.status === 403) {
                    throw new Error("You don't have access to this trip.");
                }
                if (!trip_res.ok || !acts_res.ok) {
                    throw new Error("Couldn't load the itinerary.");
                }

                const trip = await trip_res.json();
                const data: { activities: Activity[] } = await acts_res.json();
                const me = me_res.ok ? await me_res.json() : null;

                if (!cancelled) {
                    set_trip_name(trip.title);
<<<<<<< HEAD
                    set_activities(data.activities);
                    set_is_owner(me !== null && trip.owner_id === me.id);
=======
                    
                    set_activities(
                        data.activities.map((a, i) => ({ ...a, note: MOCK_NOTES[i] ?? null }))
                    );
>>>>>>> eea0f12 (14: Add note onto activity card with mock data)
                }
            } catch (err) {
                if (!cancelled) set_error(err instanceof Error ? err.message : "Something went wrong.");
            } finally {
                if (!cancelled) set_loading(false);
            }
        }

        loadActivities();
        return () => {
            cancelled = true;
        };
    }, [trip_id]);

    if (loading) return <p>Loading…</p>;
    if (error) return <p>{error}</p>;

    const handleDelete = async (id: number) => {
        if (!window.confirm("Delete this activity?")) return;

        set_delete_error("");
        try {
            const res = await fetch(`${API_BASE}/api/trips/${trip_id}/activities/${id}`, {
                method: "DELETE",
                credentials: "include",
            });

            if (res.status === 401) throw new Error("Please log in to delete activities.");
            if (res.status === 403) throw new Error("Only the trip owner can delete activities.");
            // 404 means it is already gone, so removing it from the list is correct.
            if (!res.ok && res.status !== 404) throw new Error("Couldn't delete the activity.");

            set_activities(prev => prev.filter(a => a.id !== id));
        } catch (err) {
            set_delete_error(err instanceof Error ? err.message : "Something went wrong.");
        }
    };

    return (
        <main>
            <h1>{trip_name}</h1>
            <button onClick={() => navigate(`/trips/${trip_id}/itinerary/new`)}>Add Activity</button>
            {delete_error && <p className="error">{delete_error}</p>}

            {activities.length === 0 ? (
                <p className="empty-message">No activities!</p>
            ) : (
                <section className="activity-list">
                    {activities.map(a => (
                        <ActivityCard
                            key={a.id}
                            activity={a}
                            on_edit={is_owner ? () => navigate(`/trips/${trip_id}/itinerary/${a.id}/edit`) : undefined}
                            on_delete={is_owner ? handleDelete : undefined}
                        />
                    ))}
                </section>
            )}
        </main>
    );
}