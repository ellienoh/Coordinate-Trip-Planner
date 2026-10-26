import { Link, NavLink, Outlet } from "react-router";
import styles from "./TripLayout.module.css";
import { useEffect, useState } from "react";

export default function OrgLayout() {
    const [org_title, set_org_title] = useState<string | null>(null);
    const [org_about, set_org_about] = useState<string | null>(null);
    const [loading, set_loading] = useState(true);
    const [error, set_error] = useState<string | null>(null);
    const org_id = window.location.pathname.split('/')[2];

    useEffect(() => {
        async function fetchOrgName() {
            try {
                const res = await fetch(`/api/orgs/${org_id}`);
                const data = await res.json();
                if (!res.ok) throw new Error(data.error || 'Could not load organization.');
                set_org_title(data.title);
                set_org_about(data.about);
            } catch (err) {
                set_error('Could not load organization.');
                console.error(err);
            } finally {
                set_loading(false);
            }
        }
        fetchOrgName();
    }, []);

	return (
		<div className={styles.layout}>
			<Link to="/orgs" className={styles.back}>← Back to Trips</Link>
            {loading && <p>Loading organization...</p>}
            {error && <p>{error}</p>}
            {org_title && (<h1 className={styles.title}>{org_title}</h1>)}
            {org_about && <p>{org_about}</p>}
            {/* TODO: change the nav tabs later */}
			<nav className={styles.tabs}>
                <NavLink to="." end>Details</NavLink>
				<NavLink to="./members" end>Members</NavLink>
			</nav>

			<Outlet />
		</div>
	);
}