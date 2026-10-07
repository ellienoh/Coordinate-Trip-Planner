import { useState } from "react";
import { Link } from "react-router";

export default function LoginPage() {
    const [email, set_email] = useState("");
    const [password, set_password] = useState("");
    const [error, set_error] = useState("");

    const handleSubmit = (e: React.SubmitEvent<HTMLFormElement>) => {
        e.preventDefault();
        if (!email || !password) {
            set_error("Please enter your email and password.");
            return;
        }
        set_error("");
        // TODO: send to the login endpoint

    };

    return (
        <>
            <div className = "auth-header">
                <h1>Login</h1>
                <p>Welcome back, plan your next trip.</p>
            </div>

            <form className="auth-card" onSubmit={handleSubmit}>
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

                {/* <Link to="/forgot-password">
                    Forgot password?
                </Link> */}

                <p className="auth-error">{error}</p>

                <button type="submit">Log In</button>

                <p>
                    Don't have an account? <Link to="/signup">Sign up</Link>
                </p>
            </form>
        </>
    );
}