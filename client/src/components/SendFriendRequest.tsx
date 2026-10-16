import { useState } from "react";
import { API_BASE } from "../config";

interface Props {
  onSuccess?: () => void;
  initial_username?: string;
}

export default function SendFriendRequest({ onSuccess, initial_username }: Props) {
  const [username, set_username] = useState(initial_username ?? "");
  const [submitting, set_submitting] = useState(false);
  const [error, set_error] = useState<string | null>(null);
  const [success, set_success] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    set_submitting(true);
    set_error(null);
    set_success(null);

    try {
      const res = await fetch(`${API_BASE}/api/friend-requests`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ requestee_username: username.trim() }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to send request.");
      set_success(`Friend request sent to @${username.trim()}.`);
      set_username("");
      onSuccess?.();
    } catch (e: any) {
      set_error(e.message);
    } finally {
      set_submitting(false);
    }
  }

  return (
    <form className="invite-form" onSubmit={handleSubmit}>
      <label className="invite-label" htmlFor="friend-username-input">
        Username
      </label>
      <input
        id="friend-username-input"
        className={`invite-input${error ? " invite-input--error" : ""}`}
        type="text"
        placeholder="Enter username"
        value={username}
        onChange={(e) => set_username(e.target.value)}
        required
      />
      {error && <p className="invite-error">{error}</p>}
      {success && <p className="invite-success">{success}</p>}
      <button className="invite-button" type="submit" disabled={submitting}>
        {submitting ? "Sending..." : "Send Request"}
      </button>
    </form>
  );
}
