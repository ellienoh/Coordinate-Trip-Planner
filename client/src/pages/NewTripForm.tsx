import { useState } from "react";
import { useNavigate } from "react-router";

function NewTripForm() {
    const navigate = useNavigate();
    const [title, setTitle] = useState("");
    const [startDate, setStartDate] = useState("");
    const [endDate, setEndDate] = useState("");
    const [budget, setBudget] = useState("");
    const [participantsCanEdit, setParticipantsCanEdit] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [submitting, setSubmitting] = useState(false);


    /* Handle new trip submission */
    async function handleSubmit(e: React.SubmitEvent<HTMLFormElement>) {
        e.preventDefault();
        setSubmitting(true);
        setError(null);
        
        try {
            // // Send POST request to create a new trip
            // const res = await fetch('/api/trips', {
            //     method: 'POST',
            //     headers: { 'Content-Type': 'application/json' },
            //     body: JSON.stringify({
            //         title,
            //         startDate,
            //         endDate,
            //         budget: budget === '' ? null : Number(budget),
            //         participantsCanEdit: participantsCanEdit,
            //     }),
            // });

            // // Handle response
            // const data = await res.json();
            // if (!res.ok) throw new Error(data.error || 'An error occurred while creating the trip.');
            navigate(`/login`);

        } catch (err: any) {
            setError(err.message);
        } finally {
            setSubmitting(false);
        }
    };

    
    return (
        <form className="form" onSubmit={handleSubmit}>
            <h1 className="new-trip-header">New Trip</h1>

            <div className="section">
                <h2 className="label">Trip Title</h2>
                <input 
                    className="text-wrapper" 
                    type="text" 
                    placeholder="Enter trip title"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    required
                />
            </div>

            <div className="row">
                <div className="section row-element">
                    <h2 className="label">Start Date</h2>
                    <input 
                        className="value" 
                        type="date"
                        value={startDate}
                        onChange={(e) => setStartDate(e.target.value)}
                        required
                    />
                </div>
                <div className="section row-element">
                    <h2 className="label">End Date</h2>
                    <input 
                        className="value" 
                        type="date"
                        value={endDate}
                        min={startDate}
                        onChange={(e) => setEndDate(e.target.value)}
                        required
                    />
                </div>
                <div className="section row-element">
                    <h2 className="label">Budget</h2>
                    <input 
                        className="text-wrapper" 
                        type="number" 
                        placeholder="Enter budget" 
                        value={budget}
                        min="0"
                        step="0.01"
                        onChange={(e) => setBudget(e.target.value)}
                    />
                </div>
            </div>

            <div className="section checkbox-and-label">
                <input 
                    className="checkbox"
                    type="checkbox"
                    checked={participantsCanEdit}
                    onChange={(e) => setParticipantsCanEdit(e.target.checked)}
                />
                <h2 className="label-2">Participants can edit</h2>
            </div>

            {error && <p className="error">{error}</p>}

            <button className="button" type="submit" disabled={submitting}>
                {submitting ? "Loading..." : "Create Trip"}
            </button>
        </form>
    );
};

export default NewTripForm;
