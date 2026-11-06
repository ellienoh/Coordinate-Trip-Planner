import { useState } from "react";
import { Link, useSearchParams } from "react-router";
import { API_BASE } from "@/config";
import PasswordInput from "@/components/PasswordInput";

const MIN_PASSWORD_LENGTH = 8;
const MAX_PASSWORD_LENGTH = 128;

export default function ResetPasswordPage() {
    const [searchParams] = useSearchParams();
    const token = searchParams.get("token");
    const [new_password, set_new_password] = useState("");
    const [confirm_password, set_confirm_password] = useState("");
    const [error, set_error] = useState("");
    const [submitting, set_submitting] = useState(false);
    const [success, set_success] = useState(false);

    if (!token) {
        return (
            <>
                <div className="auth-header">
                    <h1>Reset Password</h1>
                </div>
                <div className="auth-card">
                    <p className="auth-error">
                        This password reset link is invalid or missing.
                    </p>
                    <p>
                        <Link to="/forgot-password">Request a new link</Link>
                    </p>
                </div>
            </>
        );
    }

    async function handleSubmit(e: React.SubmitEvent<HTMLFormElement>) {
        e.preventDefault();
        if (!new_password || !confirm_password) {
            set_error("Please fill in both password fields.");
            return;
        }
        if (
            new_password.length < MIN_PASSWORD_LENGTH ||
            new_password.length > MAX_PASSWORD_LENGTH
        ) {
            set_error(
                `Password must be ${MIN_PASSWORD_LENGTH}–${MAX_PASSWORD_LENGTH} characters.`
            );
            return;
        }
        if (new_password !== confirm_password) {
            set_error("Passwords do not match.");
            return;
        }
        set_error("");
        set_submitting(true);
        try {
            const res = await fetch(`${API_BASE}/api/auth/reset-password`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ token, password: new_password }),
            });
            const body = await res.json();
            if (res.ok) {
                set_success(true);
            } else {
                set_error(body.error ?? "Something went wrong. Please try again.");
            }
        } catch {
            set_error("Could not reach the server. Please check your connection.");
        } finally {
            set_submitting(false);
        }
    }

    if (success) {
        return (
            <>
                <div className="auth-header">
                    <h1>Password Updated</h1>
                </div>
                <div className="auth-card">
                    <p className="auth-info">
                        Your password has been updated. You can now log in with your new
                        password.
                    </p>
                    <p>
                        <Link to="/login">Go to Login</Link>
                    </p>
                </div>
            </>
        );
    }

    return (
        <>
            <div className="auth-header">
                <h1>Reset Password</h1>
                <p>Enter a new password for your account.</p>
            </div>

            <form className="auth-card" onSubmit={handleSubmit}>
                <label htmlFor="new_password">New Password</label>
                <PasswordInput
                    id="new_password"
                    autoComplete="new-password"
                    value={new_password}
                    onChange={(e) => set_new_password(e.target.value)}
                    disabled={submitting}
                    label="new password"
                />

                <label htmlFor="confirm_password">Confirm Password</label>
                <PasswordInput
                    id="confirm_password"
                    autoComplete="new-password"
                    value={confirm_password}
                    onChange={(e) => set_confirm_password(e.target.value)}
                    disabled={submitting}
                    label="confirm password"
                />

                <p className="auth-error">{error}</p>

                <button type="submit" disabled={submitting}>
                    {submitting ? "Updating..." : "Reset Password"}
                </button>

                <p>
                    <Link to="/login">Back to Login</Link>
                </p>
            </form>
        </>
    );
}
