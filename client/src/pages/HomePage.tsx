import { useEffect, useState } from "react";
import { API_BASE } from "../config";
import type { User } from "../types/User";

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
        <div className="home-page">
            <h1>Welcome to the Home Page</h1>
            {user ? (
                <p>Logged in as {user.username} (id: {user.id})</p>
            ) : (
                <p>Not logged in.</p>
            )}
        </div>
    );
}