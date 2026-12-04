import { API_BASE } from "@/config";

async function error_message(
  res: Response, 
  fallback: string): Promise<string> {
  try {
    const body = await res.json();
    return typeof body?.error === "string" ? body.error : fallback;
  } catch {
    return `${fallback} (${res.status})`;
  }
}

export type CreatedGroup = {
  channel_id: string;
  cid: string;
  name: string;
  owner_id: number;
  member_ids: number[];
};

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

export type OrgChatRoom = {
  channel_id: string;
  cid: string;
  name: string | null;
  is_default: boolean;
  member_ids: string[];
  moderator_ids?: string[];
};

export async function list_org_chat_rooms(org_id: string): Promise<OrgChatRoom[]> {
  const res = await fetch(`${API_BASE}/api/chat/org/${org_id}/chats`, {
    credentials: "include",
  });
  const data = (await res.json()) as { chats: OrgChatRoom[]; error?: string };
  if (!res.ok) throw new Error(data.error ?? "Couldn't load organization chats.");
  if (!Array.isArray(data.chats)) throw new Error("Chat list response was invalid.");
  return data.chats;
}

export async function create_org_chat_room(
  org_id: string,
  name: string,
): Promise<{ channel_id: string; cid: string }> {
  const res = await fetch(`${API_BASE}/api/chat/org/${org_id}/chats`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
  const data = (await res.json()) as {
    channel_id?: string;
    cid?: string;
    error?: string;
  };
  if (!res.ok) throw new Error(data.error ?? "Couldn't create the chat.");
  if (!data.channel_id || !data.cid) throw new Error("Chat response was incomplete.");
  return { channel_id: data.channel_id, cid: data.cid };
}

export async function delete_org_chat_room(
  org_id: string,
  channel_id: string,
): Promise<void> {
  const res = await fetch(
    `${API_BASE}/api/chat/org/${org_id}/chats/${encodeURIComponent(channel_id)}`,
    { method: "DELETE", credentials: "include" },
  );
  const data = (await res.json()) as { error?: string };
  if (!res.ok) throw new Error(data.error ?? "Couldn't delete the chat.");
}

export async function add_org_chat_room_member(
  org_id: string,
  channel_id: string,
  user_id: number,
): Promise<void> {
  const res = await fetch(
    `${API_BASE}/api/chat/org/${org_id}/chats/${encodeURIComponent(channel_id)}/members/${user_id}`,
    { method: "POST", credentials: "include" },
  );
  const data = (await res.json()) as { error?: string };
  if (!res.ok) throw new Error(data.error ?? "Couldn't add the member to the chat.");
}

export async function remove_org_chat_room_member(
  org_id: string,
  channel_id: string,
  user_id: number,
): Promise<void> {
  const res = await fetch(
    `${API_BASE}/api/chat/org/${org_id}/chats/${encodeURIComponent(channel_id)}/members/${user_id}`,
    { method: "DELETE", credentials: "include" },
  );
  const data = (await res.json()) as { error?: string };
  if (!res.ok) throw new Error(data.error ?? "Couldn't remove the member from the chat.");
} 

export async function set_org_chat_room_moderator(
  org_id: string,
  channel_id: string,
  user_id: number,
  is_moderator: boolean,
): Promise<void> {
  const res = await fetch(
    `${API_BASE}/api/chat/org/${org_id}/chats/${encodeURIComponent(channel_id)}/moderators/${user_id}`,
    { method: is_moderator ? "POST" : "DELETE", credentials: "include" },
  );
  if (!res.ok) throw new Error(await error_message(res, "Couldn't update the moderator."));
}

export async function delete_org_chat_message(
  org_id: string | number,
  channel_id: string,
  message_id: string,
): Promise<void> {
  const res = await fetch(
    `${API_BASE}/api/chat/org/${org_id}/chats/${encodeURIComponent(channel_id)}/messages/${encodeURIComponent(message_id)}`,
    { method: "DELETE", credentials: "include" },
  );
  if (!res.ok) throw new Error(await error_message(res, "Couldn't delete the message."));
}

export async function create_group(
  name: string,
  member_ids: number[]): Promise<CreatedGroup> {
  const res = await fetch(`${API_BASE}/api/chat/groups`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ name, member_ids }),
  });
  if (!res.ok) throw new Error(await error_message(res, "Could not create group."));
  return res.json();
}

export async function leave_group(
  channel_id: string): Promise<{ left: boolean; deleted: boolean }> {
  const res = await fetch(`${API_BASE}/api/chat/groups/${channel_id}/leave`, {
    method: "POST",
    credentials: "include",
  });
  if (!res.ok) throw new Error(await error_message(res, "Could not leave group."));
  return res.json();
}

export async function add_group_members(
  channel_id: string,
  user_ids: number[]) {
  const res = await fetch(`${API_BASE}/api/chat/groups/${channel_id}/members`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ user_ids }),
  });
  if (!res.ok) throw new Error(await error_message(res, "Could not add members"));
  return res.json();
}

export async function remove_group_member(
  channel_id: string,
  user_id: number) {
  const res = await fetch(`${API_BASE}/api/chat/groups/${channel_id}/members/${user_id}`, {
    method: "DELETE",
    credentials: "include",
  });
  if (!res.ok) throw new Error(await error_message(res, "Could not remove member"));
}

export async function rename_group(
  channel_id: string,
  name: string) {
  const res = await fetch(`${API_BASE}/api/chat/groups/${channel_id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ name }),
  });
  if (!res.ok) throw new Error(await error_message(res, "Could not rename group."));
  return res.json();
}

export async function share_trip(channel_type: string, channel_id: string, trip_id: number) {
  const res = await fetch(
    `${API_BASE}/api/chat/${channel_type}/${encodeURIComponent(channel_id)}/share-trip`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ trip_id }),
    },
  );
  if (!res.ok) throw new Error(await error_message(res, "Couldn't share trip"));
  return res.json();
}

export async function notify_mentions(channel_type: string, channel_id: string, message_id: string) {
  const res = await fetch(
    `${API_BASE}/api/chat/${channel_type}/${encodeURIComponent(channel_id)}/messages/${encodeURIComponent(message_id)}/mentions`,
    { method: "POST", credentials: "include" },
  );
  if (!res.ok) throw new Error(await error_message(res, "Couldn't notify mentioned users"));
}