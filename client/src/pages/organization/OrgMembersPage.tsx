import { useState, useEffect } from "react";
import { API_BASE } from "@/config";
import ConfirmTransferOwnerModal from "@/components/ConfirmTransferOwnerModal";

type Org_Member = {
    id: number;
    username: string;
    role: string;
};

export default function OrgMembersPage() {
    const [owner, set_owner] = useState<Org_Member | null>(null);
    const [members, set_members] = useState<Org_Member[]>([]);
    const [organizers, set_organizers] = useState<Org_Member[]>([]);
    const [will_transfer, set_will_transfer] = useState(false);
    const [user_to_transfer, set_user_to_transfer] = useState<Org_Member | null>(null);
    const [loading, set_loading] = useState(true);
    const [error, set_error] = useState<string | null>(null);
    const org_id = window.location.pathname.split('/')[2];

    // Temporary data for testing
    const temp_members: Org_Member[] = [
        { id: 1, username: "user1", role: "member" },
        { id: 2, username: "user2", role: "member" },
        { id: 3, username: "user3", role: "member" },
    ];

    const temp_organizers: Org_Member[] = [
        { id: 4, username: "organizer1", role: "organizer" },
        { id: 5, username: "organizer2", role: "organizer" },
    ];

    useEffect(() => {
        async function fetchMembers() {
            try {
                const res = await fetch(`${API_BASE}/api/orgs/${org_id}`);
                const data = await res.json();
                if (!res.ok) throw new Error(data.error || 'An error occured while fetching organization members.');
                set_owner(data.owner);
                // set_members(data.members);
                // set_organizers(data.organizers);
                set_members(temp_members);
                set_organizers(temp_organizers);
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
    }, []);

    // TODO: implement when member joining is available
    // This will reset when exiting from the members tab, as this is temporary
    async function handlePromoteToOrganizer(memberId: number) {
        try {
            // const res = await fetch(`${API_BASE}/api/orgs/${org_id}/promote/${memberId}`, { method: 'POST' });
            // const data = await res.json();
            // if (!res.ok) throw new Error(data.error || 'Could not promote member to organizer.');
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

    // TODO: implement when member joining is available
    // This will reset when exiting from the members tab, as this is temporary
    async function handleDemoteToMember(organizerId: number) {
        try {
            // const res = await fetch(`${API_BASE}/api/orgs/${org_id}/demote/${organizerId}`, { method: 'POST' });
            // const data = await res.json();
            // if (!res.ok) throw new Error(data.error || 'Could not demote organizer to member.');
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
            // const res = await fetch(`${API_BASE}/api/orgs/${org_id}/transfer/${newOwnerId}`, { method: 'POST' });
            // const data = await res.json();
            // if (!res.ok) throw new Error(data.error || 'Could not transfer ownership.');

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
        } catch (error) {
            console.error(error);
        }
    }

    return (
        <div>
            {loading && <p>Loading members...</p>}
            {error && <p>{error}</p>}
            {!loading && !error && (
                <div className="members-list">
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
                                {/* TODO: only show buttons if you are the owner */}
                                <button className="demote-button" onClick={() => { handleDemoteToMember(member.id); }}>
                                   Demote
                                </button>
                                <button className="transfer-ownership-button" onClick={() => { set_will_transfer(true); set_user_to_transfer(member); }}>
                                    Transfer Ownership
                                </button>
                            </div>
                        </div>
                    ))}
                    {members.map((member) => (
                        <div className="member-div" key={member.id}>
                            <div className="member-info">
                                <h4 className="member-username">{member.username}</h4>
                            </div>
                            <div className="member-buttons">
                                {/* TODO: only show buttons if you are the owner */}                            
                                <button className="promote-button" onClick={() => { handlePromoteToOrganizer(member.id); }}>
                                    Promote
                                </button>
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