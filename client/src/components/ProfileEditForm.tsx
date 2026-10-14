import { useState } from "react";
import { API_BASE } from "../config";
import type { Profile } from "../types/Profile";

interface Props {
  profile: Profile;
  on_cancel: () => void;
  on_saved: (updated: Profile) => void;
}

export default function ProfileEditForm({
  profile,
  on_cancel,
  on_saved }: Props) {

  const [display_name, set_display_name] = useState(profile.display_name);
  const [biography, set_biography] = useState(profile.biography ?? "");
  const [picture_url, set_picture_url] = useState(profile.profile_picture_url ?? "");
  const [is_public, set_is_public] = useState(profile.is_public);
  const [error, set_error] = useState("");
  const [saving, set_saving] = useState(false);

  async function handleSubmit(e: React.SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    set_saving(true);
    set_error("");
    try {
      const res = await fetch(`${API_BASE}/api/profile`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          display_name: display_name.trim(),
          biography: biography.trim() || null,
          profile_picture_url: picture_url.trim() || null,
          is_public,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Couldn't save your profile.");
      on_saved(data);
    } catch (err) {
      set_error(err instanceof Error ? err.message : "An error occurred.");
    } finally {
      set_saving(false);
    }
  }

  return (
    <form className="new-trip-form" onSubmit={handleSubmit}>
        <h1 className="new-trip-header">Edit Profile</h1>
        <div className="section">
            <label htmlFor="profile-display-name" className="input-label">Display name</label>
            <input
                id="profile-display-name"
                className="title-input"
                value={display_name}
                onChange={e => set_display_name(e.target.value)}
                required
                maxLength={50}
            />
        </div>

        <div className="section">
            <label htmlFor="profile-bio" className="input-label">Bio</label>
            <textarea
                id="profile-bio"
                className="title-input"
                rows={4}
                value={biography}
                onChange={e => set_biography(e.target.value)}
                maxLength={1000}
            />
        </div>

        <div className="section">
            <label htmlFor="profile-picture" className="input-label">Profile picture URL</label>
            <input
                id="profile-picture"
                className="title-input"
                type="url"
                placeholder="https://…"
                value={picture_url}
                onChange={e => set_picture_url(e.target.value)}
            />
        </div>

        <div className="section checkbox-and-label">
            <input
                id="profile-public"
                className="checkbox"
                type="checkbox"
                checked={is_public}
                onChange={e => set_is_public(e.target.checked)}
            />
            <label htmlFor="profile-public" className="checkbox-label">Public profile</label>
        </div>

        {error && <p className="error section">{error}</p>}

        <div className="row section">
            <button type="button" className="submit-button" onClick={on_cancel}>Cancel</button>
            <button type="submit" className="submit-button" disabled={saving}>
                {saving ? "Saving..." : "Save"}
            </button>
        </div>
    </form>
);
}