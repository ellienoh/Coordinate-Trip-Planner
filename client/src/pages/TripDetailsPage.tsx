import { useEffect, useState } from 'react'
import { useNavigate, useParams, useLocation } from 'react-router'
import { API_BASE } from '../config'

type TripInfo = {
    id: number
    title: string
    start_date: string
    end_date: string
    budget: string | null
    participants_can_edit: boolean
    owner_id: number
}

type Participant = {
    username: string
}

type CurrentUser = {
    id: number
    username: string
}

export default function TripDetailsPage() {
    const navigate = useNavigate()
    const { trip_id } = useParams()
    const location = useLocation()
    const just_joined = (location.state as { joined?: boolean } | null)?.joined === true
    const [trip, set_trip] = useState<TripInfo | null>(null)
    const [participants, set_participants] = useState<Participant[]>([])
    const [current_user, set_current_user] = useState<CurrentUser | null>(null)
    const [loading, set_loading] = useState(true)
    const [error, set_error] = useState('')

    useEffect(() => {
        Promise.all([
            fetch(`${API_BASE}/api/trips/${trip_id}`, { credentials: 'include' }),
            fetch(`${API_BASE}/api/trips/${trip_id}/participants`, { credentials: 'include' }),
            fetch(`${API_BASE}/api/auth/me`, { credentials: 'include' }),
        ])
            .then(async ([trip_res, parts_res, me_res]) => {
                if (!trip_res.ok) {
                    const err = Object.assign(new Error(), { status: trip_res.status })
                    throw err
                }
                if (!parts_res.ok) {
                    const err = Object.assign(new Error(), { status: parts_res.status })
                    throw err
                }
                const [trip_data, parts_data, me_data] = await Promise.all([
                    trip_res.json() as Promise<TripInfo>,
                    parts_res.json() as Promise<{ participants: Participant[] }>,
                    me_res.json(),
                ])
                set_trip(trip_data)
                set_participants(parts_data.participants)
                if (me_res.ok) set_current_user(me_data as CurrentUser)
            })
            .catch((err: unknown) => {
                const status = (err as { status?: number }).status
                if (status === 403) {
                    set_error("You don't have permission to view this trip.")
                } else if (status === 404) {
                    set_error('Trip not found.')
                } else {
                    set_error('Failed to load trip. Make sure you are logged in and try again.')
                }
            })
            .finally(() => set_loading(false))
    }, [trip_id])

    async function handle_remove(username: string) {
        if (!window.confirm(`Remove ${username} from this trip?`)) return
        const res = await fetch(
            `${API_BASE}/api/trips/${trip_id}/participants/${username}`,
            { method: 'DELETE', credentials: 'include' }
        )
        if (res.ok) {
            set_participants(prev => prev.filter(p => p.username !== username))
        } else {
            const data = await res.json()
            set_error(data.error || 'Failed to remove participant.')
        }
    }

    const is_owner =
        trip !== null && current_user !== null && trip.owner_id === current_user.id

    if (loading) return <p className="loading">Loading…</p>
    if (error) return <p className="error">{error}</p>

    return (
        <div className="trip-details-page">
            {just_joined && (
                <p className="invite-success" role="status">
                    You have successfully joined this trip!
                </p>
            )}
            {trip && (
                <div className="trip-info">
                    <h1>{trip.title}</h1>
                    {is_owner && (
                    <button className="edit-trip-button" onClick={() => navigate(`/trips/${trip.id}/edit-trip`)}>
                        Edit Trip
                    </button>
                    )}
                    {is_owner && (
                        <button
                            className="invite-user-button"
                            onClick={() => navigate(`/trips/${trip.id}/invite`)}
                            aria-label="Invite a user to this trip"
                        >
                            Invite User
                        </button>
                    )}
                    <p className="trip-id">Trip ID: {trip.id}</p>
                    <p className="trip-dates">{trip.start_date} to {trip.end_date}</p>
                    {trip.budget && <p className="trip-budget">Budget: ${trip.budget}</p>}
                </div>
            )}

            <h2>Participants</h2>

            {participants.length === 0 ? (
                <p>No participants yet.</p>
            ) : (
                <ul className="participant-list">
                    {participants.map(p => (
                        <li key={p.username} className="participant-item">
                            <span>{p.username}</span>
                            {is_owner && (
                                <button
                                    className="remove-participant-button"
                                    onClick={() => handle_remove(p.username)}
                                    aria-label={`Remove ${p.username} from trip`}
                                >
                                    Remove
                                </button>
                            )}
                        </li>
                    ))}
                </ul>
            )}
        </div>
    )
}
