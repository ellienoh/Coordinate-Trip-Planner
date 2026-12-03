export interface Profile {
    display_name: string;
    username: string;
    email: string;
    biography: string | null;
    profile_picture_url: string | null;
    is_public: boolean;
    dm_privacy: string;
    friends_list_visibility: string;
    notif_preference: string;
}