import { useState, useEffect } from "react";
import { useNavigate } from "react-router";
import { API_BASE } from "../config";

export default function NewOrgPage() {
    const navigate = useNavigate();
    const [title, set_title] = useState('');
    const [about, set_about] = useState('');
    const [org_type, set_org_type] = useState('');
    const [error, set_error] = useState<string | null>(null);
    const [submitting, set_submitting] = useState(false);

    const org_id = window.location.pathname.split('/')[2]; // Extract org_id from the URL

    useEffect(() => {
        async function checkAuth() {
            // Reset error when any of the form fields change
            set_error(null);
            try {
                // Fetch organization data from the server
                const res = await fetch(`${API_BASE}/api/orgs/${org_id}`, { credentials: "include" });
                const data = await res.json();
                if (!res.ok) throw new Error(data.error || 'An error occurred while fetching the organization data.');

                // Populate form fields with fetched data
                set_title(data.title);
                set_about(data.about);
                set_org_type(data.org_type ?? '');
            } catch (error: any) {
                set_error(error.message || 'An error occurred while fetching the organization data.');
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
            // Send POST request to edit this organization
            const res = await fetch(`${API_BASE}/api/orgs/${org_id}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                credentials: "include",
                body: JSON.stringify({
                    title,
                    about: about,
                    org_type: org_type || null,
                }),
            });

            // Handle response
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'An error occurred while editing the organization.');

            navigate(`/orgs`);

        } catch (err: any) {
            set_error(err.message);
        } finally {
            set_submitting(false);
        }
    };

    
    return (
        <div className="new-org-page">
            <div className="new-org-form-card">
                <h1 className="new-org-header">Edit Organization</h1>
                <p className="new-org-subtitle">
                    Make changes to your organization here.
                </p>
                {error && <p className="error">{error}</p>}
                {!error && (
                    <form className="new-org-form" onSubmit={handleSubmit}>
                        <div className="section">
                            <label htmlFor="new-org-title-input" className="input-label">Organization Title</label>
                            <input 
                                id="new-org-title-input" 
                                className="title-input"
                                type="text"
                                placeholder="Enter organization title"
                                value={title}
                                onChange={(e) => set_title(e.target.value)}
                                required
                            />
                        </div>
                        <div className="section">
                            <label htmlFor="new-org-about-input" className="input-label">About</label>
                            <textarea className="about-input"
                                id="new-org-about-input"
                                placeholder="Enter organization description"
                                value={about}
                                maxLength={200}
                                onChange={(e) => set_about(e.target.value)}
                                required
                            />
                        </div>
                        <div className="section">
                            <label htmlFor="edit-org-type-select" className="input-label">Organization Type</label>
                            <select
                                id="edit-org-type-select"
                                className="type-select"
                                value={org_type}
                                onChange={(e) => set_org_type(e.target.value)}
                            >
                                <option value="">-- Select a type (optional) --</option>
                                <option value="Family">Family</option>
                                <option value="Travel agency">Travel agency</option>
                                <option value="School">School</option>
                                <option value="Club">Club</option>
                            </select>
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
};