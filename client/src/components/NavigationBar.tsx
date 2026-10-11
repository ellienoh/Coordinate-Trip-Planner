import "bootstrap/dist/css/bootstrap.min.css";
import { NavDropdown} from "react-bootstrap";
import { NavLink, useNavigate} from "react-router";
import logo from "../assets/CoordinateLogoWhite.png";
import { API_BASE } from "../config";

export default function NavigationBar() {
  const navigate = useNavigate();

  async function handleLogout() {
        try {
            await fetch(`${API_BASE}/api/auth/logout`, {
                method: "POST",
                credentials: "include",
            });
        } finally {
            navigate("/");
            window.location.reload();
        }
    }

  return (
    <nav className="app-navbar">
      <NavLink to="/" className="brand">
        <img src={logo} alt="Coordinate Logo" className="brand-logo" />
      </NavLink>
      <div className="nav-links">
        <NavLink to="/" end>Home</NavLink>
        <NavLink to="/faq" end>FAQ</NavLink>
        <NavLink to="trips">Trips</NavLink>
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
<<<<<<< HEAD
          <NavDropdown.Item onClick={handleLogout}>Log out</NavDropdown.Item>        </NavDropdown>
=======
          <NavDropdown.Item as={NavLink} to="/trips/:trip_id/edit-trip">Edit Trip</NavDropdown.Item>
          <NavDropdown.Item as={NavLink} to="/trips/:trip_id">Trip Details</NavDropdown.Item>
          <NavDropdown.Item as={NavLink} to="/trips/:trip_id/itinerary">Itinerary View</NavDropdown.Item>
        </NavDropdown>
>>>>>>> e9c43cd (12: implemented initial itinview page with mock data)
        <div className="avatar" />
      </div>
    </nav>
  );
}