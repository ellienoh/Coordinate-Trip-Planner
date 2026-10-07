import { useState, useEffect } from "react";
import { useNavigate } from "react-router";

export default function EditTripPage() {
    const navigate = useNavigate();
    const [title, set_title] = useState('');
    const [start_date, set_start_date] = useState('');
    const [end_date, set_end_date] = useState('');
    const [budget, set_budget] = useState('');
    const [participants_can_edit, set_participants_can_edit] = useState(false);
    const [error, set_error] = useState<string | null>(null);
    const [loading, set_loading] = useState(false);
    const [submitting, set_submitting] = useState(false);

    /* Load trip data when the component mounts */
    // useEffect(() => {

    // })

    return (
        <div className="new-trip-page">
            <div className="new-trip-form-card">
                <h1 className="new-trip-header">Edit Trip</h1>
                <p className="new-trip-subtitle">
                    Make changes to your trip details and permissions.
                </p>
                <form className="new-trip-form" /*onSubmit={handleSubmit}*/>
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
                        {submitting ? "Loading..." : "Save Changes"}
                    </button>
                </form>
            </div>
        </div>
    );
}