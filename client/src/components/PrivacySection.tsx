import { useEffect, useState } from "react";
import { API_BASE } from "@/config";

interface BlockedUser {
    username: string;
    display_name: string;
}

interface Props {
    initial_dm_privacy: string;
    initial_friends_list_visibility: string;
}

const DM_OPTIONS = [
    { value: "anyone", label: "Anyone" },
    { value: "mutual_friends", label: "Friends and mutual friends" },
    { value: "friends", label: "Only friends" },
    { value: "nobody", label: "No one" },
];

const FRIENDS_LIST_OPTIONS = [
    { value: "everyone", label: "Everyone" },
    { value: "friends", label: "Only friends" },
    { value: "nobody", label: "No one" },
];

export default function PrivacySection({ initial_dm_privacy, initial_friends_list_visibility }: Props) {
    const [dm_privacy, set_dm_privacy] = useState(initial_dm_privacy);
    const [friends_list_visibility, set_friends_list_visibility] = useState(initial_friends_list_visibility);
    const [blocked, set_blocked] = useState<BlockedUser[]>([]);
    const [message, set_message] = useState("");

    useEffect(() => {
        fetch(`${API_BASE}/api/blocks`, { credentials: "include" })
            .then(res => res.json())
            .then(data => set_blocked(data.blocked ?? []))
            .catch(() => set_message("Couldn't load your blocked users."));
    }, []);

    async function change_dm_privacy(value: string) {
        set_message("");
        const res = await fetch(`${API_BASE}/api/profile`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            credentials: "include",
            body: JSON.stringify({ dm_privacy: value }),
        });
        if (!res.ok) {
            set_message("Couldn't save your setting.");
            return;
        }
        set_dm_privacy(value);
    }

    async function change_friends_list_visibility(value: string) {
        set_message("");
        const res = await fetch(`${API_BASE}/api/profile`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            credentials: "include",
            body: JSON.stringify({ friends_list_visibility: value }),
        });
        if (!res.ok) {
            set_message("Couldn't save your setting.");
            return;
        }
        set_friends_list_visibility(value);
    }

    async function unblock(username: string) {
        set_message("");
        const res = await fetch(`${API_BASE}/api/blocks/${encodeURIComponent(username)}`, {
            method: "DELETE",
            credentials: "include",
        });
        if (!res.ok) {
            set_message("Couldn't unblock this user.");
            return;
        }
        set_blocked(list => list.filter(user => user.username !== username));
    }

    return (
        <section>
            <h2>Privacy</h2>

            <label>
                Who can send me direct messages{" "}
                <select value={dm_privacy} onChange={e => change_dm_privacy(e.target.value)}>
                    {DM_OPTIONS.map(option => (
                        <option key={option.value} value={option.value}>
                            {option.label}
                        </option>
                    ))}
                </select>
            </label>

            <label>
                Who can see my friends list{" "}
                <select value={friends_list_visibility} onChange={e => change_friends_list_visibility(e.target.value)}>
                    {FRIENDS_LIST_OPTIONS.map(option => (
                        <option key={option.value} value={option.value}>
                            {option.label}
                        </option>
                    ))}
                </select>
            </label>

            <h3>Blocked users</h3>
            {blocked.length === 0 ? (
                <p>You haven't blocked anyone.</p>
            ) : (
                <ul>
                    {blocked.map(user => (
                        <li key={user.username}>
                            {user.display_name} (@{user.username}){" "}
                            <button type="button" onClick={() => unblock(user.username)}>
                                Unblock
                            </button>
                        </li>
                    ))}
                </ul>
            )}

            {message && <p>{message}</p>}
        </section>
    );
}