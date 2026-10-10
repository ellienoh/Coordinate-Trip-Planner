import {useEffect, useState} from "react";
import {useNavigate} from "react-router";

interface TripSummary {
    id: number;
    title: string;
    start_date: string;
    end_date: string;
}

export default function TripMenuPage() {
    const navigate = useNavigate();
    const [trips, set_trips] = useState<TripSummary[]>([]);
    const [loading, set_loading] = useState(true);
    const [error, set_error] = useState<string | null>(null);

    useEffect(() => {
        async function loadTrips() {
            try {
                const res = await fetch('/api/trips');
                const data = await res.json();
                if (!res.ok) throw new Error(data.error || 'Could not load trips.');
                set_trips(data.current);
            } catch (err) {
                set_error(err instanceof Error ? err.message : 'Something went wrong.');
            } finally {
                set_loading(false);
            }
        }
        loadTrips();
    }, []);

    return (

        <div className="home-page">
            <h1>Trips</h1>
            
            <button className="create-new-trip-button" onClick={() => navigate("/new-trip")}>
                Create a new trip!
            </button>

            {loading && <p>Loading...</p>}
            {error && <p className="error">{error}</p>}
            {!loading && !error && trips.length === 0 && <p>No trips yet.</p>}

            {trips.map((item) => (
                <div key={item.id} className="trip-item" onClick={() => window.location.href = `/trips/${item.id}`}>
                    <div className="trip-item-details">
                        <h2 className="trip-title">{item.title}</h2>
                        <p className="trip-dates">{item.start_date} - {item.end_date}</p>
                    </div>
                    <button className="view-trip-details-button" onClick={(e) => { e.stopPropagation(); navigate(`/trips/${item.id}`); }}>
                        View Trip
                    </button>
                </div>
            ))}

        </div>
    )
}