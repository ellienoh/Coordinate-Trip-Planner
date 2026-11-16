export async function getChatToken(): Promise<{
  api_key: string; token: string; user_id: string; name: string;
}> {
  const res = await fetch("/api/chat/token");
  if (!res.ok) throw new Error(res.status === 401 ? "unauthorized" : "token_failed");
  return res.json() as Promise<{ api_key: string; token: string; user_id: string; name: string }>;
}

export async function startDm(userId: number): Promise<{ channel_id: string; cid: string }> {
  const res = await fetch(`/api/chat/dm/${userId}`, { method: "POST" });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error ?? "Could not start conversation");
  return data;
}