import { useEffect, useState } from "react";
import { useNavigate, Link } from "react-router";
import { API_BASE } from "../config";
import type { Trip } from "../types/Trip";
import styles from "./UpcomingTrips.module.css";

// Parse "YYYY-MM-DD" as a local date. new Date("2026-10-20") is read as UTC
// midnight, which shows as the previous day in Eastern time.
function parse_date(date: string): Date {
    const [y, m, d] = date.split("-").map(Number);
    return new Date(y, m - 1, d);
}

export default function UpcomingTrips() {
    const navigate = useNavigate();
    const [trips, set_trips] = useState<Trip[]>([]);
    const [loading, set_loading] = useState(true);
    const [error, set_error] = useState<string | null>(null);


    useEffect(() => {
        async function loadTrips() {
            try {
                const res = await fetch(`${API_BASE}/api/trips`, { credentials: "include" });
                const data = await res.json();
                if (!res.ok) throw new Error(data.error || 'Could not load trips.');
                
                const current = data.current;
                const sorted = [...current].sort(
                    (a, b) => parse_date(a.start_date).getTime() - parse_date(b.start_date).getTime()
                );
                set_trips(sorted.slice(0, 6));  // just the next few trips
            } catch (err) {
                set_error(err instanceof Error ? err.message : 'Something went wrong.');
            } finally {
                set_loading(false);
            }
        }
        loadTrips();
    }, []);

    if (loading) return <p>Loading trips…</p>;
    if (error) return <p>Couldn't load your trips.</p>;

    return (
        <section className={styles.upcoming}>
            <div className={styles.header}>
                <h2>Upcoming trips</h2>
                <button className="create-new-trip-button" onClick={() => navigate("/new-trip")}>
                    Create a new trip!
                </button>
            </div>

            {trips.length === 0 ? (
                <p>No upcoming trips yet. Start planning one!</p>
            ) : (
                <ul className={styles.list}>
                    {trips.map(trip => (
                        <li key={trip.id}>
                            <Link to={`/trips/${trip.id}`} className={styles.card}>
                                <span className={styles.name}>{trip.title}</span>
                                <span className={styles.dates}>
                                    <p>{trip.start_date} to {trip.end_date}</p>
                                </span>
                            </Link>
                        </li>
                    ))}
                </ul>
            )}
        </section>
    );
}