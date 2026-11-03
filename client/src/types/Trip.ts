export interface Trip {
  id: number;
  title: string;
  destination: string | null;
  start_date: string;
  end_date: string;
  budget: string | null;
  participants_can_edit: boolean;
  created_at: string;
  owner_id: number;
  is_archived: boolean;
  organizations_shared_with: string[];
}