import { Link, NavLink, Outlet } from "react-router";
import styles from "./TripLayout.module.css";

export default function TripLayout() {
	return (
		<div className={styles.layout}>
			<Link to="/trips" className={styles.back}>← Back to Trips</Link>
			<nav className={styles.tabs}>
				<NavLink to="." end>Details</NavLink>
				<NavLink to="itinerary">Itinerary</NavLink>
				<NavLink to="availability">Availability</NavLink>
			</nav>

			<Outlet />
		</div>
	);
}