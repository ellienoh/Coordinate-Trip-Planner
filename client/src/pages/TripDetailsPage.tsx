import { useEffect, useState } from 'react'
import { useParams } from 'react-router'
import { API_BASE } from '../config'

type Participant = {
    username: string
}

export default function TripDetailsPage() {
    const { trip_id } =  useParams()
    const [participants, set_participants] =
    useState<Participant[]>([])
    const [loading, set_loading] = useState(true)
    const [error, set_error] = useState('')

useEffect(() => {
    fetch(`${API_BASE}/api/trips/${trip_id}/participants`)
        .then(res => {
            if (!res.ok) throw new Error()
            return res.json()
        })
        .then((data: { participants: Participant[] }) => {
            set_participants(data.participants)
            set_loading(false)
        })
        .catch(() => {
            set_error('Failed to load participants.')
            set_loading(false)
        })
    }, [trip_id])

if (loading) return <p>loading...</p>
if (error) return <p>{error}</p>

return (
    <div className="trip-details-page">
        <h1>Participants</h1>
        {participants.length === 0 ? (
            <p>No participants yet.</p>
        ) : (
            <ul className="participant-list">
                {participants.map(p => (
                    <li key={p.username}>{p.username}</li>
                ))}
            </ul>
        )}
    </div>
    )
}
