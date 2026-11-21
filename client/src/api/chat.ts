import { API_BASE } from "@/config";

export async function get_chat_token() {
  const res = await fetch(`${API_BASE}/api/chat/token`, { credentials: "include" });
  if (!res.ok) throw new Error(res.status === 401 ? "unauthorized" : "token_failed");
  return res.json() as Promise<{ api_key: string; token: string; user_id: string; name: string }>;
}

export async function start_dm(user_id: number): Promise<{ channel_id: string; cid: string }> {
  const res = await fetch(`${API_BASE}/api/chat/dm/${user_id}`, {
    method: "POST",
    credentials: "include",
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error ?? "Couldn't start the conversation.");
  return data;
}

export async function start_org_chat(
  org_id: number,
): Promise<{ channel_id: string; cid: string }> {
  const res = await fetch(`${API_BASE}/api/chat/org_chat/${org_id}`, {
    method: "POST",
    credentials: "include",
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error ?? "Couldn't start the organization chat.");
  return data;
}