import { useState, useEffect, useCallback } from "react";
import { Link, useSearchParams } from "react-router";
import { API_BASE } from "@/config";
import Avatar from "@/components/Avatar";
import MessageButton from "@/components/MessageButton";
import SendFriendRequest from "@/components/SendFriendRequest";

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
  profile_picture_url: string | null;
  friend_request_id: number;
}

export default function FriendsPage() {
  const [searchParams] = useSearchParams();
  const initial_username = searchParams.get("username") ?? "";

  const [incoming, set_incoming] = useState<IncomingRequest[]>([]);
  const [friends, set_friends] = useState<Friend[]>([]);
  const [loading, set_loading] = useState(true);
  const [error, set_error] = useState<string | null>(null);
  const [removing_id, set_removing_id] = useState<number | null>(null);
  const [remove_error, set_remove_error] = useState<string | null>(null);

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

  async function handleRemove(fr_id: number) {
    set_remove_error(null);
    set_removing_id(fr_id);
    try {
      const res = await fetch(`${API_BASE}/api/friend-requests/${fr_id}`, {
        method: "DELETE",
        credentials: "include",
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        set_remove_error(data.error ?? "Could not remove friend.");
        return;
      }
      set_friends((prev) => prev.filter((f) => f.friend_request_id !== fr_id));
    } finally {
      set_removing_id(null);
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
        <SendFriendRequest
            key={initial_username}
            initialUsername={initial_username}
            onSuccess={fetchData}
          />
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
        {remove_error && <p className="error">{remove_error}</p>}
        {friends.length === 0 ? (
          <p className="friends-empty">No friends yet.</p>
        ) : (
          <ul className="friend-list">
            {friends.map((f) => (
              <li key={f.username} className="friend-item">
                <Link
                  to={`/users/${encodeURIComponent(f.username)}`}
                  className="friend-identity"
                >
                  <Avatar
                    name={f.display_name ?? f.username}
                    src={f.profile_picture_url}
                    size={36}
                  />
                  <span>
                    {f.display_name || f.username}
                    {f.display_name && (
                      <span className="friends-username"> @{f.username}</span>
                    )}
                  </span>
                </Link>
                <div className="friend-actions">
                  <MessageButton user_id={f.id} />
                  <button
                    className="deny-button"
                    disabled={removing_id === f.friend_request_id}
                    onClick={() => {
                      if (
                        window.confirm(
                          `Remove ${f.display_name ?? f.username} from your friends?`
                        )
                      ) {
                        handleRemove(f.friend_request_id);
                      }
                    }}
                  >
                    {removing_id === f.friend_request_id ? "Removing…" : "Remove"}
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
