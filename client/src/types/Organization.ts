export interface Organization {
    id: number;
    title: string;
    about: string;
    owner_id: number;
    is_archived: boolean;
    org_type: string | null;
}