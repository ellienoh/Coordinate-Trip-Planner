import { useState } from "react";
import { Link } from "react-router";
import { API_BASE } from "../config";

export default function ForgotPasswordPage() {
    const [email, set_email] = useState("");
    const [error, set_error] = useState("");
    const [submitting, set_submitting] = useState(false);
    const [submitted, set_submitted] = useState(false);

    async function handleSubmit(e: React.SubmitEvent<HTMLFormElement>) {
        e.preventDefault();
        if (!email.trim()) {
            set_error("Please enter your email address.");
            return;
        }
        set_error("");
        set_submitting(true);
        try {
            await fetch(`${API_BASE}/api/auth/forgot-password`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ email }),
            });
        } catch {
            // Always show the same message regardless of network errors
        } finally {
            set_submitting(false);
            set_submitted(true);
        }
    }

    return (
        <>
            <div className="auth-header">
                <h1>Reset Password</h1>
                <p>Enter your email to receive a reset link.</p>
            </div>

            <form className="auth-card" onSubmit={handleSubmit}>
                <label htmlFor="email">Email</label>
                <input
                    id="email"
                    type="email"
                    autoComplete="email"
                    value={email}
                    onChange={(e) => set_email(e.target.value)}
                    disabled={submitting || submitted}
                />

                <p className="auth-error">{error}</p>

                {submitted ? (
                    <p className="auth-info">
                        If that email is registered, a reset link has been sent.
                        Check your inbox.
                    </p>
                ) : (
                    <button type="submit" disabled={submitting}>
                        {submitting ? "Sending..." : "Send Reset Link"}
                    </button>
                )}

                <p>
                    <Link to="/login">Back to Login</Link>
                </p>
            </form>
        </>
    );
}
