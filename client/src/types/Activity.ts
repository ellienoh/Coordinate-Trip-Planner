export interface Activity {
  id: number;
  trip_id: number;
  title: string;
  date: string;        // "2026-10-12"
  start_time: string;  // "10:00"
  end_time: string;
  location: string;
  created_at: string;
}

export type ActivityInput = Omit<Activity, "id" | "trip_id" | "created_at">;