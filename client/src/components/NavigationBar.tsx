import "bootstrap/dist/css/bootstrap.min.css";
import { useState, useEffect } from "react";
import { NavLink, useLocation } from "react-router";
import logo from "../assets/CoordinateLogoWhite.png";
import { API_BASE } from "../config";
import AvatarMenu from "./AvatarMenu";
import { MessageCircle } from "lucide-react";
import { useTotalUnread } from "@/hooks/useTotalUnread";

export default function NavigationBar() {
  const [pending_count, set_pending_count] = useState(0);
  const [is_admin, set_is_admin] = useState(false);
  const unread_messages = useTotalUnread();
  const { pathname } = useLocation();
  const on_social_page = pathname === "/friends" || pathname === "/search";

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

    async function fetchAdminStatus() {
      try {
        const res = await fetch(`${API_BASE}/api/bug-reports/is_admin`, {
          credentials: "include",
        });
        if (res.ok) {
          const data = await res.json();
          set_is_admin(data.is_admin === true);
        }
      } catch {
        // silently fail — admin link is best-effort
      }
    }

    fetchPending();
    fetchAdminStatus();
    window.addEventListener("focus", fetchPending);
    window.addEventListener("friend-request-changed", fetchPending);
    return () => {
      window.removeEventListener("focus", fetchPending);
      window.removeEventListener("friend-request-changed", fetchPending);
    };
  }, []);

  return (
    <nav className="app-navbar">
      <NavLink to="/" className="brand">
        <img src={logo} alt="Coordinate Logo" className="brand-logo" />
      </NavLink>
      <div className="nav-links">
        <NavLink to="home" end>Home</NavLink>
        <NavLink to="faq" end>FAQ</NavLink>
        <NavLink to="report-bug" end>Report a Bug</NavLink>
        <NavLink to="trips">Trips</NavLink>
        <NavLink to="/friends" className={on_social_page ? "active" : ""}>
          Friends
          {pending_count > 0 && (
            <span className="nav-badge">{pending_count}</span>
          )}
        </NavLink>
        <NavLink to="/trip-search">Find Trips</NavLink>
        <NavLink to="/public-orgs">Discover Organizations</NavLink>
        <NavLink to="/my-orgs">My Organizations</NavLink>
        <NavLink to="/invitations">Invitations</NavLink>
        <NavLink to="/notifications">Notifications</NavLink>
        {is_admin && <NavLink to="/admin">Admin Dashboard</NavLink>}
        <NavLink
          to="/messages"
          aria-label={unread_messages ? `Messages, ${unread_messages} unread` : "Messages"}
          title="Messages"
        >
          <MessageCircle size={22} />
          {unread_messages > 0 && (
            <span className="nav-badge">{unread_messages > 99 ? "99+" : unread_messages}</span>
          )}
        </NavLink>
      </div>

      <div className="nav-actions">
        {/* you can put testing links in this dropdown to see your page */}
        {/*
        <NavDropdown title="Testing" align="end">
          <NavDropdown.Item as={NavLink} to="/login">Login</NavDropdown.Item>
          <NavDropdown.Item as={NavLink} to="/signup">Sign Up</NavDropdown.Item>
          <NavDropdown.Item as={NavLink} to="/profile">Profile</NavDropdown.Item>
          <NavDropdown.Item onClick={handleLogout}>Log out</NavDropdown.Item>        
        </NavDropdown>
        */}
        <AvatarMenu />
      </div>
    </nav>
  );
}