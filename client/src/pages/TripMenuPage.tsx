import {useEffect, useState} from "react";
import {useNavigate} from "react-router";

interface TripSummary {
    id: number;
    title: string;
    start_date: string;
    end_date: string;
    is_archived: boolean;
}

export default function TripMenuPage() {
    const navigate = useNavigate();
    const [currentTab, setCurrentTab] = useState<'current-trips' | 'archived-trips'>('current-trips');
    const [trips, set_trips] = useState<TripSummary[]>([]);
    const [loading, set_loading] = useState(true);
    const [error, set_error] = useState<string | null>(null);

    useEffect(() => {
        async function loadTrips() {
            try {
                const res = await fetch('/api/trips');
                const data = await res.json();
                if (!res.ok) throw new Error(data.error || 'Could not load trips.');
                if (currentTab === 'current-trips') {
                    set_trips(data.current);
                } else {
                    set_trips(data.archived);
                }
            } catch (err) {
                set_error(err instanceof Error ? err.message : 'Something went wrong.');
            } finally {
                set_loading(false);
            }
        }
        loadTrips();
    }, [currentTab]);

    function handleToggleArchiveTrip(tripId: number) {
        fetch(`/api/trips/${tripId}/archive`, { method: 'POST' })
            .then(res => res.json())
            .then(data => {
                if (data.success) {
                    set_trips(prevTrips => prevTrips.filter(trip => trip.id !== tripId));
                } else {
                    set_error(data.error || 'Could not archive trip.');
                }
            })
            .catch(err => {
                set_error(err instanceof Error ? err.message : 'Something went wrong.');
            });
    }
    
    return (

        <div className="home-page">
            <h1>Trips</h1>
            
            <div className="trip-menu-controls">
                <button className="create-new-trip-button" onClick={() => navigate("/new-trip")}>
                    Create a new trip!
                </button>

                <select 
                    className="trip-tab-selector" value={currentTab} 
                    onChange={(e) => setCurrentTab(e.target.value as 'current-trips' | 'archived-trips')}
                >
                    <option value="current-trips">Current Trips</option>
                    <option value="archived-trips">Archived Trips</option>
                </select>
            </div>

            {loading && <p className="trip-menu-loading">Loading...</p>}
            {error && <p className="trip-menu-error">{error}</p>}
            {!loading && !error && trips.length === 0 && <p className="trip-menu-empty">No trips yet.</p>}

            {trips.map((item) => (
                <div key={item.id} className="trip-item" onClick={() => window.location.href = `/trips/${item.id}`}>
                    <div className="trip-item-details">
                        <h2 className="trip-title">{item.title}</h2>
                        <p className="trip-dates">{item.start_date} to {item.end_date}</p>
                    </div>
                    <button className="view-trip-details-button" onClick={(e) => { e.stopPropagation(); navigate(`/trips/${item.id}`); }}>
                        View Trip
                    </button>
                    <button className="archive-button" onClick={(e) => { e.stopPropagation(); handleToggleArchiveTrip(item.id); }}>
                        {item.is_archived ? 'Unarchive Trip' : 'Archive Trip'}
                    </button>
                </div>
            ))}

        </div>
    )
}