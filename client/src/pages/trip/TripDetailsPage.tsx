import { useEffect, useState } from 'react'
import { useNavigate, useParams, useLocation } from 'react-router'
import { API_BASE } from '@/config'
import ParticipantsList, { type Participant } from '@/components/ParticipantsList'

type TripInfo = {
    id: number
    title: string
    start_date: string
    end_date: string
    budget: string | null
    participants_can_edit: boolean
    owner_id: number
    owner_username: string
    is_owner: boolean
    can_edit: boolean
}

type CurrentUser = {
    id: number
    username: string
}

type Suggestion = {
    id: number
    submitter_username: string
    note: string
    status: string
    created_at: string
}

const MAX_SUGGEST_NOTE = 2000

export default function TripDetailsPage() {
    const navigate = useNavigate()
    const { trip_id } = useParams()
    const location = useLocation()
    const state = location.state as { joined?: boolean } | null
    const just_joined = state?.joined === true

    const [trip, set_trip] = useState<TripInfo | null>(null)
    const [participants, set_participants] = useState<Participant[]>([])
    const [current_user, set_current_user] = useState<CurrentUser | null>(null)
    const [loading, set_loading] = useState(true)
    const [error, set_error] = useState('')

    // Pending invitation for this trip, derived from API (not location.state)
    const [pending_invitation_id, set_pending_invitation_id] = useState<number | null>(null)

    // Invitation respond state
    const [inv_responding, set_inv_responding] = useState(false)
    const [inv_error, set_inv_error] = useState('')

    // Owner suggestions-view state
    const [suggestions, set_suggestions] = useState<Suggestion[]>([])
    const [suggestions_loading, set_suggestions_loading] = useState(false)
    const [suggestions_error, set_suggestions_error] = useState('')
    const [show_suggestions, set_show_suggestions] = useState(false)

    // Suggest-a-change state
    const [show_suggest, set_show_suggest] = useState(false)
    const [suggest_note, set_suggest_note] = useState('')
    const [suggest_submitting, set_suggest_submitting] = useState(false)
    const [suggest_error, set_suggest_error] = useState('')
    const [suggest_success, set_suggest_success] = useState(false)

    // Edit toggle state
    const [pending_toggles, set_pending_toggles] = useState<Set<string>>(new Set())

    useEffect(() => {
        Promise.all([
            fetch(`${API_BASE}/api/trips/${trip_id}`, { credentials: 'include' }),
            fetch(`${API_BASE}/api/trips/${trip_id}/participants`, { credentials: 'include' }),
            fetch(`${API_BASE}/api/auth/me`, { credentials: 'include' }),
            fetch(`${API_BASE}/api/trips/invitations/pending`, { credentials: 'include' }),
        ])
            .then(async ([trip_res, parts_res, me_res, inv_res]) => {
                if (trip_res.status === 401 || parts_res.status === 401) {
                    throw new Error('Failed to load trip. Make sure you are logged in and try again.')
                }
                if (trip_res.status === 403 || parts_res.status === 403) {
                    throw new Error('You do not have access to this trip.')
                }
                if (!trip_res.ok || !parts_res.ok) {
                    throw new Error('Failed to load trip.')
                }
                const [trip_data, parts_data, me_data] = await Promise.all([
                    trip_res.json() as Promise<TripInfo>,
                    parts_res.json() as Promise<{ participants: Participant[] }>,
                    me_res.json(),
                ])
                set_trip(trip_data)
                set_participants(parts_data.participants)
                if (me_res.ok) set_current_user(me_data as CurrentUser)
                if (inv_res.ok) {
                    const inv_data = await inv_res.json() as {
                        invitations: Array<{ id: number; trip_id: number }>
                    }
                    const match = inv_data.invitations.find(
                        i => i.trip_id === Number(trip_id)
                    )
                    if (match) set_pending_invitation_id(match.id)
                }
            })
            .catch((e: unknown) => set_error(e instanceof Error ? e.message : 'Failed to load trip.'))
            .finally(() => set_loading(false))
    }, [trip_id])

    const is_owner = trip?.is_owner ?? false
    const can_edit = trip?.can_edit ?? false

    useEffect(() => {
        if (!is_owner) return
        set_suggestions_loading(true)
        fetch(`${API_BASE}/api/trips/${trip_id}/suggestions`, { credentials: 'include' })
            .then(res => res.ok ? res.json() : Promise.reject())
            .then(data => set_suggestions((data as { suggestions: Suggestion[] }).suggestions))
            .catch(() => set_suggestions_error('Failed to load suggestions.'))
            .finally(() => set_suggestions_loading(false))
    }, [is_owner, trip_id])

    async function handle_leave() {
        if (!window.confirm('Leave this trip? Your availability and suggested changes will be removed.')) return
        const res = await fetch(
            `${API_BASE}/api/trips/${trip_id}/leave`,
            { method: 'DELETE', credentials: 'include' }
        )
        if (res.ok) {
            navigate('/trips')
        } else {
            const data = await res.json()
            set_error(data.error || 'Failed to leave trip.')
        }
    }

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

    async function handle_toggle_edit(username: string, new_value: boolean) {
        const set_flag = (value: boolean) =>
            set_participants(prev => prev.map(p => p.username === username ? { ...p, can_edit: value } : p))

        set_flag(new_value)
        set_pending_toggles(prev => new Set(prev).add(username))
        try {
            const res = await fetch(
                `${API_BASE}/api/trips/${trip_id}/participants/${encodeURIComponent(username)}`,
                {
                    method: 'PATCH',
                    headers: { 'Content-Type': 'application/json' },
                    credentials: 'include',
                    body: JSON.stringify({ can_edit:new_value }),
                }
            )
            if (!res.ok) {
                const data = await res.json().catch(() => ({}))
                throw new Error(data.error || 'Failed to update permission.')
            }
        } catch (e) {
            set_flag(!new_value)
            set_error(e instanceof Error ? e.message : 'Failed to update permission.')
        } finally {
            set_pending_toggles(prev => {
                const next = new Set(prev)
                next.delete(username)
                return next
            })
        }
    }

    async function handle_invitation_respond(status: 'accepted' | 'declined') {
        if (!pending_invitation_id) return
        set_inv_responding(true)
        set_inv_error('')
        try {
            const res = await fetch(
                `${API_BASE}/api/trips/invitations/${pending_invitation_id}`,
                {
                    method: 'PATCH',
                    headers: { 'Content-Type': 'application/json' },
                    credentials: 'include',
                    body: JSON.stringify({ status }),
                }
            )
            if (!res.ok) {
                const data = await res.json()
                set_inv_error(data.error || 'Failed to respond to invitation.')
                return
            }
            set_pending_invitation_id(null)
            if (status === 'accepted') {
                navigate(`/trips/${trip_id}`, { replace: true, state: { joined: true } })
            } else {
                navigate('/invitations')
            }
        } catch {
            set_inv_error('Network error. Please try again.')
        } finally {
            set_inv_responding(false)
        }
    }

    async function handle_suggest_submit(e: React.FormEvent) {
        e.preventDefault()
        const trimmed = suggest_note.trim()
        if (!trimmed) {
            set_suggest_error('Please describe your suggested change.')
            return
        }
        set_suggest_submitting(true)
        set_suggest_error('')
        try {
            const res = await fetch(
                `${API_BASE}/api/trips/${trip_id}/suggestions`,
                {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    credentials: 'include',
                    body: JSON.stringify({ note: trimmed }),
                }
            )
            if (!res.ok) {
                const data = await res.json()
                set_suggest_error(data.error || 'Failed to submit suggestion.')
                return
            }
            set_suggest_success(true)
            set_suggest_note('')
            set_show_suggest(false)
        } catch {
            set_suggest_error('Network error. Please try again.')
        } finally {
            set_suggest_submitting(false)
        }
    }

    const is_participant =
        current_user !== null && participants.some(p => p.username === current_user.username)
    const show_invitation_banner = pending_invitation_id !== null && !is_owner && !is_participant
    const can_suggest = !is_owner && (is_participant || pending_invitation_id !== null)

    if (loading) return <p className="loading">Loading…</p>
    if (error) return <p className="error">{error}</p>

    return (
        <div className="trip-details-page">
            {show_invitation_banner && (
                <div className="invitation-banner">
                    <p>You've been invited to this trip. Review the details and itinerary, then respond below.</p>
                    {inv_error && <p className="error" role="alert">{inv_error}</p>}
                    <div className="invitation-actions">
                        <button
                            className="invitation-accept-button"
                            disabled={inv_responding}
                            onClick={() => handle_invitation_respond('accepted')}
                        >
                            {inv_responding ? 'Updating…' : 'Accept Invitation'}
                        </button>
                        <button
                            className="invitation-decline-button"
                            disabled={inv_responding}
                            onClick={() => handle_invitation_respond('declined')}
                        >
                            {inv_responding ? 'Updating…' : 'Decline'}
                        </button>
                    </div>
                </div>
            )}
            {just_joined && (
                <p className="invite-success" role="status">
                    You have successfully joined this trip!
                </p>
            )}
            {trip && (
                <div className="trip-info">
                    <h1>{trip.title}</h1>
                    {can_edit && (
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
                    {is_participant && !is_owner && (
                        <button className="leave-trip-button" onClick={handle_leave}>
                            Leave Trip
                        </button>
                    )}
                    <p className="trip-id">Trip ID: {trip.id}</p>
                    <p className="trip-dates">{trip.start_date} to {trip.end_date}</p>
                    {trip.budget && <p className="trip-budget">Budget: ${trip.budget}</p>}
                </div>
            )}

            {is_owner && (
                <div className="suggestions-section">
                    <button
                        className="suggestions-toggle"
                        onClick={() => set_show_suggestions(v => !v)}
                        aria-expanded={show_suggestions}
                    >
                        Suggested Changes
                        {suggestions.length > 0 && (
                            <span className="nav-badge">{suggestions.length}</span>
                        )}
                    </button>
                    {show_suggestions && (
                        <div className="suggestions-panel">
                            {suggestions_loading && <p className="loading">Loading…</p>}
                            {suggestions_error && (
                                <p className="error" role="alert">{suggestions_error}</p>
                            )}
                            {!suggestions_loading && !suggestions_error && suggestions.length === 0 && (
                                <p className="suggestions-empty">No pending suggestions.</p>
                            )}
                            {suggestions.map(s => (
                                <div key={s.id} className="suggestion-item">
                                    <p className="suggestion-meta">
                                        {s.submitter_username} &middot;{' '}
                                        {new Date(s.created_at).toLocaleDateString()}
                                    </p>
                                    <p className="suggestion-note">{s.note}</p>
                                </div>
                            ))}
                        </div>
                    )}
                </div>
            )}

            {can_suggest && (
                <div className="suggest-section">
                    {suggest_success && (
                        <p className="suggest-success" role="status">
                            Your suggestion has been submitted.
                        </p>
                    )}
                    {!show_suggest ? (
                        <button
                            className="suggest-button"
                            onClick={() => {
                                set_show_suggest(true)
                                set_suggest_success(false)
                            }}
                        >
                            Suggest a Change
                        </button>
                    ) : (
                        <form className="suggest-form" onSubmit={handle_suggest_submit} noValidate>
                            <label htmlFor="suggest-note" className="suggest-label">
                                Describe your suggested change
                            </label>
                            <textarea
                                id="suggest-note"
                                className="suggest-textarea"
                                value={suggest_note}
                                onChange={e => set_suggest_note(e.target.value)}
                                maxLength={MAX_SUGGEST_NOTE}
                                rows={4}
                                disabled={suggest_submitting}
                                placeholder="e.g. Could we shift the dates by a week? I'd also love to add a museum stop on day 2."
                            />
                            <p className="suggest-char-count">
                                {suggest_note.length} / {MAX_SUGGEST_NOTE}
                            </p>
                            {suggest_error && (
                                <p className="error" role="alert">{suggest_error}</p>
                            )}
                            <div className="suggest-actions">
                                <button
                                    type="submit"
                                    className="suggest-submit-button"
                                    disabled={suggest_submitting}
                                >
                                    {suggest_submitting ? 'Submitting…' : 'Submit Suggestion'}
                                </button>
                                <button
                                    type="button"
                                    className="suggest-cancel-button"
                                    disabled={suggest_submitting}
                                    onClick={() => {
                                        set_show_suggest(false)
                                        set_suggest_note('')
                                        set_suggest_error('')
                                    }}
                                >
                                    Cancel
                                </button>
                            </div>
                        </form>
                    )}
                </div>
            )}

            {
                
            }

            <h2>Participants</h2>

            {trip && (
                <ParticipantsList
                    owner_username={trip.owner_username}
                    participants={participants}
                    is_owner={is_owner}
                    pending_usernames={pending_toggles}
                    on_remove={handle_remove}
                    on_toggle_edit={handle_toggle_edit}
                />
            )}
        </div>
    )
}
