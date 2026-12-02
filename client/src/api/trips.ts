import { API_BASE } from "@/config";

export type TripSummary = { id: number; name: string };

async function error_message(res: Response, fallback: string): Promise<string> {
  try {
    const body = await res.json();
    return typeof body?.error === "string" ? body.error : fallback;
  } catch {
    return `${fallback} (${res.status})`;
  }
}

/** Trips the current user is a participant in. */
type TripListItem = { id: number; title: string };

/** Current (non-archived) trips the user owns or participates in. */
export async function list_my_trips(): Promise<TripSummary[]> {
  const res = await fetch(`${API_BASE}/api/trips`, { credentials: "include" });
  if (!res.ok) throw new Error(await error_message(res, "Couldn't load your trips"));
  const data = (await res.json()) as { current?: TripListItem[] };
  if (!Array.isArray(data.current)) throw new Error("Trip list response was invalid.");
  return data.current.map((t) => ({ id: t.id, name: t.title }));
}