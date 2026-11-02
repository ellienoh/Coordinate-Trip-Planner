import { useState, useEffect } from "react";
import { useNavigate } from "react-router";
import { API_BASE } from "@/config";

export default function NewOrgPage() {
    const navigate = useNavigate();
    const [title, set_title] = useState('');
    const [about, set_about] = useState('');
    const [org_type, set_org_type] = useState('');
    const [is_public, set_is_public] = useState(false);
    const [member_limit, set_member_limit] = useState<number | null>(null);
    const [request_to_join, set_request_to_join] = useState(false);
    const [error, set_error] = useState<string | null>(null);
    const [submitting, set_submitting] = useState(false);

    const org_id = window.location.pathname.split('/')[2]; // Extract org_id from the URL

    useEffect(() => {
        async function checkAuth() {
            // Reset error when any of the form fields change
            set_error(null);
            try {
                // Fetch organization data from the server
                const [org_res, user_res] = await Promise.all([
                    fetch(`${API_BASE}/api/orgs/${org_id}`, { credentials: "include" }),
                    fetch(`${API_BASE}/api/auth/me`, { credentials: "include" }),
                ]);
                const data = await org_res.json();
                const user_data = await user_res.json();
                if (!org_res.ok) throw new Error(data.error || 'An error occurred while fetching the organization data.');
                if (!user_res.ok) throw new Error(user_data.error || 'An error occurred while fetching the current user data.');
                if (data.owner_id !== user_data.id) throw new Error('Only the owner has permission to edit this organization.');

                // Populate form fields with fetched data
                set_title(data.title);
                set_about(data.about);
                set_org_type(data.org_type ?? '');
                set_is_public(data.is_public);
                set_member_limit(data.member_limit ?? null);
                set_request_to_join(data.request_to_join);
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

        if (is_public == false || is_public == null) {
            set_request_to_join(false);
        }
        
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
                    is_public: is_public,
                    member_limit: member_limit,
                    request_to_join: request_to_join,
                }),
            });

            // Handle response
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'An error occurred while editing the organization.');

            navigate(`/orgs/${org_id}`);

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
                        <div className="section">
                            <label htmlFor="new-org-member-limit-input" className="input-label">Member Limit</label>
                            <input
                                id="new-org-member-limit-input"
                                className="member-limit-input"
                                type="number"
                                placeholder="Enter member limit"
                                value={member_limit !== null ? member_limit : ''}
                                onChange={(e) => set_member_limit(e.target.value ? parseInt(e.target.value) : null)}
                                min={2}
                                max={100}
                                required
                            />
                        </div>
                        <div className="section">
                            <label htmlFor="new-org-public-checkbox" className="input-label">Make public</label>
                            <input
                                id="new-org-public-checkbox"
                                className="public-checkbox"
                                type="checkbox"
                                checked={is_public}
                                onChange={(e) => set_is_public(e.target.checked)}
                            />
                            {is_public && (
                                <div className="request-to-join-section">
                                    <label htmlFor="new-org-request-to-join-dropdown" className="input-label">Require request to join</label>
                                    <select
                                        id="new-org-request-to-join-dropdown"
                                        className="request-to-join-dropdown"
                                        value={request_to_join ? "yes" : "no"}
                                        onChange={(e) => set_request_to_join(e.target.value === "yes")}
                                    >
                                        <option value="no">No</option>
                                        <option value="yes">Yes</option>
                                    </select>
                                </div>
                            )}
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