import { API_BASE } from "@/config";

export async function reorder_activities(trip_id: number, date: string, activity_ids: number[]) {
  const res = await fetch(`${API_BASE}/api/trips/${trip_id}/activities/order`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ date, activity_ids }),
  });
  if (!res.ok) throw new Error(`Reorder failed: ${res.status}`);
  return res.json();
}