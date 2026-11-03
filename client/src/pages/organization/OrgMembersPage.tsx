import { useState, useEffect } from "react";
import { API_BASE } from "@/config";
import { useNavigate } from "react-router";
import ConfirmTransferOwnerModal from "@/components/ConfirmTransferOwnerModal";

type Org_Member = {
    id: number;
    username: string;
    role: string;
};

export default function OrgMembersPage() {
    const navigate = useNavigate();
    const [my_id, set_my_id] = useState<number | null>(null);
    const [owner, set_owner] = useState<Org_Member | null>(null);
    const [members, set_members] = useState<Org_Member[]>([]);
    const [organizers, set_organizers] = useState<Org_Member[]>([]);
    const [is_public, set_is_public] = useState(true);
    const [will_transfer, set_will_transfer] = useState(false);
    const [user_to_transfer, set_user_to_transfer] = useState<Org_Member | null>(null);
    const [loading, set_loading] = useState(true);
    const [error, set_error] = useState<string | null>(null);
    const [invite_username, set_invite_username] = useState("");
    const [invite_error, set_invite_error] = useState("");
    const [inviting, set_inviting] = useState(false);
    const org_id = window.location.pathname.split('/')[2];

    useEffect(() => {
        async function fetchMembers() {
            try {
                const res1 = await fetch(`${API_BASE}/api/auth/me`);
                const data1 = await res1.json();
                set_my_id(data1.id);

                const res2 = await fetch(`${API_BASE}/api/orgs/${org_id}`);
                const data2 = await res2.json();
                if (!res2.ok) throw new Error(data2.error || 'An error occured while fetching organization members.');
                set_owner(data2.owner);
                set_members(data2.members);
                set_organizers(data2.organizers);
                set_is_public(data2.is_public);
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
            const res = await fetch(`${API_BASE}/api/orgs/${org_id}/promote/${memberId}`, { method: 'POST' });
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
            const res = await fetch(`${API_BASE}/api/orgs/${org_id}/demote/${organizerId}`, { method: 'POST' });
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

    async function handleTransferOwnership(newOwnerId: number) {
        try {
            const res = await fetch(`${API_BASE}/api/orgs/${org_id}/transfer/${newOwnerId}`, { method: 'POST' });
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

    async function handleInvite(event: React.FormEvent<HTMLFormElement>) {
        event.preventDefault();
        set_inviting(true);
        set_invite_error("");
        try {
            const res = await fetch(`${API_BASE}/api/orgs/${org_id}/invitations`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                credentials: "include",
                body: JSON.stringify({ username: invite_username.trim() }),
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || "Could not send invitation.");
            set_invite_username("");
        } catch (err) {
            set_invite_error(err instanceof Error ? err.message : "Could not send invitation.");
        } finally {
            set_inviting(false);
        }
    }

    return (
        <div>
            {loading && <p>Loading members...</p>}
            {error && <p>{error}</p>}
            {!loading && !error && (
                <div className="members-list">
                    {!is_public && (my_id === owner?.id || organizers.some(member => member.id === my_id)) ? (
                        <form onSubmit={handleInvite}>
                            <label>
                                Invite user by username
                                <input
                                    value={invite_username}
                                    onChange={event => set_invite_username(event.target.value)}
                                    required
                                />
                            </label>
                            <button type="submit" disabled={inviting}>
                                {inviting ? "Sending..." : "Send Invitation"}
                            </button>
                            {invite_error && <p className="error">{invite_error}</p>}
                        </form>
                    ) : null}
                    {owner && 
                        <div className="owner-div">
                            <div className="member-info">
                                <h4 className="member-username">{owner.username}</h4>
                                <div className="member-role owner">
                                    <h5>Owner</h5>
                                </div>
                            </div>
                        </div>}
                    {organizers.map((member) => (
                        <div className="organizer-div" key={member.id}>
                            <div className="member-info">
                                <h4 className="member-username">{member.username}</h4>
                                <div className="member-role organizer">
                                    <h5>Organizer</h5>
                                </div>
                            </div>
                            <div className="member-buttons">
                                { my_id === owner?.id && (
                                    <>
                                        <button className="demote-button" onClick={() => { handleDemoteToMember(member.id); }}>
                                            Demote
                                        </button>
                                        <button className="transfer-button" onClick={() => { set_will_transfer(true); set_user_to_transfer(member); }}>
                                            Transfer Ownership
                                        </button>
                                    </>
                                )
                                }
                            </div>
                        </div>
                    ))}
                    {members.map((member) => (
                        <div className="member-div" key={member.id}>
                            <div className="member-info">
                                <h4 className="member-username">{member.username}</h4>
                            </div>
                            <div className="member-buttons">
                                { my_id === owner?.id && (
                                    <button className="promote-button" onClick={() => { handlePromoteToOrganizer(member.id); }}>
                                        Promote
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