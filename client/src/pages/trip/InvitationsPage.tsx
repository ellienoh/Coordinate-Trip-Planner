import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router'
import { API_BASE } from '@/config'

type PendingInvitation = {
    id: number
    trip_id: number
    trip_title: string
    inviter_username: string
}

export default function InvitationsPage() {
    const navigate = useNavigate()
    const [invitations, set_invitations] = useState<PendingInvitation[]>([])
    const [loading, set_loading] = useState(true)
    const [error, set_error] = useState('')
    const [responding, set_responding] = useState<number | null>(null)

    useEffect(() => {
        fetch(`${API_BASE}/api/trips/invitations/pending`, { credentials: 'include' })
            .then(res => {
                if (!res.ok) throw new Error()
                return res.json()
            })
            .then(data => set_invitations(data.invitations))
            .catch(() => set_error('Failed to load invitations. Make sure you are logged in.'))
            .finally(() => set_loading(false))
    }, [])

    async function handle_respond(
        invitation_id: number,
        trip_id: number,
        status: 'accepted' | 'declined'
    ) {
        set_responding(invitation_id)
        set_error('')
        try {
            const res = await fetch(
                `${API_BASE}/api/trips/invitations/${invitation_id}`,
                {
                    method: 'PATCH',
                    headers: { 'Content-Type': 'application/json' },
                    credentials: 'include',
                    body: JSON.stringify({ status }),
                }
            )
            if (!res.ok) {
                const data = await res.json()
                set_error(data.error || 'Failed to respond to invitation.')
                return
            }
            set_invitations(prev => prev.filter(i => i.id !== invitation_id))
            if (status === 'accepted') {
                navigate(`/trips/${trip_id}`, { state: { joined: true } })
            }
        } catch {
            set_error('Network error. Please try again.')
        } finally {
            set_responding(null)
        }
    }

    if (loading) return <p className="loading">Loading…</p>

    return (
        <div className="invitations-page">
            <h1>Trip Invitations</h1>

            {error && <p className="error" role="alert">{error}</p>}

            {!loading && invitations.length === 0 ? (
                <p className="invitations-empty">No pending invitations.</p>
            ) : (
                <ul className="invitations-list">
                    {invitations.map(inv => (
                        <li key={inv.id} className="invitation-item">
                            <div className="invitation-info">
                                <span className="invitation-trip-title">{inv.trip_title}</span>
                                <span className="invitation-from">
                                    Invited by {inv.inviter_username}
                                </span>
                            </div>
                            <div className="invitation-actions">
                                <button
                                    className="invitation-view-button"
                                    onClick={() => navigate(`/trips/${inv.trip_id}`)}
                                >
                                    View Trip
                                </button>
                                <button
                                    className="invitation-accept-button"
                                    disabled={responding === inv.id}
                                    onClick={() => handle_respond(inv.id, inv.trip_id, 'accepted')}
                                >
                                    Accept
                                </button>
                                <button
                                    className="invitation-decline-button"
                                    disabled={responding === inv.id}
                                    onClick={() => handle_respond(inv.id, inv.trip_id, 'declined')}
                                >
                                    Decline
                                </button>
                            </div>
                        </li>
                    ))}
                </ul>
            )}
        </div>
    )
}
