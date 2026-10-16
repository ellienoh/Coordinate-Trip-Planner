import { useEffect, useState } from "react";
import { API_BASE } from "../config";
import type { User } from "../types/User";
import styles from "./HomePage.module.css"
import UpcomingTrips from "../components/UpcomingTrips";

export default function HomePage() {
    const [user, set_user] = useState<User | null>(null);
    const [loading, set_loading] = useState(true);

    useEffect(() => {
        fetch(`${API_BASE}/api/auth/me`, { credentials: "include" })
            .then(res => (res.ok ? res.json() : null))
            .then(data => set_user(data))
            .catch(() => set_user(null))
            .finally(() => set_loading(false));
    }, []);

    if (loading) return <p>Loading…</p>;

    return (
        <div className={styles.home_page}>
            {user && <h1 className={styles.welcome_text}>Welcome, {user.username}</h1>}
            <section>
                <UpcomingTrips/>
            </section>
        </div>
    );
}