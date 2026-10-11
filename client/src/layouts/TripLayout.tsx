import { NavLink, Outlet, useParams } from "react-router";

export default function TripLayout() {
	return (
		<div>
			<nav className="trip-tabs">
				<NavLink to="../trips">View Trips</NavLink>
				<NavLink to=".">Details</NavLink>
				<NavLink to="itinerary">Itinerary</NavLink>
			</nav>

			<Outlet />
		</div>
	);
}