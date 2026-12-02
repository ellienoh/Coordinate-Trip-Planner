import { useState, useEffect } from "react";
import { API_BASE } from "@/config";
import { useNavigate } from "react-router";
import ConfirmTransferOwnerModal from "@/components/ConfirmTransferOwnerModal";
import styles from "./OrgMembersPage.module.css";
import Avatar from "@/components/Avatar";

type Org_Member = {
    id: number;
    username: string;
    display_name: string;
    profile_picture_url?: string | null;
    role: string;
};

export default function OrgMembersPage() {
    const navigate = useNavigate();
    const [my_id, set_my_id] = useState<number | null>(null);
    const [owner, set_owner] = useState<Org_Member | null>(null);
    const [members, set_members] = useState<Org_Member[]>([]);
    const [organizers, set_organizers] = useState<Org_Member[]>([]);
    const [will_transfer, set_will_transfer] = useState(false);
    const [user_to_transfer, set_user_to_transfer] = useState<Org_Member | null>(null);
    const [invitations, set_invitations] = useState<Org_Member[]>([]);
    const [can_manage, set_can_manage] = useState(false);
    const [action_error, set_action_error] = useState<string | null>(null);
    const [loading, set_loading] = useState(true);
    const [error, set_error] = useState<string | null>(null);
    const [invite_username, set_invite_username] = useState("");
    const org_id = window.location.pathname.split('/')[2];

    useEffect(() => {
        async function fetchMembers() {
            try {
                const res1 = await fetch(`${API_BASE}/api/auth/me`, { credentials: 'include' });
                const data1 = await res1.json();
                set_my_id(data1.id);

                const res2 = await fetch(`${API_BASE}/api/orgs/${org_id}`, { credentials: 'include' });
                const data2 = await res2.json();
                if (!res2.ok) throw new Error(data2.error || 'An error occured while fetching organization members.');
                set_owner(data2.owner);
                set_members(data2.members);
                set_organizers(data2.organizers);

                // The owner and organizers can invite and remove people
                const is_manager = data1.id === data2.owner.id
                    || data2.organizers.some((o: Org_Member) => o.id === data1.id);
                set_can_manage(is_manager);
                if (is_manager) {
                    const res3 = await fetch(`${API_BASE}/api/orgs/${org_id}/invitations`, { credentials: 'include' });
                    const data3 = await res3.json();
                    if (res3.ok) set_invitations(data3.invitations);
                }
            }
            catch (err) {
                set_error('Could not load members.');
                console.error(err);
            }
            finally {
                set_loading(false);
            }
        }
        fetchMembers();
    }, [org_id]);

    // This will reset when exiting from the members tab, as this is temporary
    async function handlePromoteToOrganizer(memberId: number) {
        try {
            const res = await fetch(`${API_BASE}/api/orgs/${org_id}/promote/${memberId}`, { method: 'POST', credentials: 'include' });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Could not promote member to organizer.');
            // Update the members and organizers state accordingly
            set_members(prevMembers => prevMembers.filter(member => member.id !== memberId));
            const promotedMember = members.find(member => member.id === memberId);
            if (promotedMember) {
                set_organizers(prevOrganizers => [...prevOrganizers, { ...promotedMember, role: 'organizer' }]);
            }
        } catch (error) {
            console.error(error);
        }
        
    }

    // This will reset when exiting from the members tab, as this is temporary
    async function handleDemoteToMember(organizerId: number) {
        try {
            const res = await fetch(`${API_BASE}/api/orgs/${org_id}/demote/${organizerId}`, { method: 'POST', credentials: 'include' });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Could not demote organizer to member.');
            // Update the members and organizers state accordingly
            set_organizers(prevOrganizers => prevOrganizers.filter(organizer => organizer.id !== organizerId));
            const demotedOrganizer = organizers.find(organizer => organizer.id === organizerId);
            if (demotedOrganizer) {
                set_members(prevMembers => [...prevMembers, { ...demotedOrganizer, role: 'member' }]);
            }
        }
        catch (error) {
            console.error(error);
        }
    }

    async function handleRemoveMember(userId: number) {
        set_action_error(null);
        try {
            const res = await fetch(`${API_BASE}/api/orgs/${org_id}/remove/${userId}`, { method: 'POST', credentials: 'include' });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Could not remove member.');
            set_members(prevMembers => prevMembers.filter(member => member.id !== userId));
            set_organizers(prevOrganizers => prevOrganizers.filter(organizer => organizer.id !== userId));
        } catch (error) {
            set_action_error(error instanceof Error ? error.message : 'Could not remove member.');
        }
    }

    async function handleInvite(e: React.FormEvent) {
        e.preventDefault();
        set_action_error(null);
        try {
            const res = await fetch(`${API_BASE}/api/orgs/${org_id}/invite`, {
                method: 'POST',
                credentials: 'include',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username: invite_username }),
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Could not send invitation.');
            set_invitations(prevInvitations => [...prevInvitations, { id: data.id, username: data.username, display_name: data.display_name, profile_picture_url: data.profile_picture_url, role: 'member' }]);
            set_invite_username("");
        } catch (error) {
            set_action_error(error instanceof Error ? error.message : 'Could not send invitation.');
        }
    }

    async function handleCancelInvite(userId: number) {
        set_action_error(null);
        try {
            const res = await fetch(`${API_BASE}/api/orgs/${org_id}/cancel_invite/${userId}`, { method: 'POST', credentials: 'include' });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Could not cancel invitation.');
            set_invitations(prevInvitations => prevInvitations.filter(invitation => invitation.id !== userId));
        } catch (error) {
            set_action_error(error instanceof Error ? error.message : 'Could not cancel invitation.');
        }
    }

    async function handleTransferOwnership(newOwnerId: number) {
        try {
            const res = await fetch(`${API_BASE}/api/orgs/${org_id}/transfer/${newOwnerId}`, { method: 'POST', credentials: 'include' });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Could not transfer ownership.');

            // current owner is now an organizer, and the new owner is now the owner
            const newOwner = organizers.find(organizer => organizer.id === newOwnerId);
            if (newOwner) {
                set_owner(newOwner);
                set_organizers(prevOrganizers => prevOrganizers.filter(organizer => organizer.id !== newOwnerId));
                if (owner) {
                    set_organizers(prevOrganizers => [...prevOrganizers, { ...owner, role: 'organizer' }]);
                }

            }
            set_will_transfer(false);
            set_user_to_transfer(null);
            navigate(`/my-orgs`);
        } catch (error) {
            console.error(error);
        }
    }

    return (
        <div>
            {loading && <p>Loading members...</p>}
            {error && <p>{error}</p>}
            {!loading && !error && (
                <div className="member-list">
                    {can_manage && (
                        <>
                        <form className={styles.invite_form} onSubmit={handleInvite}>
                            <input
                                type="text"
                                placeholder="Username to invite"
                                value={invite_username}
                                onChange={(e) => set_invite_username(e.target.value)}
                            />
                            <button className={styles.invite_button} type="submit">Invite</button>
                        </form>
                        {invitations.length > 0 &&
                            <div className={styles.pending_invitations}>
                                <h4>Pending Invitations</h4>
                                {invitations.map((invitation) => (
                                    <div className="invitation-div" key={invitation.id}>
                                        <div className={styles.member_info}>
                                            <Avatar name={invitation.display_name} size={75} src={invitation.profile_picture_url} />
                                            <div className={styles.member_details}>
                                                <div className={styles.member_header}>
                                                    <h5 className={styles.member_display_name}>{invitation.display_name}</h5>
                                                </div>
                                                <p className={styles.member_username}>@{invitation.username}</p>
                                            </div>
                                            <button className={styles.cancel_button} onClick={() => { handleCancelInvite(invitation.id); }}>
                                                Cancel
                                            </button>
                                        </div>
                                    </div>
                                ))}
                                <hr className={styles.divider} />
                            </div>
                        }
                        </>
                    )}
                    {action_error && <p className="action-error">{action_error}</p>}
                    {owner && 
                        <div className="owner-div">
                            <div className={styles.member_info}>
                                <Avatar name={owner.display_name} size={75} src={owner.profile_picture_url} />
                                <div className={styles.member_details}>
                                    <div className={styles.member_header}>
                                        <h5 className={styles.member_display_name}>{owner.display_name}</h5>
                                        <div className="member-role owner">
                                            <h5>Owner</h5>
                                        </div>
                                    </div>
                                    <p className={styles.member_username}>@{owner.username}</p>
                                </div>
                            </div>
                        </div>}
                    {organizers.map((member) => (
                        <div className="organizer-div" key={member.id}>
                            <div className={styles.member_info}>
                                <div className={styles.member_header}>
                                    <Avatar name={member.username} size={75} src={member.profile_picture_url} />
                                    <div className={styles.member_details}>
                                        <div className={styles.member_header}>
                                            <h5 className={styles.member_display_name}>{member.display_name}</h5>
                                            <div className="member-role organizer">
                                                <h5>Organizer</h5>
                                            </div>
                                        </div>
                                        <p className={styles.member_username}>@{member.username}</p>
                                    </div>
                                </div>
                            </div>
                            <div className={styles.member_buttons}>
                                { my_id === owner?.id && (
                                    <>
                                        <button className={styles.demote_button} onClick={() => { handleDemoteToMember(member.id); }}>
                                            Demote
                                        </button>
                                        <button className={styles.transfer_button} onClick={() => { set_will_transfer(true); set_user_to_transfer(member); }}>
                                            Transfer Ownership
                                        </button>
                                        <button className={styles.remove_button} onClick={() => { handleRemoveMember(member.id); }}>
                                            Remove
                                        </button>
                                    </>
                                )
                                }
                            </div>
                        </div>
                    ))}
                    {members.map((member) => (
                        <div className="member-div" key={member.id}>
                            <div className={styles.member_info}>
                                <div className={styles.member_header}>
                                    <Avatar name={member.username} size={75} src={member.profile_picture_url} />
                                    <div className={styles.member_details}>
                                        <div className={styles.member_header}>
                                            <h5 className={styles.member_display_name}>{member.display_name}</h5>
                                            <div className="member-role member-badge">
                                                <h5>Member</h5>
                                            </div>
                                        </div>
                                        <p className={styles.member_username}>@{member.username}</p>
                                    </div>
                                </div>
                            </div>                                    
                            <div className={styles.member_buttons}>
                                { my_id === owner?.id && (
                                    <button className={styles.promote_button} onClick={() => { handlePromoteToOrganizer(member.id); }}>
                                        Promote
                                    </button>
                                )}
                                { can_manage && (
                                    <button className={styles.remove_button} onClick={() => { handleRemoveMember(member.id); }}>
                                        Remove
                                    </button>
                                )}
                            </div>
                        </div>
                    ))}
                </div>
            )}
            <ConfirmTransferOwnerModal
                will_transfer={will_transfer}
                user_to_transfer={user_to_transfer?.username || ""}
                saving={false}
                on_no={() => { set_will_transfer(false); set_user_to_transfer(null); }}
                on_yes={() => { handleTransferOwnership(user_to_transfer?.id || -1); }}
            />
        </div>
    );
};