import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router";
import ActivityForm from "../components/ActivityForm";
import ConflictModal from "../components/ConflictModal";
import { API_BASE } from "../config";
import type { Activity, ActivityInput } from "../types/Activity";

export default function EditActivityPage() {
    const { trip_id, activity_id } = useParams();
    const navigate = useNavigate();
    const [activity, set_activity] = useState<Activity | null>(null);
    const [trip_dates, set_trip_dates] = useState<{ start: string; end: string } | null>(null);
    const [error, set_error] = useState<string | null>(null);
    const [submitting, set_submitting] = useState(false);
    const [conflicts, set_conflicts] = useState<Activity[]>([]);
    const [pending, set_pending] = useState<ActivityInput | null>(null);

    useEffect(() => {
        async function fetchActivityData() {
            try {
                const [trip_res, acts_res] = await Promise.all([
                    fetch(`${API_BASE}/api/trips/${trip_id}`, { credentials: "include" }),
                    fetch(`${API_BASE}/api/trips/${trip_id}/activities`, { credentials: "include" }),
                ]);
                const trip = await trip_res.json();
                const data = await acts_res.json();
                if (!trip_res.ok) throw new Error(trip.error || "Couldn't load this trip.");
                if (!acts_res.ok) throw new Error(data.error || "Couldn't load activities.");

                /* this should lowkey be an endpoint in the API but I cbb */
                const found = data.activities.find((a: Activity) => a.id === Number(activity_id));
                if (!found) throw new Error("Activity not found.");

                set_trip_dates({ start: trip.start_date, end: trip.end_date });
                set_activity(found);
            } catch (err) {
                set_error(err instanceof Error ? err.message : "An error occurred.");
            }
        }
        fetchActivityData();
    }, [trip_id, activity_id]);

    async function handleSubmit(values: ActivityInput, allow_conflicts = false) {
        set_submitting(true);
        set_error(null);
        try {
            const res = await fetch(`${API_BASE}/api/trips/${trip_id}/activities/${activity_id}`, {
                method: "PATCH",
                headers: { "Content-Type": "application/json" },
                credentials: "include",
                body: JSON.stringify({ ...values, allow_conflicts }),
            });
            const data = await res.json();

            /* Handle conflicts, open the modal*/
            if (res.status === 409) {
                set_conflicts(data.conflicts);
                set_pending(values);
                return;
            }

            if (!res.ok) throw new Error(data.error || "Couldn't save the activity.");
            navigate(`/trips/${trip_id}/itinerary`);
        } catch (err) {
            set_error(err instanceof Error ? err.message : "An error occurred.");
        } finally {
            set_submitting(false);
        }
    }

    if (!activity) return error ? <p>{error}</p> : <p>Loading…</p>;

    return (
        <div className="new-trip-page">
            <ActivityForm
                heading="Edit Activity"
                initial={activity}
                min_date={trip_dates?.start}
                max_date={trip_dates?.end}
                submit_label="Save Changes"
                submitting={submitting}
                error={error}
                on_submit={handleSubmit}
            />
            <ConflictModal
                conflicts={conflicts}
                saving={submitting}
                on_edit={() =>
                    set_conflicts([])
                }
                on_save_anyway={() => {
                    if (pending) handleSubmit(pending, true);
                }}
            />
        </div>
    );
}