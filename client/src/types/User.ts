export interface User {
    id: number;
    username: string;
    display_name: string;
    email: string;
    biography: string | null;
    profile_picture_url: string | null;
    is_public: boolean;
    dm_privacy: string;
}