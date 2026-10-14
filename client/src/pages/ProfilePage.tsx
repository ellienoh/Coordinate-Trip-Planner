import { useEffect, useState } from "react";
import { API_BASE } from "../config";
import styles from "./ProfilePage.module.css";

interface Profile {
    username: string;
    display_name: string;
    biography: string | null;
    profile_picture_url: string | null;
    is_public: boolean;
}

export default function ProfilePage() {
    const [profile, set_profile] = useState<Profile | null>(null);
    const [error, set_error] = useState("");

    useEffect(() => {
        fetch(`${API_BASE}/api/profile`, { credentials: "include" })
            .then(res => res.json().then(data => ({ res, data })))
            .then(({ res, data }) => {
                if (!res.ok) throw new Error(data.error || "Couldn't load your profile.");
                set_profile(data);
            })
            .catch(err => set_error(err.message));
    }, []);

    if (error) return <p>{error}</p>;
    if (!profile) return <p>Loading…</p>;

    return (
        <div className={styles.profile_page}>
            <div className={styles.profile_card}>
                {profile.profile_picture_url ? (
                    <img src={profile.profile_picture_url} alt="" className={styles.profile_picture} />
                ) : (
                    <div className={styles.avatar}>{profile.username[0].toUpperCase()}</div>
                )}
                <h1>{profile.display_name}</h1>
                <p>@{profile.username}</p>
                <p>{profile.biography || "No bio yet."}</p>
                <p>{profile.is_public ? "Public profile" : "Private profile"}</p>
            </div>
        </div>
    );
}