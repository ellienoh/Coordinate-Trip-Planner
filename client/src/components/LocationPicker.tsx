import { useState } from "react";
import { API_BASE } from "@/config";
import styles from "./LocationPicker.module.css";

interface Result {
    display_name: string;
    latitude: number;
    longitude: number;
}

interface Props {
    id?: string;
    location: string;
    latitude: number | null;
    longitude: number | null;
    on_change: (next: { location: string; latitude: number | null; longitude: number | null }) => void;
}

export default function LocationPicker({ id, location, latitude, longitude, on_change }: Props) {
    const [results, set_results] = useState<Result[]>([]);
    const [searching, set_searching] = useState(false);
    const [message, set_message] = useState("");

    const pinned = latitude !== null && longitude !== null;

    const search = async () => {
        if (!location.trim()) return;
        set_searching(true);
        set_message("");
        try {
            const res = await fetch(
                `${API_BASE}/api/geocode/search?q=${encodeURIComponent(location)}`,
                { credentials: "include" },
            );
            if (!res.ok) throw new Error();
            const data: { results: Result[] } = await res.json();
            set_results(data.results);
            if (data.results.length === 0) set_message("No matching places found. The activity can still be saved without a map pin.");
        } catch {
            set_message("Location search failed. You can still save without a map pin.");
        } finally {
            set_searching(false);
        }
    };

    return (
        <div className={styles.picker}>
            <div className={styles.row}>
                <input
                    id={id}
                    type="text"
                    value={location}
                    onChange={e => {
                        // Editing the text means any previous pin no longer matches
                        on_change({ location: e.target.value, latitude: null, longitude: null });
                        set_results([]);
                    }}
                    onKeyDown={e => {
                        if (e.key === "Enter") {
                            e.preventDefault(); // don't submit the whole form
                            search();
                        }
                    }}
                    placeholder="e.g. Purdue Memorial Fountain"
                    required
                />
                <button type="button" onClick={search} disabled={searching || !location.trim()}>
                    {searching ? "Searching…" : "Search"}
                </button>
            </div>

            {results.length > 0 && (
                <ul className={styles.results}>
                    {results.map(r => (
                        <li key={`${r.latitude},${r.longitude}`}>
                            <button
                                type="button"
                                onClick={() => {
                                    on_change({ location, latitude: r.latitude, longitude: r.longitude });
                                    set_results([]);
                                }}
                            >
                                {r.display_name}
                            </button>
                        </li>
                    ))}
                </ul>
            )}

            {message && <p className={styles.hint}>{message}</p>}

            {pinned ? (
                <p className={styles.hint}>
                    📍 Will appear on the map.{" "}
                    <button type="button" className={styles.link}
                        onClick={() => on_change({ location, latitude: null, longitude: null })}>
                        Remove pin
                    </button>
                </p>
            ) : (
                <p className={styles.hint}>Not on the map. Search and pick a place to add a pin.</p>
            )}
        </div>
    );
}