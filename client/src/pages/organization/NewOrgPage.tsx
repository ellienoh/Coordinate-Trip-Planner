import { useState, useEffect } from "react";
import { useNavigate } from "react-router";
import { API_BASE } from "@/config";
import { start_org_chat } from "@/api/chat";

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

        if (is_public == false || is_public == null) {
            set_request_to_join(false);
        }

        if (member_limit == null || member_limit < 2) {
            set_member_limit(2);
        }
        
        try {
            const res = await fetch(`${API_BASE}/api/orgs`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    title,
                    about: about,
                    org_type: org_type || null,
                    is_public: is_public,
                    member_limit: member_limit,
                    request_to_join: request_to_join,
                }),
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'An error occurred while creating the organization.');

            let org_id = data.id;
            const { channel_id } = await start_org_chat(org_id);

            navigate(`/messages?c=${channel_id}`);
            //navigate(`/my-orgs`);
            
        } catch (err: any) {
            set_error(err instanceof Error ? err.message : "Couldn't start the organization chat.");
        } finally {
            set_submitting(false);
        }

        

    };

    const title_max_length = 30;
    const about_max_length = 200;
    
    return (
        <div className="new-org-page">
            <div className="new-org-form-card">
                <h1 className="new-org-header">New Organization</h1>
                <p className="new-org-subtitle">
                    Create a new organization here, and choose your editing permissions.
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
                                maxLength={title_max_length}
                                required
                            />
                            <div className="char-count">{title.length}/{title_max_length}</div>
                        </div>
                        <div className="section">
                            <label htmlFor="new-org-about-input" className="input-label">About</label>
                            <textarea className="about-input"
                                id="new-org-about-input"
                                placeholder="Enter organization description"
                                value={about}
                                maxLength={about_max_length}
                                onChange={(e) => set_about(e.target.value)}
                                required
                            />
                            <div className="char-count">{about.length}/{about_max_length}</div>
                        </div>
                        <div className="section">
                            <label htmlFor="new-org-type-select" className="input-label">Organization Type</label>
                            <select
                                id="new-org-type-select"
                                className="dropdown"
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
                            <label htmlFor="new-org-member-limit-input" className="input-label">Member Limit (Max 100)</label>
                            <input
                                id="new-org-member-limit-input"
                                className="member-limit-input"
                                type="number"
                                placeholder="Enter member limit"
                                onChange={(e) => set_member_limit(e.target.value ? parseInt(e.target.value) : null)}
                                min={2}
                                max={100}
                                required
                            />
                        </div>
                        <div className="section">
                            <div className="checkbox-and-label">
                                <label htmlFor="new-org-public-checkbox" className="checkbox-label">Make public</label>
                                <input
                                    id="new-org-public-checkbox"
                                    className="checkbox"
                                    type="checkbox"
                                    checked={is_public}
                                    onChange={(e) => set_is_public(e.target.checked)}
                                />
                            </div>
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
                            {submitting ? "Loading..." : "Create Organization"}
                        </button>
                    </form>
                )}
            </div>
        </div>
    );
};