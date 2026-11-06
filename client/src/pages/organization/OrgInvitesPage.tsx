import { useState, useEffect } from "react";
import { API_BASE } from "@/config";
import { useNavigate } from "react-router";
import styles from "./OrgMembersPage.module.css";
import Avatar from "@/components/Avatar";

type Join_Request = {
    id: number;
    username: string;
    display_name: string;
    profile_picture_url: string | null;
};

export default function OrgInvitesPage() {
    const navigate = useNavigate();
    const [join_requests, set_join_requests] = useState<Join_Request[]>([]);
    const [member_limit, set_member_limit] = useState<number | null>(null);
    const [member_count, set_member_count] = useState<number | null>(null);
    const [loading, set_loading] = useState(true);
    const [error, set_error] = useState<string | null>(null);
    const org_id = window.location.pathname.split('/')[2];

    useEffect(() => {
        async function fetchMembers() {
            try {
                const res = await fetch(`${API_BASE}/api/orgs/${org_id}`, { credentials: 'include' });
                const data = await res.json();
                if (!res.ok) throw new Error(data.error || 'An error occured while fetching organization members.');
                set_join_requests(data.join_requests);
                set_member_limit(data.member_limit);
                set_member_count(data.member_count);
                console.log("join_requests:", data.join_requests);
            }
            catch (err) {
                set_error('Could not load join requests.');
                console.error(err);
            }
            finally {
                set_loading(false);
            }
        }
        fetchMembers();
    }, [org_id]);

    async function handleAcceptJoinRequest(user_id: number) {
        try {
            const res = await fetch(`${API_BASE}/api/orgs/${org_id}/accept_request/${user_id}`, { method: 'POST', credentials: 'include' });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Could not accept join request.');
            // Remove the accepted request from the state
            set_join_requests(prevRequests => prevRequests.filter(request => request.id !== user_id));
        }
        catch (error) {
            console.error(error);
        }
        finally {
            navigate(`/orgs/${org_id}/join-requests`);
        }
    }

    async function handleRejectJoinRequest(user_id: number) {
        try {
            const res = await fetch(`${API_BASE}/api/orgs/${org_id}/reject_request/${user_id}`, { method: 'POST', credentials: 'include' });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Could not reject join request.');
            // Remove the rejected request from the state
            set_join_requests(prevRequests => prevRequests.filter(request => request.id !== user_id));
        }
        catch (error) {
            console.error(error);
        }
        finally {
            navigate(`/orgs/${org_id}/join-requests`);
        }
    }

    return (
        <div>
            {loading && <p>Loading join requests...</p>}
            {error && <p>{error}</p>}
            {!loading && !error && (
                <div className="join-requests-list">
                    {member_limit === member_count && <p className="join-request-limit">Reached member limit, can't accept more members!</p>}
                    {join_requests.length > 0 ? (
                        join_requests.map((request) => (
                            <div className="join-request-div" key={request.id}>
                                <div className={styles.member_info}>
                                    <Avatar name={request.display_name} size={75} src={request.profile_picture_url} />
                                    <div className={styles.member_details}>
                                        <div className={styles.member_header}>
                                            <h5 className={styles.member_display_name}>{request.display_name}</h5>
                                        </div>
                                        <p className={styles.member_username}>@{request.username}</p>
                                    </div>
                                    {member_limit !== null && member_count !== null && member_count < member_limit && (
                                        <button className={styles.join_request_accept} onClick={() => handleAcceptJoinRequest(request.id)}>Accept</button>
                                    )}
                                    <button className={styles.join_request_reject} onClick={() => handleRejectJoinRequest(request.id)}>Reject</button>
                                </div>
                            </div>
                        ))
                    ) : (
                        <p>No join requests found.</p>
                    )}
                </div>
            )}
        </div>
    );
};