import { useState, useEffect } from "react";
import { useNavigate } from "react-router";
import { API_BASE } from "@/config";

export default function EditTripPage() {
    const navigate = useNavigate();
    const [title, set_title] = useState('');
    const [start_date, set_start_date] = useState('');
    const [end_date, set_end_date] = useState('');
    const [budget, set_budget] = useState('');
    const [initial_budget, set_initial_budget] = useState('');
    const [is_public, set_is_public] = useState(false);
    const [initial_is_public, set_initial_is_public] = useState(false);
    const [participants_can_edit, set_participants_can_edit] = useState(false);
    const [initial_participants_can_edit, set_initial_participants_can_edit] = useState(false);
    const [error, set_error] = useState<string | null>(null);
    const [submitting, set_submitting] = useState(false);

    const trip_id = window.location.pathname.split('/')[2]; // Extract trip_id from the URL

    /* Load trip data when the component mounts */
    useEffect(() => {
        async function fetchTripData() {
            set_error(null);
            try {
                // Fetch trip data from the server
                const res = await fetch(`${API_BASE}/api/trips/:trip_id`.replace(':trip_id', trip_id), { credentials: "include" });
                const data = await res.json();
                if (!res.ok) throw new Error(data.error || 'An error occurred while fetching the trip data.');

                // Populate form fields with fetched data
                set_title(data.title);
                set_start_date(data.start_date);
                set_end_date(data.end_date);

                const loaded_budget = data.budget !== null ? String(data.budget) : '';
                set_budget(loaded_budget);
                set_initial_budget(loaded_budget);

                const loaded_pce = data.participants_can_edit ?? false;
                set_participants_can_edit(loaded_pce);
                set_initial_participants_can_edit(loaded_pce);

                const loaded_is_public = data.is_public ?? false;
                set_is_public(loaded_is_public);
                set_initial_is_public(loaded_is_public);

                set_is_public(data.is_public)
            } catch (error: any) {
                set_error(error.message || 'An error occurred while fetching the trip data.');
            }
        }
        fetchTripData();
    }, [trip_id]);

    /* Handle saving trip changes */
    async function handleSubmit(e: React.SubmitEvent<HTMLFormElement>) {
        e.preventDefault();
        set_submitting(true);
        set_error(null);

        try {
            // Only include budget in the payload when the user has changed it.
            // The backend returns 403 if a non-owner sends the budget key at all,
            // so omitting it when unchanged lets editors update other fields freely.
            const payload: Record<string, unknown> = { title, start_date, end_date};
            if (budget !== initial_budget) {
                payload.budget = budget === '' ? null : Number(budget);
            }
            if (participants_can_edit !== initial_participants_can_edit) {
                payload.participants_can_edit = participants_can_edit;
            }
            if (is_public !== initial_is_public) {
                payload.is_public = is_public;
            }

            // Send POST request to edit this trip
            const res = await fetch(`${API_BASE}/api/trips/${trip_id}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                credentials: "include",
                body: JSON.stringify(payload),
            });

            // Handle response
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'An error occurred while saving trip changes.');

            // For now, navigate to the trip details page for this trip
            navigate(`/trips/${data.id}`);

        } catch (err: any) {
            set_error(err.message);
        } finally {
            set_submitting(false);
        }
    };

    return (
        <div className="new-trip-page">
            <div className="new-trip-form-card">
                <h1 className="new-trip-header">Edit Trip</h1>
                <p className="new-trip-subtitle">
                    Make changes to your trip details and permissions.
                </p>
                {error && <p className="error">{error}</p>}
                {!error && (
                    <form className="new-trip-form" onSubmit={handleSubmit}>
                        <div className="section">
                            <label htmlFor="new-trip-title-input" className="input-label">Trip Title</label>
                            <input 
                                id="new-trip-title-input" 
                                className="title-input"
                                type="text"
                                placeholder="Enter trip title"
                                value={title}
                                onChange={(e) => set_title(e.target.value)}
                                required
                            />
                        </div>
                        <div className="row section">
                            <div className="row-element">
                                <label htmlFor="new-trip-start-date-input" className="input-label">Start Date</label>
                                <input 
                                    id="new-trip-start-date-input"
                                    className="date-input" 
                                    type="date"
                                    value={start_date}
                                    onChange={(e) => set_start_date(e.target.value)}
                                    required
                                />
                            </div>
                            <div className="row-element">
                                <label htmlFor="new-trip-end-date-input" className="input-label">End Date</label>
                                <input 
                                    id="new-trip-end-date-input"
                                    className="date-input" 
                                    type="date"
                                    value={end_date}
                                    min={start_date}
                                    onChange={(e) => set_end_date(e.target.value)}
                                    required
                                />
                            </div>
                            <div className="row-element">
                                <label htmlFor="new-trip-budget-input" className="input-label">Budget</label>
                                <input 
                                    id="new-trip-budget-input"
                                    className="budget-input" 
                                    type="number" 
                                    placeholder="Enter budget" 
                                    value={budget}
                                    min="0"
                                    step="0.01"
                                    onChange={(e) => set_budget(e.target.value)}
                                />
                            </div>
                        </div>

                        <div className="section checkbox-and-label">
                            <label 
                                htmlFor="participants-can-edit-checkbox"
                                className="checkbox-label"
                            >Allow participants to edit trip details</label>
                            <input 
                                className="checkbox"
                                type="checkbox"
                                checked={participants_can_edit}
                                onChange={(e) => set_participants_can_edit(e.target.checked)}
                            />
                        </div>
                        <div className="section checkbox-and-label">
                            <label 
                                htmlFor="is-public-checkbox"
                                className="checkbox-label"
                            >Public Trip</label>
                            <input 
                                className="checkbox"
                                type="checkbox"
                                checked={is_public}
                                onChange={(e) => set_is_public(e.target.checked)}
                            />
                        </div>

                        {error && <p className="error section">{error}</p>}

                        <button className="submit-button" type="submit" disabled={submitting}>
                            {submitting ? "Loading..." : "Save Changes"}
                        </button>
                    </form>
                )}
            </div>
        </div>
    );
}