export interface Organization {
    id: number;
    title: string;
    about: string;
    owner_id: number;
    member_limit: number | null;
    member_count: number | null;
    is_public: boolean;
    is_archived: boolean;
    org_type: string | null;
    request_to_join: boolean;
}