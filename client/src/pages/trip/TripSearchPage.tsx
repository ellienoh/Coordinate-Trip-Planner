import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router";
import { API_BASE } from "@/config";
import LocationPicker from "@/components/LocationPicker";
import styles from "./TripSearchPage.module.css";

interface PublicTrip {
    id: number;
    title: string;
    owner_id: number;
    owner_display_name: string;
    start_date: string;
    end_date: string;
}

export default function TripSearchPage() {
    const navigate = useNavigate();
    const [location, set_location] = useState("");
    const [latitude, set_latitude] = useState<number | null>(null);
    const [longitude, set_longitude] = useState<number | null>(null);
    const [start_date, set_start_date] = useState("");
    const [end_date, set_end_date] = useState("");
    const [results, set_results] = useState<PublicTrip[]>([]);
    const [searched, set_searched] = useState(false);
    const [loading, set_loading] = useState(false);
    const [error, set_error] = useState("");

    async function handle_search(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();
        set_error("");
        set_searched(false);
        set_results([]);
        const destination = location.trim();
        if (!destination) {
            set_error("Choose a destination to search.");
            return;
        }
        if (start_date && end_date && start_date > end_date) {
            set_error("Start date must be on or before end date.");
            return;
        }

        const params = new URLSearchParams({ location: destination });
        if (start_date) params.set("start_date", start_date);
        if (end_date) params.set("end_date", end_date);

        set_loading(true);
        try {
            const response = await fetch(
                `${API_BASE}/api/trips/search_public_trips?${params.toString()}`,
                { credentials: "include" },
            );
            const data = await response.json();
            if (!response.ok) {
                throw new Error(data.error || "Could not search public trips.");
            }
            if (!Array.isArray(data.trips)) {
                throw new Error("The trip search returned an invalid response.");
            }
            set_results(data.trips);
            set_searched(true);
        } catch (err) {
            set_error(
                err instanceof TypeError
                    ? "Search failed — check your connection and try again."
                    : err instanceof Error
                      ? err.message
                      : "Could not search public trips.",
            );
        } finally {
            set_loading(false);
        }
    }

    function format_date(value: string) {
        const [year, month, day] = value.split("-");
        return `${month}/${day}/${year}`;
    }

    const today = new Date().toISOString().slice(0, 10);

    return (
        <div className={styles.page}>
            <h1 className={styles.page_title}>Find trips</h1>

            <form className={styles.search_form} onSubmit={handle_search}>
                <div className={styles.location_field}>
                    <label htmlFor="trip-search-location">Destination</label>
                    <LocationPicker
                        id="trip-search-location"
                        location={location}
                        latitude={latitude}
                        longitude={longitude}
                        on_change={next => {
                            set_location(next.location);
                            set_latitude(next.latitude);
                            set_longitude(next.longitude);
                        }}
                    />
                </div>

                <div className={styles.date_fields}>
                    <div className={styles.date_field}>
                        <label htmlFor="trip-search-start-date">Start date (optional)</label>
                        <input
                            id="trip-search-start-date"
                            type="date"
                            value={start_date}
                            max={end_date || undefined}
                            onChange={event => set_start_date(event.target.value)}
                        />
                    </div>
                    <div className={styles.date_field}>
                        <label htmlFor="trip-search-end-date">End date (optional)</label>
                        <input
                            id="trip-search-end-date"
                            type="date"
                            value={end_date}
                            min={start_date || undefined}
                            onChange={event => set_end_date(event.target.value)}
                        />
                    </div>
                </div>

                <button className={styles.search_button} type="submit" disabled={loading}>
                    {loading ? "Searching..." : "Search trips"}
                </button>
            </form>

            {error && <p className={styles.error} role="alert">{error}</p>}
            {loading && <p className={styles.status} role="status">Searching public trips...</p>}
            {searched && !error && results.length === 0 && (
                <p className={styles.status} role="status">
                    No trips have this destination.
                </p>
            )}

            {results.length > 0 && (
                <ul className={styles.trip_list}>
                    {results.map(trip => (
                        <li key={trip.id} className={styles.trip_item}>
                            <div className={styles.trip_details}>
                                <div className={styles.trip_title_container}>
                                    <h2 className={styles.trip_title}>{trip.title}</h2>
                                </div>
                                <p className={styles.trip_dates}>
                                    From <strong>{format_date(trip.start_date)}</strong> to{" "}
                                    <strong>{format_date(trip.end_date)}</strong>
                                </p>
                                <p>Owner: <strong>{trip.owner_display_name}</strong></p>
                                <div className={styles.trip_tags}>
                                    {trip.start_date <= today && trip.end_date >= today && (
                                        <span className={`${styles.trip_tag} ${styles.in_progress}`}>
                                            In-progress
                                        </span>
                                    )}
                                    {trip.end_date < today && (
                                        <span className={`${styles.trip_tag} ${styles.completed}`}>
                                            Completed
                                        </span>
                                    )}
                                </div>
                            </div>
                            <div className={styles.trip_actions}>
                                <button
                                    className={styles.view_trip_button}
                                    type="button"
                                    onClick={() =>
                                        navigate(`/trips/${trip.id}`, {
                                            state: { back_to: "/trip-search" },
                                        })
                                    }
                                >
                                    View Trip
                                </button>
                            </div>
                        </li>
                    ))}
                </ul>
            )}
        </div>
    );
}
