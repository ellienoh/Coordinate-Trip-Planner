import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";
import { API_BASE } from "@/config";
import Avatar from "@/components/Avatar";
import MessageButton from "@/components/MessageButton";
import { send_friend_request } from "@/api/friends";
import styles from "../profile/ProfilePage.module.css";

interface PublicProfile {
    id: number;
    username: string;
    display_name: string;
    profile_picture_url: string | null;
    biography: string | null;
    is_public: boolean;
}

interface WishlistItem {
    destination: string;
    created_at: string;
}

interface PastTrip {
    id: number;
    title: string;
    start_date: string;
    end_date: string;
}

interface FriendEntry {
    username: string;
    display_name: string | null;
}

function section_error_message(err: unknown): string {
    if (err instanceof TypeError) return "Could not load — try refreshing.";
    return err instanceof Error ? err.message : "Something went wrong.";
}

export default function UserProfilePage() {
    const { username } = useParams();

    // --- profile header ---
    const [profile, set_profile] = useState<PublicProfile | null>(null);
    const [error, set_error] = useState("");

    // --- current user data for Add Friend visibility ---
    const [current_username, set_current_username] = useState<string | null>(null);
    const [my_friends, set_my_friends] = useState<string[] | null>(null);
    const [pending_usernames, set_pending_usernames] = useState<string[] | null>(null);

    // --- block status ---
    const [is_blocked, set_is_blocked] = useState(false);
    const [block_error, set_block_error] = useState("");
    const [friend_request_message, set_friend_request_message] = useState("");

    // --- wish-list section ---
    const [wishlist_items, set_wishlist_items] = useState<WishlistItem[] | null>(null);
    const [wishlist_loading, set_wishlist_loading] = useState(true);
    const [wishlist_private, set_wishlist_private] = useState(false);
    const [wishlist_error, set_wishlist_error] = useState("");

    // --- past trips section ---
    const [past_trips, set_past_trips] = useState<PastTrip[] | null>(null);
    const [trips_loading, set_trips_loading] = useState(true);
    const [trips_private, set_trips_private] = useState(false);
    const [trips_error, set_trips_error] = useState("");

    // --- friends list section ---
    const [friends_list, set_friends_list] = useState<FriendEntry[] | null>(null);
    const [friends_loading, set_friends_loading] = useState(true);
    const [friends_private, set_friends_private] = useState(false);
    const [friends_error, set_friends_error] = useState("");

    const [wishlist_retry, set_wishlist_retry] = useState(0);
    const [trips_retry, set_trips_retry] = useState(0);
    const [friends_retry, set_friends_retry] = useState(0);

    // Fetch profile header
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
            .catch(err => set_error(section_error_message(err)));
    }, [username]);

    // Fetch block status
    useEffect(() => {
        fetch(`${API_BASE}/api/blocks`, { credentials: "include" })
            .then(res => res.json())
            .then(data => {
                const names = (data.blocked ?? []).map((u: { username: string }) => u.username);
                set_is_blocked(names.includes(username ?? ""));
            })
            .catch(() => {});
    }, [username]);

    // Fetch viewer's identity, friend list, and pending requests in parallel (once).
    // Using the viewer's own /api/friends avoids dependence on the target's
    // friends_list_visibility setting (which can be "nobody", blocking the check).
    useEffect(() => {
        const safe = (url: string) =>
            fetch(url, { credentials: "include" }).then(r => r.json()).catch(() => ({}));
        Promise.all([
            safe(`${API_BASE}/api/profile`),
            safe(`${API_BASE}/api/friends`),
            safe(`${API_BASE}/api/friend-requests/incoming`),
            safe(`${API_BASE}/api/friend-requests/outgoing`),
        ]).then(([prof, fr, inc, out]) => {
            set_current_username(prof.username ?? null);
            set_my_friends(
                (fr.friends ?? []).map((f: { username: string }) => f.username)
            );
            set_pending_usernames([
                ...(inc.requests ?? []).map(
                    (r: { requester_username: string }) => r.requester_username
                ),
                ...(out.requests ?? []).map(
                    (r: { requestee_username: string }) => r.requestee_username
                ),
            ]);
        });
    }, []);

    // Fetch each profile section independently so retry reloads only that section
    useEffect(() => {
        set_wishlist_items(null);
        set_wishlist_loading(true);
        set_wishlist_private(false);
        set_wishlist_error("");

        const name = encodeURIComponent(username ?? "");
        fetch(`${API_BASE}/api/users/${name}/wishlist`, { credentials: "include" })
            .then(res => res.json().catch(() => ({})).then(data => ({ res, data })))
            .then(({ res, data }) => {
                if (res.status === 403) { set_wishlist_private(true); return; }
                if (!res.ok) throw new Error(data.error || "Couldn't load wish-list.");
                set_wishlist_items(data.items);
            })
            .catch(err => set_wishlist_error(section_error_message(err)))
            .finally(() => set_wishlist_loading(false));
    }, [username, wishlist_retry]);

    useEffect(() => {
        set_past_trips(null);
        set_trips_loading(true);
        set_trips_private(false);
        set_trips_error("");

        const name = encodeURIComponent(username ?? "");
        fetch(`${API_BASE}/api/users/${name}/trips`, { credentials: "include" })
            .then(res => res.json().catch(() => ({})).then(data => ({ res, data })))
            .then(({ res, data }) => {
                if (res.status === 403) { set_trips_private(true); return; }
                if (!res.ok) throw new Error(data.error || "Couldn't load past trips.");
                set_past_trips(data.trips);
            })
            .catch(err => set_trips_error(section_error_message(err)))
            .finally(() => set_trips_loading(false));
    }, [username, trips_retry]);

    useEffect(() => {
        set_friends_list(null);
        set_friends_loading(true);
        set_friends_private(false);
        set_friends_error("");

        const name = encodeURIComponent(username ?? "");
        fetch(`${API_BASE}/api/users/${name}/friends`, { credentials: "include" })
            .then(res => res.json().catch(() => ({})).then(data => ({ res, data })))
            .then(({ res, data }) => {
                if (res.status === 403) { set_friends_private(true); return; }
                if (!res.ok) throw new Error(data.error || "Couldn't load friends list.");
                set_friends_list(data.friends);
            })
            .catch(err => set_friends_error(section_error_message(err)))
            .finally(() => set_friends_loading(false));
    }, [username, friends_retry]);

    async function toggle_block() {
        set_block_error("");
        const name = encodeURIComponent(username ?? "");
        const res = await fetch(
            is_blocked ? `${API_BASE}/api/blocks/${name}` : `${API_BASE}/api/blocks`,
            {
                method: is_blocked ? "DELETE" : "POST",
                headers: { "Content-Type": "application/json" },
                credentials: "include",
                body: is_blocked ? undefined : JSON.stringify({ username }),
            }
        );
        if (!res.ok) {
            const data = await res.json().catch(() => ({}));
            set_block_error(data.error || "Something went wrong.");
            return;
        }
        set_is_blocked(!is_blocked);
    }

    if (error) return <p>{error}</p>;
    if (!profile) return <p>Loading…</p>;

    async function add_friend() {
        set_friend_request_message("");
        try {
            await send_friend_request(username ?? "");
            set_pending_usernames(prev => [...(prev ?? []), username ?? ""]);
            set_friend_request_message("Friend request sent.");
        } catch (err) {
            set_friend_request_message(
                err instanceof Error ? err.message : "Failed to send request."
            );
        }
    }

    const show_add_friend =
        current_username !== null &&
        current_username !== username &&
        !(my_friends ?? []).includes(username ?? "") &&
        !(pending_usernames ?? []).includes(username ?? "");

    const show_message =
    current_username !== null &&
    current_username !== username &&
    !is_blocked;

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

                <section className="friends-section">
                    <h2>Travel Wish-list</h2>
                    {wishlist_loading ? (
                        <p className="friends-empty">Loading…</p>
                    ) : wishlist_private ? (
                        <p className="friends-empty">This user&apos;s wish-list is private.</p>
                    ) : wishlist_error ? (
                        <p className="friends-empty">
                            {wishlist_error}{" "}
                            <button type="button" onClick={() => set_wishlist_retry(c => c + 1)}>
                                Try again
                            </button>
                        </p>
                    ) : !wishlist_items || wishlist_items.length === 0 ? (
                        <p className="friends-empty">No destinations yet.</p>
                    ) : (
                        <ul className="friend-list">
                            {wishlist_items.map(item => (
                                <li key={item.destination} className="friend-item">
                                    {item.destination}
                                </li>
                            ))}
                        </ul>
                    )}
                </section>

                <section className="friends-section">
                    <h2>Past Trips</h2>
                    {trips_loading ? (
                        <p className="friends-empty">Loading…</p>
                    ) : trips_private ? (
                        <p className="friends-empty">This user&apos;s past trips are private.</p>
                    ) : trips_error ? (
                        <p className="friends-empty">
                            {trips_error}{" "}
                            <button type="button" onClick={() => set_trips_retry(c => c + 1)}>
                                Try again
                            </button>
                        </p>
                    ) : !past_trips || past_trips.length === 0 ? (
                        <p className="friends-empty">No past trips.</p>
                    ) : (
                        <ul className="friend-list">
                            {past_trips.map(trip => (
                                <li key={trip.id} className="friend-item">
                                    <span>{trip.title}</span>
                                    <span className="friends-username">
                                        {trip.start_date} – {trip.end_date}
                                    </span>
                                </li>
                            ))}
                        </ul>
                    )}
                </section>

                <section className="friends-section">
                    <h2>Friends</h2>
                    {friends_loading ? (
                        <p className="friends-empty">Loading…</p>
                    ) : friends_private ? (
                        <p className="friends-empty">This user&apos;s friends list is private.</p>
                    ) : friends_error ? (
                        <p className="friends-empty">
                            {friends_error}{" "}
                            <button type="button" onClick={() => set_friends_retry(c => c + 1)}>
                                Try again
                            </button>
                        </p>
                    ) : !friends_list || friends_list.length === 0 ? (
                        <p className="friends-empty">No friends yet.</p>
                    ) : (
                        <ul className="friend-list">
                            {friends_list.map(f => (
                                <li key={f.username} className="friend-item">
                                    {f.display_name || f.username}
                                    {f.display_name && (
                                        <span className="friends-username">
                                            {" "}@{f.username}
                                        </span>
                                    )}
                                </li>
                            ))}
                        </ul>
                    )}
                </section>

                <div className={styles.profile_actions}>
                    {show_add_friend && (
                        <button
                            type="button"
                            className="invite-button"
                            onClick={add_friend}
                        >
                            Add Friend
                        </button>
                    )}
                    {show_message && <MessageButton user_id={profile.id} />}
                    <button type="button" onClick={toggle_block}>
                        {is_blocked ? "Unblock" : "Block"}
                    </button>
                </div>
                {block_error && <p>{block_error}</p>}
                {friend_request_message && <p>{friend_request_message}</p>}
                <Link to="/search">Back to search</Link>
            </div>
        </div>
    );
}
