import { useCallback, useEffect, useState } from "react";
import { useNavigate, useOutletContext, useParams } from "react-router";
import {
  add_org_chat_room_member,
  list_org_chat_rooms,
  remove_org_chat_room_member,
  set_org_chat_room_moderator,
  type OrgChatRoom,
} from "@/api/chat";
import { API_BASE } from "@/config";
import styles from "./OrgChatSettingsPage.module.css";

type OrgLayoutContext = {
  is_owner: boolean;
  is_organizer: boolean;
  is_archived: boolean;
};

type OrganizationMember = {
  id: number;
  username: string;
  display_name: string;
  role: "owner" | "organizer" | "member";
};

type OrganizationData = {
  owner: Omit<OrganizationMember, "role">;
  organizers: Omit<OrganizationMember, "role">[];
  members: Omit<OrganizationMember, "role">[];
};

type OrganizationResponse = Partial<OrganizationData> & { error?: string };

type SettingsData = {
  chat: OrgChatRoom;
  members: OrganizationMember[];
};

export default function OrgChatSettingsPage() {
  const { org_id = "", channel_id = "" } = useParams();
  const navigate = useNavigate();
  const { is_owner, is_organizer, is_archived } =
    useOutletContext<OrgLayoutContext>();
  const [chat, set_chat] = useState<OrgChatRoom | null>(null);
  const [members, set_members] = useState<OrganizationMember[]>([]);
  const [selected_user_id, set_selected_user_id] = useState("");
  const [loading, set_loading] = useState(true);
  const [saving_user_id, set_saving_user_id] = useState<number | null>(null);
  const [error, set_error] = useState<string | null>(null);
  const can_manage = is_owner || is_organizer;

  const fetch_settings = useCallback(async (): Promise<SettingsData> => {
    const [chats, organization_response] = await Promise.all([
      list_org_chat_rooms(org_id),
      fetch(`${API_BASE}/api/orgs/${org_id}`, { credentials: "include" }),
    ]);
    const organization = (await organization_response.json()) as OrganizationResponse;
    if (!organization_response.ok) {
      throw new Error(organization.error || "Couldn't load organization members.");
    }
    if (
      !organization.owner ||
      !Array.isArray(organization.organizers) ||
      !Array.isArray(organization.members)
    ) {
      throw new Error("Organization member response was invalid.");
    }

    const selected_chat = chats.find((item) => item.channel_id === channel_id);
    if (!selected_chat) throw new Error("Chat room not found.");

    return {
      chat: selected_chat,
      members: [
        { ...organization.owner, role: "owner" },
        ...organization.organizers.map((member) => ({
          ...member,
          role: "organizer" as const,
        })),
        ...organization.members.map((member) => ({
          ...member,
          role: "member" as const,
        })),
      ],
    };
  }, [channel_id, org_id]);

  const refresh_settings = useCallback(async () => {
    set_loading(true);
    set_error(null);
    try {
      const data = await fetch_settings();
      set_chat(data.chat);
      set_members(data.members);
    } catch (err) {
      set_error(err instanceof Error ? err.message : "Couldn't load chat settings.");
    } finally {
      set_loading(false);
    }
  }, [fetch_settings]);

  useEffect(() => {
    let cancelled = false;
    async function load_settings() {
      try {
        const data = await fetch_settings();
        if (!cancelled) {
          set_chat(data.chat);
          set_members(data.members);
        }
      } catch (err) {
        if (!cancelled) {
          set_error(err instanceof Error ? err.message : "Couldn't load chat settings.");
        }
      } finally {
        if (!cancelled) set_loading(false);
      }
    }
    void load_settings();
    return () => {
      cancelled = true;
    };
  }, [fetch_settings]);

  const current_member_ids = new Set(chat?.member_ids ?? []);
  const moderator_ids = new Set(chat?.moderator_ids ?? []);
  const members_by_id = new Map(members.map((member) => [String(member.id), member]));
  const chat_members = (chat?.member_ids ?? []).map((user_id) => ({
    user_id,
    member: members_by_id.get(user_id),
  }));
  const available_members = members.filter(
    (member) =>
      member.role === "member" && !current_member_ids.has(String(member.id)),
  );
  const is_default = chat?.is_default || channel_id === `org-${org_id}`;

  async function add_member(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const user_id = Number(selected_user_id);
    if (!Number.isInteger(user_id) || user_id <= 0) return;

    set_saving_user_id(user_id);
    set_error(null);
    try {
      await add_org_chat_room_member(org_id, channel_id, user_id);
      set_selected_user_id("");
      await refresh_settings();
    } catch (err) {
      set_error(err instanceof Error ? err.message : "Couldn't add the member.");
    } finally {
      set_saving_user_id(null);
    }
  }

  async function remove_member(user_id: string, display_name: string) {
    const numeric_user_id = Number(user_id);
    if (!Number.isInteger(numeric_user_id)) return;
    if (!window.confirm(`Remove ${display_name} from this chat?`)) return;

    set_saving_user_id(numeric_user_id);
    set_error(null);
    try {
      await remove_org_chat_room_member(org_id, channel_id, numeric_user_id);
      await refresh_settings();
    } catch (err) {
      set_error(err instanceof Error ? err.message : "Couldn't remove the member.");
    } finally {
      set_saving_user_id(null);
    }
  }

  async function toggle_moderator(user_id: string, display_name: string, make: boolean) {
    const numeric_user_id = Number(user_id);
    if (!Number.isInteger(numeric_user_id)) return;
    if (
      !make &&
      !window.confirm(`Remove ${display_name} as a moderator of this chat?`)
    ) {
      return;
    }

    set_saving_user_id(numeric_user_id);
    set_error(null);
    try {
      await set_org_chat_room_moderator(org_id, channel_id, numeric_user_id, make);
      await refresh_settings();
    } catch (err) {
      set_error(err instanceof Error ? err.message : "Couldn't update the moderator.");
    } finally {
      set_saving_user_id(null);
    }
  }

  return (
    <main className={styles.page}>
      <button
        type="button"
        className={styles.back_button}
        onClick={() => navigate(`/orgs/${org_id}/chats`)}
      >
        Back to chat rooms
      </button>

      <h2>{chat?.name || "Chat room settings"}</h2>
      {error && <p className={styles.error} role="alert">{error}</p>}
      {loading ? (
        <p>Loading chat members...</p>
      ) : chat ? (
        <>
          {can_manage &&
            !is_archived &&
            !is_default &&
            available_members.length === 0 && (
              <p>All organization members are already in this chat.</p>
            )}
          {can_manage && !is_archived && !is_default && available_members.length > 0 && (
            <form className={styles.add_form} onSubmit={add_member}>
              <label htmlFor="chat-member">Add an organization member</label>
              <div className={styles.add_controls}>
                <select
                  id="chat-member"
                  required
                  value={selected_user_id}
                  onChange={(event) => set_selected_user_id(event.target.value)}
                >
                  <option value="">Select a member</option>
                  {available_members.map((member) => (
                    <option key={member.id} value={member.id}>
                      {member.display_name} (@{member.username})
                    </option>
                  ))}
                </select>
                <button
                  type="submit"
                  disabled={!selected_user_id || saving_user_id !== null}
                >
                  Add member
                </button>
              </div>
            </form>
          )}

          {is_default && (
            <p>Default chat members follow organization membership.</p>
          )}
          <h3>Current members</h3>
          {chat_members.length === 0 ? (
            <p>No members in this chat.</p>
          ) : (
            <ul className={styles.member_list}>
              {chat_members.map(({ user_id, member }) => {
                const display_name = member?.display_name || `Former member (${user_id})`;
                const is_staff = member?.role === "owner" || member?.role === "organizer";
                const is_room_moderator = !is_staff && moderator_ids.has(user_id);
                const can_edit = can_manage && !is_archived && !!member && !is_staff;
                const removable = can_edit && !is_default;
                const saving = saving_user_id === Number(user_id);
                return (
                  <li className={styles.member_row} key={user_id}>
                    <div>
                      <strong>{display_name}</strong>
                      {member && <span>@{member.username}</span>}
                      {member && member.role !== "member" && (
                        <span className={styles.role}>{member.role}</span>
                      )}
                      {is_room_moderator && (
                        <span className={styles.role}>moderator</span>
                      )}
                    </div>
                    <div className={styles.row_actions}>
                      {can_edit && (
                        <button
                          type="button"
                          className={styles.moderator_button}
                          disabled={saving}
                          onClick={() =>
                            toggle_moderator(user_id, display_name, !is_room_moderator)
                          }
                        >
                          {is_room_moderator ? "Remove moderator" : "Make moderator"}
                        </button>
                      )}
                      {removable && (
                        <button
                          type="button"
                          className={styles.remove_button}
                          disabled={saving}
                          onClick={() => remove_member(user_id, display_name)}
                        >
                          {saving ? "Removing..." : "Remove"}
                        </button>
                      )}
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </>
      ) : null}
    </main>
  );
}
