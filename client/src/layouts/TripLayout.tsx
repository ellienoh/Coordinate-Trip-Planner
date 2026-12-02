import { Link, NavLink, Outlet, useLocation } from "react-router";
import styles from "./TripLayout.module.css";

export default function TripLayout() {
	const location = useLocation();
	const back_to = typeof location.state?.back_to === "string"
		? location.state.back_to
		: "/trips";

	return (
		<div className={styles.layout}>
			<Link to={back_to} className={styles.back}>← Back to Trips</Link>
			<nav className={styles.tabs}>
				<NavLink to="." end state={{ back_to }}>Details</NavLink>
				<NavLink to="itinerary" state={{ back_to }}>Itinerary</NavLink>
				<NavLink to="availability" state={{ back_to }}>Availability</NavLink>
				<NavLink to="expenses" state={{ back_to }}>Expenses</NavLink>
			</nav>

			<Outlet />
		</div>
	);
}