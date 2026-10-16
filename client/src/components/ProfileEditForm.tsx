import { useState } from "react";
import { API_BASE } from "../config";
import type { Profile } from "../types/Profile";
import Avatar from "./Avatar";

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
  const [picture_file, set_picture_file] = useState<File | null>(null);
  const [preview_url, set_preview_url] = useState<string | null>(null);
  const [remove_picture, set_remove_picture] = useState(false);
  const [is_public, set_is_public] = useState(profile.is_public);
  const [error, set_error] = useState("");
  const [saving, set_saving] = useState(false);

  function handlePictureChosen(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0] ?? null;
    if (preview_url) URL.revokeObjectURL(preview_url);
    set_error("");
    if (!file) {
      set_picture_file(null);
      set_preview_url(null);
      return;
    }
    if (!["image/png", "image/jpeg", "image/gif", "image/webp"].includes(file.type)) {
      set_error("Picture must be a PNG, JPEG, GIF or WebP image.");
      e.target.value = "";
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      set_error("Picture must be 10 MB or smaller.");
      e.target.value = "";
      return;
    }
    set_picture_file(file);
    set_preview_url(URL.createObjectURL(file));
    set_remove_picture(false);
  }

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
          is_public,
        }),
      });
      let data = await res.json();
      if (!res.ok) throw new Error(data.error || "Couldn't save your profile.");

      if (picture_file) {
        const form = new FormData();
        form.append("picture", picture_file);
        const pic_res = await fetch(`${API_BASE}/api/profile/picture`, {
          method: "PUT",
          credentials: "include",
          body: form,
        });
        data = await pic_res.json();
        if (!pic_res.ok) throw new Error(data.error || "Couldn't upload your picture.");
      } else if (remove_picture) {
        const pic_res = await fetch(`${API_BASE}/api/profile/picture`, {
          method: "DELETE",
          credentials: "include",
        });
        data = await pic_res.json();
        if (!pic_res.ok) throw new Error(data.error || "Couldn't remove your picture.");
      }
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
            <label htmlFor="profile-picture" className="input-label">Profile picture</label>
            <Avatar
                name={profile.username}
                src={preview_url ?? (remove_picture ? null : profile.profile_picture_url)}
            />
            <input
                id="profile-picture"
                type="file"
                accept="image/png,image/jpeg,image/gif,image/webp"
                onChange={handlePictureChosen}
            />
            <small>PNG, JPEG, GIF or WebP, up to 10 MB.</small>
            {profile.profile_picture_url && !picture_file && (
                <label className="checkbox-label">
                    <input
                        type="checkbox"
                        checked={remove_picture}
                        onChange={e => set_remove_picture(e.target.checked)}
                    />{" "}
                    Remove my picture
                </label>
            )}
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