import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";
import { API_BASE } from "../config";
import Avatar from "../components/Avatar";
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
                set_error(err instanceof Error ? err.message : "Search failed.");
            }
        }, 300);

        return () => {
            clearTimeout(timer);
            controller.abort();
        };
    }, [query]);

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
                        <button
                            className={styles.add_friend_button}
                            onClick={() =>
                                navigate("/friends", {
                                    state: { prefill_username: user.username },
                                })
                            }
                        >
                            Add Friend
                        </button>
                    </li>
                ))}
            </ul>
        </div>
    );
}