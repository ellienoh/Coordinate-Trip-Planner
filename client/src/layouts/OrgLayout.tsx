import { Link, NavLink, Outlet, useNavigate, useParams } from "react-router";
import styles from "./OrgLayout.module.css";
import { useEffect, useState } from "react";
import { API_BASE } from "@/config";

export default function OrgLayout() {
    const navigate = useNavigate();
    const { org_id = "" } = useParams();
    const [org_title, set_org_title] = useState<string | null>(null);
    const [org_about, set_org_about] = useState<string | null>(null);
    const [is_public, set_is_public] = useState(false);
    const [is_request_to_join, set_is_request_to_join] = useState(false);
    const [is_owner, set_is_owner] = useState(false);
    const [is_organizer, set_is_organizer] = useState(false);
    const [is_archived, set_is_archived] = useState(false);
    const [loading, set_loading] = useState(true);
    const [error, set_error] = useState<string | null>(null);

    useEffect(() => {
        async function fetchOrgName() {
            try {
                const [org_res, user_res] = await Promise.all([
                    fetch(`${API_BASE}/api/orgs/${org_id}`, { credentials: "include" }),
                    fetch(`${API_BASE}/api/auth/me`, { credentials: "include" }),
                ]);
                const data = await org_res.json();
                const user_data = await user_res.json();
                if (!org_res.ok) throw new Error(data.error || 'Could not load organization.');
                if (!user_res.ok) throw new Error(user_data.error || 'Could not load current user.');
                set_org_title(data.title);
                set_org_about(data.about);
                set_is_public(data.is_public);
                set_is_request_to_join(data.request_to_join);
                set_is_archived(data.is_archived);
                set_is_owner(data.owner_id === user_data.id);
                // organizer if the organizers attribute from org includes the current user
                set_is_organizer(data.organizers.some((org: any) => org.id === user_data.id));
                console.log("is_organizer:", data.organizers.some((org: any) => org.id === user_data.id));
                console.log("user_id:", user_data.id);
                console.log("organizers:", data.organizers);
                console.log("is_request_to_join:", data.request_to_join);
            } catch (err) {
                set_error('Could not load organization.');
                console.error(err);
            } finally {
                set_loading(false);
            }
        }
        fetchOrgName();
    }, [org_id]);

	return (
		<div className={styles.layout}>
			<Link to="/my-orgs" className={styles.back}>← Back to Trips</Link>
            {loading && <p>Loading organization...</p>}
            {error && <p>{error}</p>}
            {org_title && (
                <div className={styles.orgHeader}>
                    <div className={styles.titleContainer}>
                        <h1 className={styles.title}>{org_title}</h1>
                        {is_owner && (
                            <button onClick={() => navigate(`/orgs/${org_id}/edit-org`)} className={styles.editButton}>Edit Details</button>
                        )}
                    </div>
                    <p className={styles.about}>{org_about}</p>
                </div>
            )}
			<nav className={styles.tabs}>
                {/* TODO: add to organization details in future user stories */}
                <NavLink to="." end>Details</NavLink>
                <NavLink to="./trips" end>Trips</NavLink>
				<NavLink to="./members" end>Members</NavLink>
                <NavLink to="./chats" end>Chat Rooms</NavLink>
                {(is_owner || is_organizer) && is_request_to_join && is_public && <NavLink to="./join-requests" end>Join Requests</NavLink>}
			</nav>

			<Outlet context={{ is_owner, is_organizer, is_archived }} />
		</div>
	);
}