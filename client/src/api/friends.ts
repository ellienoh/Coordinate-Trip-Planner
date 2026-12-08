import { API_BASE } from "@/config";

export type Friend = {
  id: number;
  username: string;
  display_name: string | null;
  profile_picture_url: string | null;
  friend_request_id: number;
};

export async function get_friends(): Promise<Friend[]> {
  const res = await fetch(`${API_BASE}/api/friends`, { credentials: "include" });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error ?? "Could not load friends.");
  return data.friends;
}

export async function send_friend_request(username: string): Promise<void> {
  const res = await fetch(`${API_BASE}/api/friend-requests`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ requestee_username: username }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error ?? "Failed to send request.");
}