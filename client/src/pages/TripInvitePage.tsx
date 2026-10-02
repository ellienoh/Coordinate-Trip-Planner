import { useState } from 'react'

export default function TripInvitePage() {
    const [username_input, set_username_input] = useState('')
    const [sent_username, set_sent_username] = useState('')
    const [error_msg, set_error_msg] = useState('')

    function handle_submit(e: React.FormEvent) {
        e.preventDefault() 
        const trimmed_username = username_input.trim()

        if (!trimmed_username) {
            set_error_msg('Please enter a username.')
            return
        }

        set_error_msg('')
        set_sent_username(trimmed_username)
        set_username_input('')
    }

        function handle_change(e: React.ChangeEvent<HTMLInputElement>) {
            set_username_input(e.target.value)

            if (error_msg) {
                set_error_msg('')
            }
        }

        return (
            <div className="trip-invite-page">
                <div className="trip-invite-card">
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
                        />

                        {error_msg && (
                            <p className="invite-error" role="alert">
                                {error_msg}
                            </p>
                        )}


                        <button type="submit" className="invite-button">
                            Send Invite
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
