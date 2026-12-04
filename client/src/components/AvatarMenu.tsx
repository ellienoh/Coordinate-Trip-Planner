import { useEffect, useState } from "react";
import { Dropdown } from "react-bootstrap";
import { useLocation, useNavigate } from "react-router";
import Avatar from "./Avatar";
import { API_BASE } from "../config";
import styles from "./AvatarMenu.module.css";

interface Me {
  username: string;
  profile_picture_url: string | null;
}

export default function AvatarMenu() {
  const navigate = useNavigate();
  const location = useLocation();
  const [me, set_me] = useState<Me | null>(null);

  // Refetch on navigation so the menu shows up right after logging in.
  useEffect(() => {
    let cancelled = false;

    async function loadMe() {
      try {
        const res = await fetch(`${API_BASE}/api/auth/me`, { credentials: "include" });
        const data = res.ok ? await res.json() : null;
        if (!cancelled) set_me(data);
      } catch {
        if (!cancelled) set_me(null);
      }
    }

    loadMe();
    return () => {
      cancelled = true;
    };
  }, [location.pathname]);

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

  if (!me) return null;

  return (
    <Dropdown align="end">
      <Dropdown.Toggle className={styles.avatar_toggle} aria-label="Account menu">
        <Avatar name={me.username} src={me.profile_picture_url} size={36} />
        <span className={styles.username}>{me.username}</span>
      </Dropdown.Toggle>

      <Dropdown.Menu>
        <Dropdown.Item onClick={() => navigate("/profile")}>Profile</Dropdown.Item>
        <Dropdown.Divider />
        <Dropdown.Item onClick={handleLogout}>Log out</Dropdown.Item>
      </Dropdown.Menu>
    </Dropdown>
  );
}