import { useState } from "react";
import { Link } from "react-router";

export default function SignUpPage() {
    const [username, set_username] = useState("");
    const [email, set_email] = useState("");
    const [password, set_password] = useState("");
    const [error, set_error] = useState("");


    const handleSubmit = (e: React.SubmitEvent<HTMLFormElement>) => {
        e.preventDefault();
        if (!username || !email || !password) {
            set_error("Please fill in all fields.");
            return;
        }
        set_error("");
        // TODO: send to the signup endpoint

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
                />

                <label htmlFor="email">Email</label>
                <input
                    id="email"
                    type="email"
                    autoComplete="email"
                    value={email}
                    onChange={(e) => set_email(e.target.value)}
                />

                <label htmlFor="password">Password</label>
                <input
                    id="password"
                    type="password"
                    autoComplete="current-password"
                    value={password}
                    onChange={(e) => set_password(e.target.value)}
                />

                <p className="auth-error">{error}</p>

                <button type="submit">Register</button>

                <p>
                    Already have an account? <Link to="/login">Log in</Link>
                </p>
            </form>
        </>
    );
}