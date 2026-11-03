import {useEffect, useState} from "react";
import {useNavigate} from "react-router";
import { API_BASE } from "@/config";
import ConfirmDeleteModal from "@/components/ConfirmDeleteModal";
import type { Trip } from "@/types/Trip";

export default function TripMenuPage() {
    const navigate = useNavigate();
    const [currentTab, setCurrentTab] = useState<'current-trips' | 'archived-trips'>('current-trips');
    const [sortOrder, setSortOrder] = useState<'start_date' | 'alphabetical'>('start_date');
    const [trips, set_trips] = useState<Trip[]>([]);
    const [loading, set_loading] = useState(true);
    const [error, set_error] = useState<string | null>(null);
    const [will_delete, set_will_delete] = useState(false);
    const [pending_id, set_pending_id] = useState(0);

    useEffect(() => {
        async function loadTrips() {
            try {
                const res = await fetch(`${API_BASE}/api/trips`);
                const data = await res.json();
                if (!res.ok) throw new Error(data.error || 'Could not load trips.');
                if (currentTab === 'current-trips') {
                    set_trips(data.current);
                } else {
                    set_trips(data.archived);
                }
                set_trips(trips.filter(trip => trip.organizations_shared_with.length === 0));
            } catch (err) {
                set_error(err instanceof Error ? err.message : 'Something went wrong.');
            } finally {
                set_loading(false);
            }
        }
        loadTrips();
    }, [currentTab]);

    async function handleToggleArchiveTrip(tripId: number) {
        try {
            const res = await fetch(`${API_BASE}/api/trips/${tripId}/archive`, { method: 'POST' });
            const data = await res.json();
            if (data.success) {
                set_trips(prevTrips => prevTrips.filter(trip => trip.id !== tripId));
            } else {
                set_error(data.error || 'Could not archive trip.');
            }
        }
        catch (err) {
            set_error(err instanceof Error ? err.message : 'Something went wrong.');
        }
    }

    async function handleDeleteTrip(tripId: number) {
        try {
            const res = await fetch(`${API_BASE}/api/trips/${tripId}`, { method: 'DELETE' });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Could not delete trip.');
            if (data.success) {
                set_trips(prevTrips => prevTrips.filter(trip => trip.id !== tripId));
            } else {
                set_error(data.error || 'Could not delete trip.');
            }
        } catch (err) {
            set_error(err instanceof Error ? err.message : 'Something went wrong.');
        }
    }

    function formatDate(dateString: string): string {
        const month = dateString.slice(5, 7);
        const day = dateString.slice(8, 10);
        const year = dateString.slice(0, 4);
        return `${month}/${day}/${year}`;
    }

    const sortedTrips = [...trips].sort((a, b) => {
        if (sortOrder === 'alphabetical') {
            return a.title.localeCompare(b.title, undefined, { sensitivity: 'base' });
        }
        return a[sortOrder].localeCompare(b[sortOrder]);
    });

    return (

        <div className="trip-menu-page">
            <h1 className="trip-menu-title">Trips</h1>
            
            {!error && !loading && (
                <div className="trip-menu-controls">
                    <button className="create-new-trip-button" onClick={() => navigate("/new-trip")}>
                        Create a new trip!
                    </button>

                    <div className="trip-dropdowns">
                        <div className="trip-sort-controls">
                            <label htmlFor="sort-order-selector" className="sort-order-label">Sort By:</label>
                            <select
                                className="sort-order-selector"
                                id="sort-order-selector"
                                value={sortOrder}
                                onChange={(e) => setSortOrder(e.target.value as 'start_date' | 'alphabetical')}
                            >
                                <option value="start_date">Start Date</option>
                                <option value="alphabetical">Alphabetically</option>
                            </select>
                        </div>
                        <div className="trip-tab-controls">
                            <label htmlFor="trip-tab-selector" className="trip-tab-label">View:</label>
                            <select 
                                className="trip-tab-selector" 
                                id="trip-tab-selector"
                                value={currentTab} 
                                onChange={(e) => setCurrentTab(e.target.value as 'current-trips' | 'archived-trips')}
                            >
                                <option value="current-trips">Current Trips</option>
                                <option value="archived-trips">Archived Trips</option>
                            </select>
                        </div>
                    </div>
                </div>
            )}

            {loading && <p className="trip-menu-loading">Loading...</p>}
            {error && <p className="trip-menu-error">{error === "Authentication required" ? "Log in to view your trips." : error}</p>}
            {!loading && !error && sortedTrips.length === 0 && <p className="trip-menu-empty">
                {currentTab === 'current-trips' ? 'No current trips.' : 'No archived trips.'}
            </p>}

            <div className="trip-list">
                {sortedTrips.map((item) => 
                    <div key={item.id} className="trip-item">
                        <div className="trip-item-details">
                            <div className="trip-title-container">
                                <h2 className="trip-title">{item.title}</h2>
                                <h2 className="trip-title-is-archived">{item.is_archived ? '(Archived)' : ''}</h2>
                            </div>
                            <p className="trip-dates">
                                From <strong>{formatDate(item.start_date)}</strong> to <strong>{formatDate(item.end_date)}</strong>
                            </p>
                        </div>
                        <div className="trip-item-actions">
                            <button className="view-trip-details-button" onClick={() => {navigate(`/trips/${item.id}`); }}>
                                View Trip
                            </button>
                            <button className="archive-button" onClick={() => {handleToggleArchiveTrip(item.id); }}>
                                {item.is_archived ? 'Unarchive Trip' : 'Archive Trip'}
                            </button>
                            <button className="delete-button" onClick={() => {set_pending_id(item.id); set_will_delete(true); }}>
                                Delete Trip
                            </button>
                        </div>
                    </div>
                )}
            </div>
            <ConfirmDeleteModal
                will_delete={will_delete}
                object="trip"
                saving={false}
                on_no={() => set_will_delete(false)}
                on_yes={() => {handleDeleteTrip(pending_id); set_will_delete(false);}}
            />

        </div>
    )
}