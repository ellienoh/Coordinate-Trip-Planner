import { useState, useEffect } from 'react'
import { useNavigate, useParams } from 'react-router'
import { API_BASE } from '@/config'

export default function TripInvitePage() {
    const navigate = useNavigate()
    const { trip_id } = useParams()
    const [username_input, set_username_input] = useState('')
    const [sent_username, set_sent_username] = useState('')
    const [error_msg, set_error_msg] = useState('')
    const [submitting, set_submitting] = useState(false)
    const [my_username, set_my_username] = useState('')

    useEffect(() => {
        fetch(`${API_BASE}/api/auth/me`, { credentials: 'include' })
            .then(res => res.ok ? res.json() : null)
            .then(data => { if (data?.username) set_my_username(data.username) })
            .catch(() => {})
    }, [])

    async function handle_submit(e: React.FormEvent) {
        e.preventDefault()
        const trimmed = username_input.trim()

        if (!trimmed) {
            set_error_msg('Please enter a username.')
            return
        }

        if (my_username && trimmed.toLowerCase() === my_username.toLowerCase()) {
            set_error_msg('You cannot invite yourself to a trip.')
            return
        }

        set_submitting(true)
        set_error_msg('')
        set_sent_username('')

        try {
            const res = await fetch(
                `${API_BASE}/api/trips/${trip_id}/invitations`,
                {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    credentials: 'include',
                    body: JSON.stringify({ username: trimmed }),
                }
            )
            const data = await res.json()
            if (!res.ok) {
                set_error_msg(data.error || 'Failed to send invitation.')
                return
            }
            set_sent_username(trimmed)
            set_username_input('')
        } catch {
            set_error_msg('Network error. Please try again.')
        } finally {
            set_submitting(false)
        }
    }

    function handle_change(e: React.ChangeEvent<HTMLInputElement>) {
        set_username_input(e.target.value)
        if (error_msg) set_error_msg('')
    }

    return (
        <div className="trip-invite-page">
            <div className="trip-invite-card">
                <button
                    type="button"
                    className="back-button"
                    onClick={() => navigate(`/trips/${trip_id}`)}
                    aria-label="Back to trip"
                >
                    ← Back
                </button>
                <h1>Invite a user</h1>
                <p className="trip-invite-subtitle">
                    Enter a Coordinate username to invite them to this trip.
                </p>

                <form className="invite-form" onSubmit={handle_submit} noValidate>
                    <label htmlFor="username-input" className="invite-label">
                        Username
                    </label>

                    <input
                        id="username-input"
                        type="text"
                        className={`invite-input${error_msg ? ' invite-input--error' : ''}`}
                        placeholder="Enter username"
                        value={username_input}
                        onChange={handle_change}
                        autoComplete="off"
                        disabled={submitting}
                    />

                    {error_msg && (
                        <p className="invite-error" role="alert">
                            {error_msg}
                        </p>
                    )}

                    <button
                        type="submit"
                        className="invite-button"
                        disabled={submitting}
                    >
                        {submitting ? 'Sending…' : 'Send Invite'}
                    </button>
                </form>

                {sent_username && (
                    <p className="invite-success">
                        Invite sent to <strong>{sent_username}</strong>.
                    </p>
                )}
            </div>
        </div>
    )
}
