export interface Activity {
  id: number;
  trip_id: number;
  title: string;
  date: string;        // "2026-10-12"
  start_time: string | null;  // "10:00"
  end_time: string | null;
  location: string;
  position: number;  // position in the day's activities, starting from 0
  created_at: string;
  has_conflict?: boolean;  // optional, only present in GET /activities
  note?: string | null;  // optional, only present in GET /activities
  latitude: number | null;
  longitude: number | null;
}

export type ActivityInput = Omit<Activity, "id" | "trip_id" |
 "created_at" | "has_conflict" | "position" | "latitude" | "longitude">;