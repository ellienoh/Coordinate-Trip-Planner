import { useState } from "react";
import { Link, useNavigate } from "react-router";
import { API_BASE } from "@/config";
import PasswordInput from "@/components/PasswordInput";

export default function SignUpPage() {
    const navigate = useNavigate();
    const [username, set_username] = useState("");
    const [email, set_email] = useState("");
    const [password, set_password] = useState("");
    const [error, set_error] = useState("");
    const [submitting, set_submitting] = useState(false);


    async function handleSubmit(e: React.SubmitEvent<HTMLFormElement>) {
            e.preventDefault();
            if (!username || !password || !email) {
                set_error("Please fill in all fields.");
                return;
            }
    
            set_submitting(true);
            set_error("");
    
            try {
                const res = await fetch(
                    `${API_BASE}/api/auth/signup`,
                    {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        credentials: 'include',
                        body: JSON.stringify({ username, display_name: username, email, password }),
                    }
                )
                const data = await res.json()
                if (!res.ok) {
                    set_error(data.error || 'Signup failed.')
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
                <h1>Sign Up</h1>
                <p>Start Coordinating.</p>
            </div>

            <form className="auth-card" onSubmit={handleSubmit}>
                <label htmlFor="username">Username</label>
                <input
                    id="username"
                    type="text"
                    autoComplete="username"
                    value={username}
                    onChange={(e) => set_username(e.target.value)}
                    disabled={submitting}
                />

                <label htmlFor="email">Email</label>
                <input
                    id="email"
                    type="email"
                    autoComplete="email"
                    value={email}
                    onChange={(e) => set_email(e.target.value)}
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

                <p className="auth-error">{error}</p>

                <button type="submit" disabled={submitting}>
                    {submitting ? 'Signing up...' : 'Register'}
                </button>

                <p>
                    Already have an account? <Link to="/login">Log in</Link>
                </p>
            </form>
        </>
    );
}