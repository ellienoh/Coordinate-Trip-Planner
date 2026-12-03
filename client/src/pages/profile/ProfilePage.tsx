import { useEffect, useState } from "react";
import { API_BASE } from "@/config";
import styles from "./ProfilePage.module.css";
import type { Profile } from "@/types/Profile";
import ProfileEditForm from "@/components/ProfileEditForm";
import Avatar from "@/components/Avatar";
import DeleteAccountModal from "@/components/DeleteAccountModal";
import WishlistSection from "@/components/WishlistSection";
import PrivacySection from "@/components/PrivacySection";
import NotificationPreferencesSection from "@/components/NotificationPreferencesSection";

export default function ProfilePage() {
    const [profile, set_profile] = useState<Profile | null>(null);
    const [error, set_error] = useState("");
    const [editing, set_editing] = useState(false);
    const [deleting, set_deleting] = useState(false);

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

    if (editing) {
        return (
            <div className={styles.profile_page}>
                <div className={styles.profile_card}>
                    <ProfileEditForm
                        profile={profile}
                        on_cancel={() => set_editing(false)}
                        on_saved={updated => {
                            set_profile(updated);
                            set_editing(false);
                        }}
                    />
                </div>
            </div>
        );
    }

    return (
        <div className={styles.profile_page}>
            <div className={styles.profile_card}>
                <Avatar name={profile.username} src={profile.profile_picture_url} />
                <h1>{profile.display_name }</h1>
                <p>@{profile.username}</p>
                <p>{profile.email}</p>
                <div className={styles.bio}>
                    <p className={styles.bio}>{profile.biography || "No bio yet."}</p>
                </div>
                <p>{profile.is_public ? "Public profile" : "Private profile"}</p>
                <WishlistSection />
                <PrivacySection
                    initial_dm_privacy={profile.dm_privacy}
                    initial_friends_list_visibility={profile.friends_list_visibility}
                />
                <NotificationPreferencesSection
                    initial_notif_preference={profile.notif_preference}
                    email={profile.email}
                />
                <button className="submit-button" onClick={() => set_editing(true)}>
                    Edit Profile
                </button>
                <button className="submit-button" onClick={() => set_deleting(true)}>
                    Delete Account
                </button>
                {deleting && (
                    <DeleteAccountModal on_cancel={() => set_deleting(false)} />
                )}
            </div>
        </div>
    );
}