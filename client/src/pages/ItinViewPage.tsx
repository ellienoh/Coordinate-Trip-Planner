import { useEffect, useState } from "react";
import { useParams } from "react-router";
import ActivityCard from "../components/ActivityCard";
import type { Activity } from "../types/Activity";

export default function ItineraryPage() {
    const { trip_id } = useParams();
    const [trip_name, set_trip_name] = useState("");
    const [activities, set_activities] = useState<Activity[]>([]);
    const [loading, set_loading] = useState(true);

    /* Using dummy data for now */
    useEffect(() => {
        // fetch(`/api/trips/${trip_id}/activities`)
        //     .then(res => res.json())
        //     .then(data => {
        //         set_trip_name(data.name);
        //         set_activities(data.activities);
        //     })
        //     .finally(() => set_loading(false));

        set_trip_name("Test Trip");
        set_activities([
            { id: 1, trip_id: Number(trip_id), title: "Museum Visit", location: "Louvre", date: "2026-10-12", start_time: "10:00", end_time: "13:00", created_at: "2026-10-01T12:00:00+00:00" },
            { id: 2, trip_id: Number(trip_id), title: "Lunch", location: "Café de Flore", date: "2026-10-12", start_time: "13:30", end_time: "14:30", created_at: "2026-10-01T12:00:00+00:00" },
            { id: 3, trip_id: Number(trip_id), title: "Eiffel Tower", location: "Champ de Mars", date: "2026-10-12", start_time: "18:00", end_time: "21:00", created_at: "2026-10-01T12:00:00+00:00" },
        ]);
        set_loading(false);
    }, [trip_id]);

    const handleDelete = (id: number) => {
        // call DELETE, then
        set_activities(prev => prev.filter(a => a.id !== id));
    };

    if (loading) return <p>Loading…</p>;

    return (
        <main>
            <h1>{trip_name}</h1>
            <button onClick={() => {/* open add-activity form */ }}>Add Activity</button>
            <section className="activity-list">
                {activities.map(a => (
                    <ActivityCard
                        key={a.id}
                        activity={a}
                        on_edit={() => {/* open edit form */ }}
                        on_delete={handleDelete}
                    />
                ))}
            </section>
        </main>
    );
}