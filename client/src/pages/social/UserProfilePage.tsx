import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";
import { API_BASE } from "@/config";
import Avatar from "@/components/Avatar";
import styles from "../profile/ProfilePage.module.css";

interface PublicProfile {
    username: string;
    display_name: string;
    profile_picture_url: string | null;
    biography: string | null;
    is_public: boolean;
}

export default function UserProfilePage() {
    const { username } = useParams();
    const [profile, set_profile] = useState<PublicProfile | null>(null);
    const [error, set_error] = useState("");
    const [is_blocked, set_is_blocked] = useState(false);
    const [block_error, set_block_error] = useState("");

    useEffect(() => {
        set_profile(null);
        set_error("");
        fetch(`${API_BASE}/api/users/${encodeURIComponent(username ?? "")}`, {
            credentials: "include",
        })
            .then(res => res.json().then(data => ({ res, data })))
            .then(({ res, data }) => {
                if (!res.ok) throw new Error(data.error || "Couldn't load this profile.");
                set_profile(data);
            })
            .catch(err => set_error(err.message));
    }, [username]);

    useEffect(() => {
        fetch(`${API_BASE}/api/blocks`, { credentials: "include" })
            .then(res => res.json())
            .then(data => {
                const names = (data.blocked ?? []).map((u: { username: string }) => u.username);
                set_is_blocked(names.includes(username ?? ""));
            })
            .catch(() => {});
    }, [username]);

    async function toggle_block() {
        set_block_error("");
        const name = encodeURIComponent(username ?? "");
        const res = await fetch(is_blocked ? `${API_BASE}/api/blocks/${name}` : `${API_BASE}/api/blocks`, {
            method: is_blocked ? "DELETE" : "POST",
            headers: { "Content-Type": "application/json" },
            credentials: "include",
            body: is_blocked ? undefined : JSON.stringify({ username }),
        });
        if (!res.ok) {
            const data = await res.json().catch(() => ({}));
            set_block_error(data.error || "Something went wrong.");
            return;
        }
        set_is_blocked(!is_blocked);
    }

    if (error) return <p>{error}</p>;
    if (!profile) return <p>Loading…</p>;

    return (
        <div className={styles.profile_page}>
            <div className={styles.profile_card}>
                <Avatar name={profile.username} src={profile.profile_picture_url} />
                <h1>{profile.display_name}</h1>
                <p>@{profile.username}</p>
                {profile.is_public ? (
                    <div className={styles.bio}>
                        <p className={styles.bio}>{profile.biography || "No bio yet."}</p>
                    </div>
                ) : (
                    <p>This profile is private.</p>
                )}
                <button type="button" onClick={toggle_block}>
                    {is_blocked ? "Unblock" : "Block"}
                </button>
                {block_error && <p>{block_error}</p>}
                <Link to="/search">Back to search</Link>
            </div>
        </div>
    );
}