import { useEffect, useState } from 'react'
import { useParams } from 'react-router'
import { API_BASE } from '../config'
import { useNavigate } from 'react-router'

type TripInfo = {
    id: number
    title: string
    start_date: string
    end_date: string
    budget: string | null
    participants_can_edit: boolean
}

type Participant = {
    username: string
}

export default function TripDetailsPage() {
    const navigate = useNavigate()
    const { trip_id } = useParams()
    const [trip, set_trip] = useState<TripInfo | null>(null)
    const [participants, set_participants] = useState<Participant[]>([])
    const [loading, set_loading] = useState(true)
    const [error, set_error] = useState('')

    useEffect(() => {
        Promise.all([
            fetch(`${API_BASE}/api/trips/${trip_id}`),
            fetch(`${API_BASE}/api/trips/${trip_id}/participants`),
        ])
            .then(async ([trip_res, parts_res]) => {
                if (!trip_res.ok || !parts_res.ok) throw new Error()
                const [trip_data, parts_data] = await Promise.all([
                    trip_res.json() as Promise<TripInfo>,
                    parts_res.json() as Promise<{ participants: Participant[] }>,
                ])
                set_trip(trip_data)
                set_participants(parts_data.participants)
            })
            .catch(() => set_error('Failed to load trip.'))
            .finally(() => set_loading(false))
    }, [trip_id])


    if (loading) return <p className="loading">Loading…</p>
    if (error) return <p className="error">{error + ' Make sure you are logged in and try again.'}</p>

    return (
        <div className="trip-details-page">
            {trip && (
                <div className="trip-info">
                    <h1>{trip.title}</h1>
                    <button className="back-button" onClick={() => navigate('/trips')}>
                        Back to Trips
                    </button>
                    <button className="edit-trip-button" onClick={() => navigate(`/trips/${trip.id}/edit-trip`)}>
                        Edit Trip
                    </button>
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
                        </li>
                    ))}
                </ul>
            )}
        </div>
    )
}
