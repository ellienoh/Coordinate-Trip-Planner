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
                //set_trips(trips.filter(trip => trip.organization_id === null)); // Filter out organization trips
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

    async function handleLeaveTrip(tripId: number) {
        if (!window.confirm('Leave this trip? Your availability and suggested changes will be removed.')) return
        try {
            const res = await fetch(`${API_BASE}/api/trips/${tripId}/leave`, { method: 'DELETE' });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Could not leave trip.');
            set_trips(prevTrips => prevTrips.filter(trip => trip.id !== tripId));
        } catch (err) {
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

    const sortTrips = (trips_to_sort: Trip[]) => [...trips_to_sort].sort((a, b) => {
        if (sortOrder === 'alphabetical') {
            return a.title.localeCompare(b.title, undefined, { sensitivity: 'base' });
        }
        return a[sortOrder].localeCompare(b[sortOrder]);
    });

    const owned_trips = sortTrips(trips.filter(trip => trip.is_owner && trip.organization_id === null));
    const organization_trips = sortTrips(trips.filter(trip => trip.organization_id !== null));
    const participant_trips = sortTrips(trips.filter(trip => !trip.is_owner && trip.organization_id === null));
    const trip_groups = [
        { title: "My Trips", trips: owned_trips, can_manage: true, can_leave: false },
        { title: "Organization Shared Trips", trips: organization_trips, can_manage: false, can_leave: false },
        { title: "Participant Trips", trips: participant_trips, can_manage: false, can_leave: true },
    ];

    const current_date = new Date().toISOString().split('T')[0];

    const render_trip = (item: Trip, can_manage: boolean, can_leave: boolean = false, group: typeof trip_groups[0]) => (
        <div key={item.id} className="trip-item">
            <div className="trip-item-details">
                <div className="trip-title-container">
                    <h5 className="trip-title"><strong>{item.title}</strong></h5>
                    <h5 className="trip-title-is-archived">{item.is_archived ? '(Archived)' : ''}</h5>
                </div>
                <p className="trip-dates">
                    From <strong>{formatDate(item.start_date)}</strong> to <strong>{formatDate(item.end_date)}</strong>
                </p>
                <div className="trip-tags">
                    {item.is_owner && <span className="trip-tag trip-tag-owner">My Trip</span>}
                    {item.organization_id !== null && <span className="trip-tag trip-tag-organization">Organization Trip</span>}
                    {item.start_date <= current_date && item.end_date >= current_date && <span className="trip-tag trip-tag-in-progress">In-progress</span>}
                    {item.end_date < current_date && <span className="trip-tag trip-tag-completed">Completed</span>}
                </div>
            </div>
            <div className="trip-item-actions">
                <button
                    className="view-trip-details-button"
                    onClick={() => navigate(`/trips/${item.id}`, { state: { back_to: "/trips" } })}
                >
                    View Trip
                </button>
                {(can_manage || (item.is_archived && item.is_owner)) && (
                    <>
                        <button className="archive-button" onClick={() => {handleToggleArchiveTrip(item.id); }}>
                            {item.is_archived ? 'Unarchive Trip' : 'Archive Trip'}
                        </button>
                        <button className="delete-button" onClick={() => {set_pending_id(item.id); set_will_delete(true); }}>
                            Delete Trip
                        </button>
                    </>
                )}
                {can_leave && (
                    <button className="leave-trip-button" onClick={() => handleLeaveTrip(item.id)}>
                        Leave Trip
                    </button>
                )}
            </div>
        </div>
    );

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
            {!loading && !error && trips.length === 0 && <p className="trip-menu-empty">
                {currentTab === 'current-trips' ? 'No current trips.' : 'No archived trips.'}
            </p>}

            {trip_groups.map(group => group.trips.length > 0 && (
                <section key={group.title} className="trip-group">
                    <h2>{group.title}</h2>
                    <div className="trip-list">
                        {group.trips.map(item => render_trip(item, group.can_manage, group.can_leave, group))}
                    </div>
                </section>
            ))}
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