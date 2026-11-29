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
  owner_display_name: string;
  owner_username: string;
  is_public: boolean;
  is_owner: boolean;
  is_archived: boolean;
  organization_id: number | null;
}