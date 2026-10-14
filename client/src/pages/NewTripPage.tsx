import { useState, useEffect } from "react";
import { useNavigate } from "react-router";
import { API_BASE } from "../config";

export default function NewTripPage() {
    const navigate = useNavigate();
    const [title, set_title] = useState('');
    const [start_date, set_start_date] = useState('');
    const [end_date, set_end_date] = useState('');
    const [budget, set_budget] = useState('');
    const [participants_can_edit, set_participants_can_edit] = useState(false);
    const [error, set_error] = useState<string | null>(null);
    const [submitting, set_submitting] = useState(false);

    useEffect(() => {
        async function checkAuth() {
            // Reset error when any of the form fields change
            set_error(null);
            try {
                const res = await fetch(`${API_BASE}/api/auth/me`, { credentials: "include" });
                const data = await res.json();
                if (!res.ok) throw new Error(data.error || 'An error occurred while checking authentication.');
            } catch (error: any) {
                set_error(error.message || 'An error occurred while checking authentication.');
            }
        }
        checkAuth();
    }, []);

    /* Handle new trip submission */
    async function handleSubmit(e: React.SubmitEvent<HTMLFormElement>) {
        e.preventDefault();
        set_submitting(true);
        set_error(null);
        
        try {
            // Send POST request to create a new trip
            const res = await fetch(`${API_BASE}/api/trips`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                credentials: "include",
                body: JSON.stringify({
                    title,
                    start_date: start_date,
                    end_date: end_date,
                    budget: budget === '' ? null : Number(budget),
                    participants_can_edit: participants_can_edit,
                }),
            });

            // Handle response
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'An error occurred while creating the trip.');

            navigate(`/trips`);

        } catch (err: any) {
            set_error(err.message);
        } finally {
            set_submitting(false);
        }
    };

    
    return (
        <div className="new-trip-page">
            <div className="new-trip-form-card">
                <h1 className="new-trip-header">New Trip</h1>
                <p className="new-trip-subtitle">
                    Create a new trip here, and choose your editing permissions.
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
                            <input 
                                className="checkbox"
                                type="checkbox"
                                checked={participants_can_edit}
                                onChange={(e) => set_participants_can_edit(e.target.checked)}
                            />
                            <label htmlFor="participants-can-edit-checkbox"
                            className="checkbox-label">Allow participants to edit trip details</label>
                        </div>

                        {error && <p className="error section">{error}</p>}

                        <button className="submit-button" type="submit" disabled={submitting}>
                            {submitting ? "Loading..." : "Create Trip"}
                        </button>
                    </form>
                )}
            </div>
        </div>
    );
};