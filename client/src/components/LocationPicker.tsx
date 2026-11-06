import { useRef, useState } from "react";
import styles from "./LocationPicker.module.css";

const NOMINATIM = "https://nominatim.openstreetmap.org/search";
const MIN_CHARS = 3;
const RATE_LIMIT_MS = 1000; // Nominatim usage policy: max 1 request per second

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
    const last_search_ms = useRef(0);

    const pinned = latitude !== null && longitude !== null;
    const can_search = location.trim().length >= MIN_CHARS;

    const search = async () => {
        const q = location.trim();
        if (q.length < MIN_CHARS) return;

        const elapsed = Date.now() - last_search_ms.current;
        if (elapsed < RATE_LIMIT_MS) {
            set_message("Searching too quickly — please wait a moment.");
            return;
        }
        last_search_ms.current = Date.now();

        set_searching(true);
        set_message("");
        try {
            const res = await fetch(
                `${NOMINATIM}?q=${encodeURIComponent(q)}&format=json&limit=5`,
            );
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            const raw: { display_name: string; lat: string; lon: string }[] = await res.json();
            const mapped: Result[] = raw.map(r => ({
                display_name: r.display_name,
                latitude: parseFloat(r.lat),
                longitude: parseFloat(r.lon),
            }));
            set_results(mapped);
            if (mapped.length === 0)
                set_message("No matching places found. Try a different search, or clear the location.");
        } catch {
            set_message("Location search failed. Try again, or clear the location to save without one.");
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
                        set_message("");
                    }}
                    onKeyDown={e => {
                        if (e.key === "Enter") {
                            e.preventDefault(); // don't submit the whole form
                            search();
                        }
                    }}
                    placeholder="e.g. Purdue Memorial Fountain"
                />
                <button type="button" onClick={search} disabled={searching || !can_search}>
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
                        onClick={() => {
                            on_change({ location: "", latitude: null, longitude: null });
                            set_results([]);
                            set_message("");
                        }}>
                        Clear
                    </button>
                </p>
            ) : location.trim() ? (
                <p className={styles.hint}>Search and pick a result to use this location.</p>
            ) : null}
        </div>
    );
}
