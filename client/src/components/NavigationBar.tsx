import "bootstrap/dist/css/bootstrap.min.css";
import { useState, useEffect } from "react";
import { NavDropdown } from "react-bootstrap";
import { NavLink, useNavigate } from "react-router";
import logo from "../assets/CoordinateLogoWhite.png";
import { API_BASE } from "../config";

export default function NavigationBar() {
  const navigate = useNavigate();
  const [pending_count, set_pending_count] = useState(0);

  useEffect(() => {
    async function fetchPending() {
      try {
        const res = await fetch(`${API_BASE}/api/friend-requests/incoming`, {
          credentials: "include",
        });
        if (res.ok) {
          const data = await res.json();
          set_pending_count(data.requests.length);
        }
      } catch {
        // silently fail — badge is best-effort
      }
    }

    fetchPending();
    window.addEventListener("focus", fetchPending);
    window.addEventListener("friend-request-changed", fetchPending);
    return () => {
      window.removeEventListener("focus", fetchPending);
      window.removeEventListener("friend-request-changed", fetchPending);
    };
  }, []);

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
        <NavLink to="home" end>Home</NavLink>
        <NavLink to="faq" end>FAQ</NavLink>
        <NavLink to="trips">Trips</NavLink>
        <NavLink to="/friends" end>
          Friends
          {pending_count > 0 && (
            <span className="nav-badge">{pending_count}</span>
          )}
        </NavLink>
        <NavLink to="/orgs">Organizations</NavLink>
        <NavLink to="/invitations">Invitations</NavLink>
      </div>

      <div className="nav-actions">
        {/* you can put testing links in this dropdown to see your page */}
        <NavDropdown title="Testing" align="end">
          <NavDropdown.Item as={NavLink} to="/login">Login</NavDropdown.Item>
          <NavDropdown.Item as={NavLink} to="/signup">Sign Up</NavDropdown.Item>
          <NavDropdown.Item as={NavLink} to="/trips/:trip_id/invite">Trip Invite</NavDropdown.Item>
          <NavDropdown.Item onClick={handleLogout}>Log out</NavDropdown.Item>        </NavDropdown>
        <div className="avatar" />
      </div>
    </nav>
  );
}