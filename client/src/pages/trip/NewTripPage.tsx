import { useState, useEffect } from "react";
import { useNavigate } from "react-router";
import { API_BASE } from "@/config";
import DemoFillButton from "@/components/DemoFillButton";

export default function NewTripPage() {
    const navigate = useNavigate();
    const [title, set_title] = useState('');
    const [start_date, set_start_date] = useState('');
    const [end_date, set_end_date] = useState('');
    const [budget, set_budget] = useState('');
    const [is_public, set_is_public] = useState(false);
    const [participants_can_edit, set_participants_can_edit] = useState(false);
    const [error, set_error] = useState<string | null>(null);
    const [submitting, set_submitting] = useState(false);

    useEffect(() => {
        async function checkAuth() {
            // Reset error when any of the form fields change
            set_error(null);
            try {
                const res = await fetch(`${API_BASE}/api/auth/me`);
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
                body: JSON.stringify({
                    title,
                    start_date: start_date,
                    end_date: end_date,
                    budget: budget === '' ? null : Number(budget),
                    is_public: is_public,
                    participants_can_edit: participants_can_edit,
                }),
            });

            // Handle response
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'An error occurred while creating the trip.');

            navigate(`/trips/${data.id}`);

        } catch (err: any) {
            set_error(err.message);
        } finally {
            set_submitting(false);
        }
    };

    const title_max_length = 30;

    function fill_demo() {
        // Builds YYYY-MM-DD from local time, so it doesn't jump a day after 7pm like toISOString()
        const iso = (d: Date) =>
            `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
        const start = new Date();
        start.setDate(start.getDate() + 14);
        const end = new Date(start);
        end.setDate(end.getDate() + 4);

        set_title(`Chicago Weekend Trip`);
        set_start_date(iso(start));
        set_end_date(iso(end));
        set_budget("1200.00");
        set_participants_can_edit(true);
        set_is_public(false);
    }

    
    return (
        <div className="new-trip-page">
            <div className="new-trip-form-card">
                <h1 className="new-trip-header">New Trip</h1>
                <p className="new-trip-subtitle">
                    Create a new trip here, and choose your editing permissions.
                </p>
                <DemoFillButton on_fill={fill_demo} />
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
                                maxLength={title_max_length}
                                onChange={(e) => set_title(e.target.value)}
                                required
                            />
                            <div className="char-count">{title.length}/{title_max_length}</div>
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
                                <div className="budget-input-wrapper">
                                    <span className="budget-input-prefix">$</span>
                                    <input 
                                        id="new-trip-budget-input"
                                        className="budget-input" 
                                        type="number" 
                                        placeholder="Enter budget" 
                                        value={budget}
                                        min="0"
                                        max="9999999.99"
                                        onKeyDown={(e) => ['e', 'E', '+', '-'].includes(e.key) && e.preventDefault()}
                                        step="0.01"
                                        onChange={(e) => {
                                            const validated = e.target.value.match(/^(\d*\.{0,1}\d{0,2}$)/);
                                            if ((validated && Number(e.target.value) <= 9999999.99 
                                                && Number(e.target.value) >= 0
                                                && (e.target.value)) || e.target.value === '') {
                                                set_budget(e.target.value);
                                            }
                                        }}
                                    />
                                    <div 
                                        className="char-count"
                                        style={{ display: budget.length > 0 && Number(budget) > 9999999.99 ? 'block' : 'none' }}
                                    >This is over the maximum allowed</div>
                                </div>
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
                            {submitting ? "Loading..." : "Create Trip"}
                        </button>
                    </form>
                )}
            </div>
        </div>
    );
};