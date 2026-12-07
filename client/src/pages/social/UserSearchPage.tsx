import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";
import { API_BASE } from "@/config";
import Avatar from "@/components/Avatar";
import { send_friend_request } from "@/api/friends";
import styles from "./UserSearchPage.module.css";

interface SearchResult {
    username: string;
    display_name: string;
    profile_picture_url: string | null;
}

export default function UserSearchPage() {
    const navigate = useNavigate();
    const [query, set_query] = useState("");
    const [results, set_results] = useState<SearchResult[]>([]);
    const [searched, set_searched] = useState(false);
    const [error, set_error] = useState("");
    const [my_username, set_my_username] = useState<string | null>(null);
    const [friend_set, set_friend_set] = useState<Set<string>>(new Set());
    const [outgoing_set, set_outgoing_set] = useState<Set<string>>(new Set());
    const [incoming_set, set_incoming_set] = useState<Set<string>>(new Set());
    const [sending, set_sending] = useState<string | null>(null);
    const [row_errors, set_row_errors] = useState<Record<string, string>>({});

    useEffect(() => {
        const opts = { credentials: "include" as const };
        Promise.all([
            fetch(`${API_BASE}/api/auth/me`, opts).then(r => r.ok ? r.json() : null),
            fetch(`${API_BASE}/api/friends`, opts).then(r => r.ok ? r.json() : null),
            fetch(`${API_BASE}/api/friend-requests/outgoing`, opts).then(r => r.ok ? r.json() : null),
            fetch(`${API_BASE}/api/friend-requests/incoming`, opts).then(r => r.ok ? r.json() : null),
        ]).then(([me, friends, outgoing, incoming]) => {
            if (me) set_my_username(me.username);
            if (friends?.friends) set_friend_set(new Set(friends.friends.map((f: { username: string }) => f.username)));
            if (outgoing?.requests) set_outgoing_set(new Set(outgoing.requests.map((r: { requestee_username: string }) => r.requestee_username)));
            if (incoming?.requests) set_incoming_set(new Set(incoming.requests.map((r: { requester_username: string }) => r.requester_username)));
        // Friend-status badges are non-critical — search still works if this fails
        }).catch(() => {});
    }, []);

    useEffect(() => {
        const trimmed = query.trim();
        // Empty search: do nothing and clear old results
        if (!trimmed) {
            set_results([]);
            set_searched(false);
            set_error("");
            return;
        }

        const controller = new AbortController();
        // Wait 300 ms after the last keystroke so we don't search every letter
        const timer = setTimeout(async () => {
            try {
                const res = await fetch(
                    `${API_BASE}/api/users/search?q=${encodeURIComponent(trimmed)}`,
                    { credentials: "include", signal: controller.signal },
                );
                const data = await res.json();
                if (!res.ok) throw new Error(data.error || "Search failed.");
                set_results(data.users);
                set_searched(true);
                set_error("");
            } catch (err) {
                if (err instanceof DOMException && err.name === "AbortError") return;
                set_error(
                    err instanceof TypeError
                        ? "Search failed — check your connection and try again."
                        : err instanceof Error ? err.message : "Search failed."
                );
            }
        }, 300);

        return () => {
            clearTimeout(timer);
            controller.abort();
        };
    }, [query]);

    async function add_friend(username: string) {
        set_sending(username);
        set_row_errors(prev => ({ ...prev, [username]: "" }));
        try {
            await send_friend_request(username);
            set_outgoing_set(prev => new Set(prev).add(username));
        } catch (err) {
            set_row_errors(prev => ({
                ...prev,
                [username]: err instanceof Error ? err.message : "Failed to send request.",
            }));
        } finally {
            set_sending(null);
        }
    }

    function friendButton(username: string) {
        if (username === my_username) return null;
        if (friend_set.has(username))
            return <span className={styles.status_friends}>Friends</span>;
        if (outgoing_set.has(username))
            return <span className={styles.status_pending}>Request Pending</span>;
        if (incoming_set.has(username))
            return (
                <button
                    type="button"
                    className="invite-button"
                    onClick={() => navigate("/friends")}
                >
                    Respond to Request
                </button>
            );
        return (
            <button
                type="button"
                className="invite-button"
                disabled={sending === username}
                onClick={() => add_friend(username)}
            >
                {sending === username ? "Sending..." : "Add Friend"}
            </button>
        );
    }

    return (
        <div className={styles.page}>
            <h1>Find users</h1>
            <input
                type="search"
                className={styles.search_input}
                placeholder="Search by username"
                value={query}
                maxLength={50}
                onChange={e => set_query(e.target.value)}
                aria-label="Search users by username"
            />

            {error && <p className={styles.error}>{error}</p>}

            {searched && !error && results.length === 0 && (
                <p>No matching users were found.</p>
            )}

            <ul className={styles.results}>
                {results.map(user => (
                    <li key={user.username} className={styles.result_row}>
                        <Link to={`/users/${user.username}`} className={styles.result}>
                            <Avatar
                                name={user.username}
                                src={user.profile_picture_url}
                                size={40}
                            />
                            <span>
                                <strong>{user.display_name}</strong>
                                <br />
                                <span className={styles.handle}>@{user.username}</span>
                            </span>
                        </Link>
                        {friendButton(user.username)}
                        {row_errors[user.username] && (
                            <p className={styles.row_error}>{row_errors[user.username]}</p>
                        )}
                    </li>
                ))}
            </ul>
        </div>
    );
}