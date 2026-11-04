import { useEffect, useState, useMemo, lazy, Suspense } from "react";
import { formatDate } from "@/utils/TimeFormatter";
import { useNavigate, useParams } from "react-router";
import DayActivityList from "@/components/DayActivityList";
import type { Activity } from "@/types/Activity";
import { API_BASE } from "@/config";
import { reorder_activities } from "@/api/activities";
import { } from "react";

const ActivityMap = lazy(() => import("@/components/ActivityMap"));

export default function ItineraryPage() {
    const navigate = useNavigate();
    const { trip_id } = useParams();
    const [trip_name, set_trip_name] = useState("");
    const [activities, set_activities] = useState<Activity[]>([]);
    const [loading, set_loading] = useState(true);
    const [error, set_error] = useState("");
    const [delete_error, set_delete_error] = useState("");
    const [show_map, set_show_map] = useState(false);
    const [can_edit, set_can_edit] = useState(false);

    const days = useMemo(() => {
        const groups = new Map<string, Activity[]>();
        for (const a of activities) {
            if (!groups.has(a.date)) groups.set(a.date, []);
            groups.get(a.date)!.push(a);
        }
        return [...groups.entries()];
        }, [activities]);

    const handle_reorder = async (date: string, ordered_ids: number[]) => {
        const previous = activities;

        // Update the UI right away
        set_activities(prev => {
            const by_id = new Map(prev.map(a => [a.id, a]));
            const reordered = ordered_ids.map((id, i) => ({ ...by_id.get(id)!, position: i }));
            const others = prev.filter(a => a.date !== date);
            return [...others, ...reordered].sort(
            (a, b) => a.date.localeCompare(b.date) || a.position - b.position,
            );
        });

        try {
            await reorder_activities(Number(trip_id), date, ordered_ids);
        } catch {
            set_activities(previous);   // roll back
            // optionally: refetch activities here (a 409 means the list changed elsewhere)
        }
    };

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
                    throw new Error("You don't have permission to edit this trip.");
                }
                if (!trip_res.ok || !acts_res.ok) {
                    throw new Error("Couldn't load the itinerary.");
                }

                const trip = await trip_res.json();
                const data: { activities: Activity[] } = await acts_res.json();
                const me = me_res.ok ? await me_res.json() : null;

                if (!cancelled) {
                    set_trip_name(trip.title);
                    set_activities(data.activities);
                    set_can_edit(trip.can_edit);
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

    const handle_edit = (id: number) => navigate(`/trips/${trip_id}/itinerary/${id}/edit`);

    return (
        <main>
            <h1>{trip_name}</h1>
            {can_edit && (
                <button onClick={() => navigate(`/trips/${trip_id}/itinerary/new`)}>Add Activity</button>
            )}
            <button onClick={() => set_show_map(s => !s)} aria-expanded={show_map}>
                {show_map ? "Hide map" : "Show map"}
            </button>

            {delete_error && <p className="error">{delete_error}</p>}
            {show_map && (
                <Suspense fallback={<p>Loading map…</p>}>
                    <ActivityMap activities={activities} />
                </Suspense>
            )}
            
            {activities.length === 0 ? (
                <p className="empty-message">No activities!</p>
            ) : (
                days.map(([date, day_activities]) => (
                    <section key={date} className="activity-list">
                        <h2>{formatDate(date)}</h2>
                        <DayActivityList
                            date={date}
                            activities={day_activities}
                            can_reorder={can_edit}
                            on_reorder={handle_reorder}
                            on_edit={can_edit ? handle_edit : undefined}
                            on_delete={can_edit ? handleDelete : undefined}
                        />
                    </section>
                ))
            )}
        </main>
    );
}