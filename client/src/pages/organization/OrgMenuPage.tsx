import {useEffect, useState} from "react";
import {useNavigate} from "react-router";
import { API_BASE } from "@/config";
import ConfirmDeleteModal from "@/components/ConfirmDeleteModal";
import LeaveOrgModal from "@/components/LeaveOrgModal";
import type { Organization } from "@/types/Organization";
type Org_Invitation = {
    organization_id: number;
    title: string;
    inviter: string;
};

export default function OrgMenuPage() {
    const navigate = useNavigate();
    const [currentTab, setCurrentTab] = useState<'active-orgs' | 'archived-orgs'>('active-orgs');
    const [owned_orgs, set_owned_orgs] = useState<Organization[]>([]);
    const [member_orgs, set_member_orgs] = useState<Organization[]>([]);
    const [loading, set_loading] = useState(true);
    const [error, set_error] = useState<string | null>(null);
    const [will_delete, set_will_delete] = useState(false);
    const [will_leave, set_will_leave] = useState(false);
    const [pending_id, set_pending_id] = useState(0);
    const [invitations, set_invitations] = useState<Org_Invitation[]>([]);
    const [reload_count, set_reload_count] = useState(0);

    useEffect(() => {
        async function loadOrgs() {
            try {
                const res = await fetch(`${API_BASE}/api/orgs/owned_orgs`, { credentials: "include" });
                const data = await res.json();
                if (!res.ok) throw new Error(data.error || 'Could not load owned organizations.');
                const res2 = await fetch(`${API_BASE}/api/orgs/member_orgs`, { credentials: "include" });
                const data2 = await res2.json();
                if (!res2.ok) throw new Error(data2.error || 'Could not load member organizations.');
                set_member_orgs(data2.active);
                const res3 = await fetch(`${API_BASE}/api/orgs/my_invitations`, { credentials: "include" });
                const data3 = await res3.json();
                if (res3.ok) set_invitations(data3.invitations);
                if (currentTab === 'active-orgs') {
                    set_owned_orgs(data.active);
                } else {
                    set_owned_orgs(data.archived);
                }
            } catch (err) {
                set_error(err instanceof Error ? err.message : 'Something went wrong.');
            } finally {
                set_loading(false);
            }
        }
        loadOrgs();
    }, [currentTab, reload_count]);

    async function handleToggleArchiveOrg(orgId: number) {
        try {
            const res = await fetch(`${API_BASE}/api/orgs/${orgId}/archive`, { method: 'POST', credentials: "include" });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Could not archive organization.');
            if (data.success) {
                set_owned_orgs(prevOrgs => prevOrgs.filter(org => org.id !== orgId));
            } else {
                set_error(data.error || 'Could not archive organization.');
            }
        } catch (err) {
            set_error(err instanceof Error ? err.message : 'Something went wrong.');
        }
    }

    async function handleDeleteOrg(orgId: number) {
        try {
            const res = await fetch(`${API_BASE}/api/orgs/${orgId}`, { method: 'DELETE', credentials: "include" });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Could not delete organization.');
            if (data.success) {
                set_owned_orgs(prevOrgs => prevOrgs.filter(org => org.id !== orgId));
            } else {
                set_error(data.error || 'Could not delete organization.');
            }
        } catch (err) {
            set_error(err instanceof Error ? err.message : 'Something went wrong.');
        }
    }

    async function handleInviteResponse(orgId: number, action: 'accept_invite' | 'decline_invite') {
        try {
            const res = await fetch(`${API_BASE}/api/orgs/${orgId}/${action}`, { method: 'POST', credentials: "include" });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Could not answer the invitation.');
            set_invitations(prevInvitations => prevInvitations.filter(invitation => invitation.organization_id !== orgId));
            // Reload the lists so the new membership shows up
            set_reload_count(count => count + 1);
        } catch (err) {
            set_error(err instanceof Error ? err.message : 'Something went wrong.');
        }
    }

    async function handleLeaveOrg(orgId: number) {
        try {
            const res = await fetch(`${API_BASE}/api/orgs/${orgId}/leave`, { method: 'POST', credentials: "include" });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Could not leave organization.');
            if (data.success) {
                set_member_orgs(prevOrgs => prevOrgs.filter(org => org.id !== orgId));
            } else {
                set_error(data.error || 'Could not leave organization.');
            }
        } catch (err) {
            set_error(err instanceof Error ? err.message : 'Something went wrong.');
        }
    }

    
    return (

        <div className="org-menu-page">
            {!error && !loading && invitations.length > 0 && (
                <div className="org-invitations">
                    <h2>Invitations</h2>
                    {invitations.map((invitation) => (
                        <div key={invitation.organization_id} className="org-item">
                            <div className="org-item-details">
                                <h3 className="org-title">{invitation.title}</h3>
                                <p className="org-about">Invited by {invitation.inviter}</p>
                            </div>
                            <div className="org-item-actions">
                                <button onClick={() => { handleInviteResponse(invitation.organization_id, 'accept_invite'); }}>
                                    Accept
                                </button>
                                <button onClick={() => { handleInviteResponse(invitation.organization_id, 'decline_invite'); }}>
                                    Decline
                                </button>
                            </div>
                        </div>
                    ))}
                </div>
            )}
            <h2 className="org-menu-title">Organizations I Own</h2>
            
            {!error && !loading && (
                <div className="org-menu-controls">
                    <button className="create-new-org-button" onClick={() => navigate("/new-org")}>
                        Create a new organization!
                    </button>

                    <div className="org-dropdowns">
                        {/* TODO: add sorting in future
                        <div className="org-sort-controls">
                            <label htmlFor="sort-order-selector" className="sort-order-label">Sort By:</label>
                            <select
                                className="sort-order-selector"
                                id="sort-order-selector"
                                value={sortOrder}
                                onChange={(e) => setSortOrder(e.target.value as 'start_date' | 'alphabetical')}
                            >
                                <option value="start_date">Start Date</option>
                                <option value="alphabetical">Alphabetically</option>
                            </select>
                        </div> */}
                        <div className="org-tab-controls">
                            <label htmlFor="org-tab-selector" className="org-tab-label">View:</label>
                            <select 
                                className="org-tab-selector" 
                                id="org-tab-selector"
                                value={currentTab} 
                                onChange={(e) => setCurrentTab(e.target.value as 'active-orgs' | 'archived-orgs')}
                            >
                                <option value="active-orgs">Active Orgs</option>
                                <option value="archived-orgs">Archived Orgs</option>
                            </select>
                        </div>
                    </div>
                </div>
            )}

            {loading && <p className="org-menu-loading">Loading...</p>}
            {error && <p className="org-menu-error">{error === "Authentication required" ? "Log in to view your organizations." : error}</p>}
            {!loading && !error && owned_orgs.length === 0 && <p className="org-menu-empty">
                {currentTab === 'active-orgs' ? 'No active organizations.' : 'No archived organizations.'}
            </p>}

            <div className="org-list">
                {owned_orgs.map((item) => (
                    <div key={item.id} className="org-item-owner">
                        <div className="org-item-details">
                            <div className="org-title-container">
                                <h3 className="org-title">{item.title}</h3>
                                <h3 className="org-title-is-archived">{item.is_archived ? '(Archived)' : ''}</h3>
                            </div>
                            <p className="org-about">{item.about}</p>
                        </div>
                        <div className="org-item-actions">
                            <button className="view-org-details-button" onClick={() => {navigate(`/orgs/${item.id}`); }}>
                                View More
                            </button>
                            <button className="archive-button-owner" onClick={() => {handleToggleArchiveOrg(item.id); }}>
                                {item.is_archived ? 'Unarchive' : 'Archive'}
                            </button>
                            <button className="delete-button" onClick={() => {set_pending_id(item.id); set_will_delete(true); }}>
                                Delete
                            </button>
                        </div>
                    </div>
                ))}
            </div>

            <br />

            <h2>Memberships</h2>

            {loading && <p className="org-menu-loading">Loading...</p>}
            {error && <p className="org-menu-error">{error === "Authentication required" ? "Log in to view your organizations." : error}</p>}
            {!loading && !error && member_orgs.length === 0 && <p className="org-menu-empty">
                You are not a member of any organizations.
            </p>}
            
            <div className="org-list">
                {member_orgs.map((item) => (
                    <div key={item.id} className="org-item">
                        <div className="org-item-details">
                            <div className="org-title-container">
                                <h3 className="org-title">{item.title}</h3>
                            </div>
                            <p className="org-about">{item.about}</p>
                        </div>
                        <div className="org-item-actions">
                            <button className="view-org-details-button" onClick={() => {navigate(`/orgs/${item.id}`); }}>
                                View More
                            </button>
                            <button className="leave-button" onClick={() => {set_pending_id(item.id); set_will_leave(true); }}>
                                Leave Organization
                            </button>
                        </div>
                    </div>
                ))}
            </div>

            <ConfirmDeleteModal
                will_delete={will_delete}
                object="organization"
                saving={false}
                on_no={() => set_will_delete(false)}
                on_yes={() => {handleDeleteOrg(pending_id); set_will_delete(false);}}
            />

            <LeaveOrgModal
                will_leave={will_leave}
                saving={false}
                on_no={() => set_will_leave(false)}
                on_yes={() => {handleLeaveOrg(pending_id); set_will_leave(false);}}
            />
        </div>
    );
}