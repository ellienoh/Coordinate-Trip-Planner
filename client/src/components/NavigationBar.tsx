import "bootstrap/dist/css/bootstrap.min.css";
import { NavDropdown} from "react-bootstrap";
import { NavLink } from "react-router";
import logo from "../assets/CoordinateLogoWhite.png";

export default function NavigationBar() {
  return (
    <nav className="app-navbar">
      <NavLink to="/" className="brand">
        <img src={logo} alt="Coordinate Logo" className="brand-logo" />
      </NavLink>
      <div className="nav-links">
        <NavLink to="/" end>Home</NavLink>
        <NavLink to="/faq" end>FAQ</NavLink>
        <NavLink to="/trips">Trips</NavLink>
        <NavLink to="/friends" end>Friends</NavLink>
        <NavLink to="/organizations">Organizations</NavLink>
      </div>
            
      <div className="nav-actions">
      {/* you can put testing links in this dropdown to see your page */}
        <NavDropdown title="Testing" align="end">
          <NavDropdown.Item as={NavLink} to="/login">Login</NavDropdown.Item>
          <NavDropdown.Item as={NavLink} to="/signup">Sign Up</NavDropdown.Item>
          <NavDropdown.Item as={NavLink} to="/trips/:trip_id/invite">Trip Invite</NavDropdown.Item>
          <NavDropdown.Item as={NavLink} to="/new-trip">New Trip</NavDropdown.Item>
          <NavDropdown.Item as={NavLink} to="/trips/:trip_id/edit-trip">Edit Trip</NavDropdown.Item>
          <NavDropdown.Item as={NavLink} to="/trips/:trip_id">Trip Details</NavDropdown.Item>
          <NavDropdown.Item as={NavLink} to="/trips/:trip_id/itinerary">Itinerary View</NavDropdown.Item>
        </NavDropdown>
        <div className="avatar" />
      </div>
    </nav>
  );
}