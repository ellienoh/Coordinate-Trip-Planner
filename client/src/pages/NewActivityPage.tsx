import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router";
import ActivityForm from "../components/ActivityForm";
import type { ActivityInput } from "../types/Activity";
import { API_BASE } from "../config";

export default function NewActivityPage() {
    const { trip_id } = useParams();
    const navigate = useNavigate();
    const [trip_dates, set_trip_dates] = useState<{ start: string; end: string } | null>(null);
    const [error, set_error] = useState<string | null>(null);
    const [submitting, set_submitting] = useState(false);

    useEffect(() => {
        fetch(`${API_BASE}/api/trips/${trip_id}`, { credentials: "include" })
            .then(res => res.json().then(data => ({ res, data })))
            .then(({ res, data }) => {
                if (!res.ok) throw new Error(data.error || "Couldn't load this trip.");
                set_trip_dates({ start: data.start_date, end: data.end_date });
            })
            .catch(err => set_error(err.message));
    }, [trip_id]);

    async function handleSubmit(values: ActivityInput) {
        set_submitting(true);
        set_error(null);
        try {
            const res = await fetch(`${API_BASE}/api/trips/${trip_id}/activities`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                credentials: "include",
                body: JSON.stringify(values),
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || "Couldn't create the activity.");
            navigate(`/trips/${trip_id}/itinerary`);
        } catch (err) {
            set_error(err instanceof Error ? err.message : "An error occurred.");
        } finally {
            set_submitting(false);
        }
    }

    return (
        <div className="new-trip-page">
            <ActivityForm 
                heading="Create Activity"
                min_date={trip_dates?.start}
                max_date={trip_dates?.end}
                submit_label="Add Activity"
                submitting={submitting}
                error={error}
                on_submit={handleSubmit}
            />
        </div>
    );
}