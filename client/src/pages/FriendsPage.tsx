import { useState, useEffect, useCallback } from "react";
import { useLocation } from "react-router";
import { API_BASE } from "../config";
import SendFriendRequest from "../components/SendFriendRequest";

interface IncomingRequest {
  id: number;
  requester_username: string;
  requester_display_name: string | null;
  status: string;
}

interface Friend {
  id: number;
  username: string;
  display_name: string | null;
}

export default function FriendsPage() {
  const location = useLocation();
  const prefill_username =
    (location.state as { prefill_username?: string } | null)?.prefill_username;
  const [incoming, set_incoming] = useState<IncomingRequest[]>([]);
  const [friends, set_friends] = useState<Friend[]>([]);
  const [loading, set_loading] = useState(true);
  const [error, set_error] = useState<string | null>(null);
  const [unfriend_error, set_unfriend_error] = useState<string | null>(null);

  const fetchData = useCallback(async () => {
    try {
      const [in_res, fr_res] = await Promise.all([
        fetch(`${API_BASE}/api/friend-requests/incoming`, {
          credentials: "include",
        }),
        fetch(`${API_BASE}/api/friends`, { credentials: "include" }),
      ]);
      if (!in_res.ok || !fr_res.ok) throw new Error("Failed to load data.");
      const in_data = await in_res.json();
      const fr_data = await fr_res.json();
      set_incoming(in_data.requests);
      set_friends(fr_data.friends);
    } catch (e: any) {
      set_error(e.message);
    } finally {
      set_loading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  async function handleUnfriend(friendship_id: number, username: string) {
    if (!window.confirm(`Remove ${username} from your friends?`)) return;
    set_unfriend_error(null);
    const res = await fetch(`${API_BASE}/api/friend-requests/${friendship_id}`, {
      method: "DELETE",
      credentials: "include",
    });
    if (res.ok) {
      fetchData();
    } else {
      const data = await res.json().catch(() => ({}));
      set_unfriend_error(
        (data as { error?: string }).error || "Failed to remove friend."
      );
    }
  }

  async function handleRespond(req_id: number, action: "accept" | "decline") {
    const res = await fetch(`${API_BASE}/api/friend-requests/${req_id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ action }),
    });
    if (res.ok) {
      fetchData();
      window.dispatchEvent(new CustomEvent("friend-request-changed"));
    }
  }

  if (loading) {
    return (
      <div className="friends-page">
        <p className="friends-empty">Loading...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="friends-page">
        <p className="error">{error}</p>
      </div>
    );
  }

  return (
    <div className="friends-page">
      <h1>Friends</h1>

      <div className="friends-section">
        <h2>Add Friend</h2>
        <SendFriendRequest onSuccess={fetchData} initial_username={prefill_username} />
      </div>

      <div className="friends-section">
        <h2>Incoming Requests ({incoming.length})</h2>
        {incoming.length === 0 ? (
          <p className="friends-empty">No pending requests.</p>
        ) : (
          <ul className="request-list">
            {incoming.map((req) => (
              <li key={req.id} className="request-item">
                <span>
                  {req.requester_display_name || req.requester_username}
                  {req.requester_display_name && (
                    <span className="friends-username">
                      {" "}
                      @{req.requester_username}
                    </span>
                  )}
                </span>
                <div className="request-actions">
                  <button
                    className="accept-button"
                    onClick={() => handleRespond(req.id, "accept")}
                  >
                    Accept
                  </button>
                  <button
                    className="deny-button"
                    onClick={() => handleRespond(req.id, "decline")}
                  >
                    Deny
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="friends-section">
        <h2>Friends ({friends.length})</h2>
        {unfriend_error && (
          <p className="error" role="alert">
            {unfriend_error}
          </p>
        )}
        {friends.length === 0 ? (
          <p className="friends-empty">No friends yet.</p>
        ) : (
          <ul className="friend-list">
            {friends.map((f) => (
              <li key={f.username} className="friend-item">
                <span>
                  {f.display_name || f.username}
                  {f.display_name && (
                    <span className="friends-username"> @{f.username}</span>
                  )}
                </span>
                <button
                  className="unfriend-button"
                  onClick={() =>
                    handleUnfriend(f.id, f.display_name || f.username)
                  }
                >
                  Unfriend
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
