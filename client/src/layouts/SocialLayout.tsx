import { NavLink, Outlet } from "react-router";
import styles from "./SocialLayout.module.css";

export default function SocialLayout() {
  return (
    <div>
      <nav className={styles.tabs}>
        <NavLink to="/friends" end>My Friends</NavLink>
        <NavLink to="/search" end>Find Users</NavLink>
      </nav>
      <Outlet />
    </div>
  );
}