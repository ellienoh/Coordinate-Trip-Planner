import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router'
import { API_BASE } from '@/config'

type PendingInvitation = {
    id: number
    trip_id: number
    trip_title: string
    inviter_username: string
}

type PendingOrganizationInvitation = {
    id: number
    organization_id: number
    organization_title: string
    inviter_username: string
}

export default function InvitationsPage() {
    const navigate = useNavigate()
    const [invitations, set_invitations] = useState<PendingInvitation[]>([])
    const [organization_invitations, set_organization_invitations] = useState<PendingOrganizationInvitation[]>([])
    const [loading, set_loading] = useState(true)
    const [error, set_error] = useState('')
    const [responding, set_responding] = useState<number | null>(null)

    useEffect(() => {
        Promise.all([
            fetch(`${API_BASE}/api/trips/invitations/pending`, { credentials: 'include' }),
            fetch(`${API_BASE}/api/orgs/invitations/pending`, { credentials: 'include' }),
        ])
            .then(async ([trip_res, org_res]) => {
                if (!trip_res.ok || !org_res.ok) throw new Error()
                return Promise.all([trip_res.json(), org_res.json()])
            })
            .then(([trip_data, org_data]) => {
                set_invitations(trip_data.invitations)
                set_organization_invitations(org_data.invitations)
            })
            .catch(() => set_error('Failed to load invitations. Make sure you are logged in.'))
            .finally(() => set_loading(false))
    }, [])

    async function handle_organization_respond(
        invitation_id: number,
        status: 'accepted' | 'declined'
    ) {
        set_responding(invitation_id)
        set_error('')
        try {
            const res = await fetch(
                `${API_BASE}/api/orgs/invitations/${invitation_id}`,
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
            set_organization_invitations(prev => prev.filter(i => i.id !== invitation_id))
        } catch {
            set_error('Network error. Please try again.')
        } finally {
            set_responding(null)
        }
    }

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
            <h1>Invitations</h1>

            {error && <p className="error" role="alert">{error}</p>}

            {!loading && invitations.length === 0 && organization_invitations.length === 0 ? (
                <p className="invitations-empty">No pending invitations.</p>
            ) : (
                <>
                    <h2>Trip Invitations</h2>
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
                    <h2>Organization Invitations</h2>
                    <ul className="invitations-list">
                    {organization_invitations.map(inv => (
                        <li key={inv.id} className="invitation-item">
                            <div className="invitation-info">
                                <span className="invitation-trip-title">{inv.organization_title}</span>
                                <span className="invitation-from">Invited by {inv.inviter_username}</span>
                            </div>
                            <div className="invitation-actions">
                                <button
                                    className="invitation-accept-button"
                                    disabled={responding === inv.id}
                                    onClick={() => handle_organization_respond(inv.id, 'accepted')}
                                >
                                    Accept
                                </button>
                                <button
                                    className="invitation-decline-button"
                                    disabled={responding === inv.id}
                                    onClick={() => handle_organization_respond(inv.id, 'declined')}
                                >
                                    Decline
                                </button>
                            </div>
                        </li>
                    ))}
                    </ul>
                </>
            )}
        </div>
    )
}
