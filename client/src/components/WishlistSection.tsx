import { useEffect, useState } from "react";
import { API_BASE } from "@/config";
import styles from "./WishlistSection.module.css";

interface WishlistItem {
    id: number;
    destination: string;
}

export default function WishlistSection() {
    const [items, set_items] = useState<WishlistItem[]>([]);
    const [destination, set_destination] = useState("");
    const [error, set_error] = useState("");
    const [loading, set_loading] = useState(true);
    const [countries, set_countries] = useState<string[]>([]);
    const [busy, set_busy] = useState(false);

    // Load the wish-list once when the section appears
    useEffect(() => {
        fetch(`${API_BASE}/api/wishlist`, { credentials: "include" })
            .then(res => res.json().then(data => ({ res, data })))
            .then(({ res, data }) => {
                if (!res.ok) throw new Error(data.error || "Couldn't load your wish-list.");
                set_items(data.items);
            })
            .catch(err => set_error(err.message))
            .finally(() => set_loading(false));
    }, []);

    // Load the list of countries used for the suggestions
    useEffect(() => {
        fetch(`${API_BASE}/api/wishlist/countries`, { credentials: "include" })
            .then(res => res.json())
            .then(data => set_countries(data.countries ?? []))
            .catch(() => {});
    }, []);

    async function handleAdd(e: React.SubmitEvent<HTMLFormElement>) {
        e.preventDefault();
        if (!destination.trim()) {
            set_error("Please choose a country.");
            return;
        }

        set_busy(true);
        set_error("");
        try {
            const res = await fetch(`${API_BASE}/api/wishlist`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                credentials: "include",
                body: JSON.stringify({ destination }),
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || "Couldn't add that destination.");
            set_items([...items, data]);
            set_destination("");
        } catch (err) {
            set_error(err instanceof Error ? err.message : "Something went wrong.");
        } finally {
            set_busy(false);
        }
    }

    async function handleRemove(id: number) {
        set_busy(true);
        set_error("");
        try {
            const res = await fetch(`${API_BASE}/api/wishlist/${id}`, {
                method: "DELETE",
                credentials: "include",
            });
            if (!res.ok) {
                const data = await res.json();
                throw new Error(data.error || "Couldn't remove that destination.");
            }
            set_items(items.filter(item => item.id !== id));
        } catch (err) {
            set_error(err instanceof Error ? err.message : "Something went wrong.");
        } finally {
            set_busy(false);
        }
    }

    return (
        <div className={styles.wishlist}>
            <h2>Travel wish-list</h2>

            {loading ? (
                <p>Loading…</p>
            ) : items.length === 0 ? (
                <p>No destinations yet.</p>
            ) : (
                <ul className={styles.list}>
                    {items.map(item => (
                        <li key={item.id} className={styles.item}>
                            <span>{item.destination}</span>
                            <button
                                type="button"
                                onClick={() => handleRemove(item.id)}
                                disabled={busy}
                                aria-label={`Remove ${item.destination}`}
                            >
                                Remove
                            </button>
                        </li>
                    ))}
                </ul>
            )}

            <form className={styles.add_form} onSubmit={handleAdd}>
                <input
                    type="text"
                    placeholder="Add a country"
                    value={destination}
                    onChange={e => set_destination(e.target.value)}
                    list="wishlist-countries"
                    autoComplete="off"
                    disabled={busy}
                    aria-label="Add a country"
                />
                <datalist id="wishlist-countries">
                    {countries.map(country => (
                        <option key={country} value={country} />
                    ))}
                </datalist>
                <button type="submit" disabled={busy}>Add</button>
            </form>

            {error && <p className={styles.error}>{error}</p>}
        </div>
    );
}