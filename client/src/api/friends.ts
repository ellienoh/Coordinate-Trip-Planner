import { API_BASE } from "@/config";

export type Friend = {
  id: number;
  username: string;
  display_name: string | null;
};

export async function get_friends(): Promise<Friend[]> {
  const res = await fetch(`${API_BASE}/api/friends`, { credentials: "include" });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error ?? "Could not load friends.");
  return data.friends;
}