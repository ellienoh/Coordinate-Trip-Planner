import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router";
import { API_BASE } from "@/config";
import PasswordInput from "@/components/PasswordInput";

export default function LoginPage() {
    const navigate = useNavigate();
    const [searchParams] = useSearchParams();
    const account_deleted = searchParams.get("deleted") === "1";
    const [identifier, set_identifier] = useState("");
    const [password, set_password] = useState("");
    const [error, set_error] = useState("");
    const [submitting, set_submitting] = useState(false);

    async function handleSubmit(e: React.SubmitEvent<HTMLFormElement>) {
        e.preventDefault();
        if (!identifier.trim() || !password) {
            set_error("Please enter your identifier and password.");
            return;
        }

        set_submitting(true);
        set_error("");

        try {
            const res = await fetch(
                `${API_BASE}/api/auth/login`,
                {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    credentials: 'include',
                    body: JSON.stringify({ identifier, password }),
                }
            )
            const data = await res.json()
            if (!res.ok) {
                set_error(data.error || 'Login failed.')
                return
            }
            navigate('/home')
        } catch {
            set_error('An error occurred. Please try again.')
        } finally {
            set_submitting(false)
        }
        
    };

    return (
        <>
            <div className = "auth-header">
                <h1>Login</h1>
                <p>Welcome back, plan your next trip.</p>
            </div>

            <form className="auth-card" onSubmit={handleSubmit}>
                <label htmlFor="identifier">Username or Email</label>
                <input
                    id="identifier"
                    type="text"
                    autoComplete="username"
                    value={identifier}
                    onChange={(e) => set_identifier(e.target.value)}
                    disabled={submitting}
                />

                <label htmlFor="password">Password</label>
                <PasswordInput
                    id="password"
                    autoComplete="current-password"
                    value={password}
                    onChange={(e) => set_password(e.target.value)}
                    disabled={submitting}
                />

                <p className="auth-forgot">
                    <Link to="/forgot-password">Forgot password?</Link>
                </p>

                {account_deleted && (
                    <p className="auth-success">
                        Your account has been deleted.
                    </p>
                )}

                <p className="auth-error">{error}</p>

                <button type="submit" disabled={submitting}>
                    {submitting ? 'Logging in...' : 'Login'}
                </button>

                <p>
                    Don't have an account? <Link to="/signup">Sign up</Link>
                </p>
            </form>
        </>
    );
}