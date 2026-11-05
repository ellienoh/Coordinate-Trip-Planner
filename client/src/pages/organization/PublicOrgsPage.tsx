import {useEffect, useState} from "react";
import {useNavigate} from "react-router";
import { API_BASE } from "@/config";
import type { Organization } from "@/types/Organization";
import ViewPublicOrgModal from "@/components/ViewPublicOrgModal";

export default function PublicOrgsPage() {
    const navigate = useNavigate();
    const [public_orgs, set_public_orgs] = useState<Organization[]>([]);
    const [owned_orgs, set_owned_orgs] = useState<Organization[]>([]);
    const [member_orgs, set_member_orgs] = useState<Organization[]>([]);
    const [join_requests, set_join_requests] = useState<Organization[]>([]);
    const [loading, set_loading] = useState(true);
    const [error, set_error] = useState<string | null>(null);
    const [show_org, set_show_org] = useState(false);
    const [selected_org, set_selected_org] = useState<Organization | null>(null);
    const [search_text, set_search_text] = useState("");
    const [active_search, set_active_search] = useState("");

    useEffect(() => {
        async function loadOrgs() {
            try {
                const res = await fetch(`${API_BASE}/api/orgs/public_orgs`, { credentials: "include" });
                const data = await res.json();
                if (!res.ok) throw new Error(data.error || 'Could not load organizations.');
                set_public_orgs(data);
                const owned_res = await fetch(`${API_BASE}/api/orgs/owned_orgs`, { credentials: "include" });
                const owned_data = await owned_res.json();
                if (!owned_res.ok) throw new Error(owned_data.error || 'Could not load your organizations.');
                set_owned_orgs(owned_data.active);
                const member_res = await fetch(`${API_BASE}/api/orgs/member_orgs`, { credentials: "include" });
                const member_data = await member_res.json();
                if (!member_res.ok) throw new Error(member_data.error || 'Could not load your member organizations.');
                set_member_orgs(member_data.active);
                const request_res = await fetch(`${API_BASE}/api/orgs/my_join_requests`, { credentials: "include" });
                const request_data = await request_res.json();
                if (!request_res.ok) throw new Error(request_data.error || 'Could not load your join requests.');
                set_join_requests(request_data.join_requests);
            } catch (err) {
                set_error(err instanceof Error ? err.message : 'Something went wrong.');
            } finally {
                set_loading(false);
            }
        }
        loadOrgs();
    }, []);

    async function refreshJoinRequests() {
        const res = await fetch(`${API_BASE}/api/orgs/my_join_requests`, { credentials: 'include' });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || 'Could not load your join requests.');
        set_join_requests(data.join_requests);
    }

    async function handleJoinOrg(org_id: number) {
        set_error(null);
        try {
            const res = await fetch(`${API_BASE}/api/orgs/${org_id}/join`, {
                method: 'POST',
                credentials: 'include',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Could not join organization.');
            set_show_org(false);
            navigate(`/orgs/${org_id}`);
        } catch (err) {
            set_error(err instanceof Error ? err.message : 'Something went wrong.');
            set_show_org(false);
        }
    }

    async function handleRequestToJoin(org_id: number) {
        set_error(null);
        try {
            const res = await fetch(`${API_BASE}/api/orgs/${org_id}/request_to_join`, {
                method: 'POST',
                credentials: 'include',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Could not request to join organization.');
            await refreshJoinRequests();
        } catch (err) {
            set_error(err instanceof Error ? err.message : 'Something went wrong.');
        } finally {
            set_show_org(false);
        }
    }

    async function handleCancelJoinRequest(org_id: number) {
        set_error(null);
        try {
            const res = await fetch(`${API_BASE}/api/orgs/${org_id}/cancel_request`, {
                method: 'POST',
                credentials: 'include',
                headers: {
                    'Content-Type': 'application/json',
                },
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Could not cancel request to join organization.');
            await refreshJoinRequests();
        } catch (err) {
            set_error(err instanceof Error ? err.message : 'Something went wrong.');
        } finally {
            set_show_org(false);
        }
    }

    async function handleSearch(e: React.FormEvent) {
        e.preventDefault();
        set_error(null);
        const query = search_text.trim();
        try {
            const res = await fetch(`${API_BASE}/api/orgs/public_orgs?q=${encodeURIComponent(query)}`, { credentials: 'include' });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Could not search organizations.');
            set_public_orgs(data);
            set_active_search(query);
        } catch (err) {
            set_error(err instanceof Error ? err.message : 'Something went wrong.');
        }
    }

    return (

        <div className="org-menu-page">
            <h1 className="org-menu-title">Organizations</h1>

            <form className="org-search" onSubmit={handleSearch}>
                <input
                    type="text"
                    className="org-search-input"
                    placeholder="Search public organizations by name"
                    value={search_text}
                    onChange={(e) => set_search_text(e.target.value)}
                />
                <button className="org-search-button" type="submit">Search</button>
            </form>

            {loading && <p className="org-menu-loading">Loading...</p>}
            {error && <p className="org-menu-error">{error === "Authentication required" ? "Log in to view your organizations." : error}</p>}
            {!loading && !error && public_orgs.length === 0 && <p className="org-menu-empty">
                {active_search ? `No public organizations match "${active_search}".` : "No public organizations. Weird, right?!"}
            </p>}

            {join_requests.length > 0 && (
                <div className="org-invitations">
                    <h2>My pending join requests</h2>
                    {join_requests.map((item) => (
                        <div key={item.id} className="org-item">
                            <div className="org-item-details">
                                <h3 className="org-title">{item.title}</h3>
                            </div>
                            <div className="org-item-actions">
                                <button onClick={() => { handleCancelJoinRequest(item.id); }}>
                                    Cancel request
                                </button>
                            </div>
                        </div>
                    ))}
                </div>
            )}
            <div className="org-list">
                {public_orgs.map((item) => (
                    <div key={item.id} className="org-item">
                        <div className="org-item-details">
                            <div className="org-title-container">
                                <h2 className="org-title">{item.title}</h2>
                            </div>
                            <p className="org-about">{item.about}</p>
                        </div>
                        <div className="org-item-actions">
                            <button 
                                className="view-org-details-button" 
                                onClick={() => {set_selected_org(item); set_show_org(true); }}
                            >
                                View
                            </button>
                        </div>
                    </div>
                ))}
            </div>
            <ViewPublicOrgModal
                on_exit={() => set_show_org(false)}
                on_join={() => handleJoinOrg(selected_org?.id || 0)}
                on_request_to_join={() => handleRequestToJoin(selected_org?.id || 0)}
                on_cancel_request={() => handleCancelJoinRequest(selected_org?.id || 0)}
                saving={false}
                org_name={selected_org?.title || null}
                org_about={selected_org?.about || null}
                member_limit={selected_org?.member_limit || null}
                member_count={selected_org?.member_count || null}
                already_member={member_orgs.some((org) => org.id === selected_org?.id)}
                already_owner={owned_orgs.some((org) => org.id === selected_org?.id)}
                is_request_to_join={selected_org?.request_to_join || false}
                requesting_to_join={join_requests.some((org) => org.id === selected_org?.id)}
                show_org={show_org}
            />
        </div>
    );
}