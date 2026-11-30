import { useCallback, useEffect, useState } from "react";
import { useNavigate, useOutletContext, useParams } from "react-router";
import {
  create_org_chat_room,
  delete_org_chat_room,
  list_org_chat_rooms,
  type OrgChatRoom,
} from "@/api/chat";
import styles from "./OrgChatsPage.module.css";

type OrgLayoutContext = {
  is_owner: boolean;
  is_organizer: boolean;
  is_archived: boolean;
};

export default function OrgChatsPage() {
  const { org_id = "" } = useParams();
  const navigate = useNavigate();
  const { is_owner, is_organizer, is_archived } =
    useOutletContext<OrgLayoutContext>();
  const [chats, set_chats] = useState<OrgChatRoom[]>([]);
  const [name, set_name] = useState("");
  const [loading, set_loading] = useState(true);
  const [saving, set_saving] = useState(false);
  const [deleting_id, set_deleting_id] = useState<string | null>(null);
  const [error, set_error] = useState<string | null>(null);
  const can_manage = is_owner || is_organizer;

  const load_chats = useCallback(async () => {
    try {
      set_chats(await list_org_chat_rooms(org_id));
    } catch (err) {
      set_error(err instanceof Error ? err.message : "Couldn't load organization chats.");
    } finally {
      set_loading(false);
    }
  }, [org_id]);

  useEffect(() => {
    let cancelled = false;
    async function fetch_chats() {
      try {
        const result = await list_org_chat_rooms(org_id);
        if (!cancelled) set_chats(result);
      } catch (err) {
        if (!cancelled) {
          set_error(
            err instanceof Error ? err.message : "Couldn't load organization chats.",
          );
        }
      } finally {
        if (!cancelled) set_loading(false);
      }
    }
    void fetch_chats();
    return () => {
      cancelled = true;
    };
  }, [org_id]);

  async function create_chat(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed_name = name.trim();
    if (!trimmed_name) return;

    set_saving(true);
    set_error(null);
    try {
      await create_org_chat_room(org_id, trimmed_name);
      set_name("");
      await load_chats();
    } catch (err) {
      set_error(err instanceof Error ? err.message : "Couldn't create the chat.");
    } finally {
      set_saving(false);
    }
  }

  async function delete_chat(chat: OrgChatRoom) {
    const chat_name = chat.name || "this chat";
    if (!window.confirm(`Permanently delete "${chat_name}" for everyone?`)) return;

    set_deleting_id(chat.channel_id);
    set_error(null);
    try {
      await delete_org_chat_room(org_id, chat.channel_id);
      await load_chats();
    } catch (err) {
      set_error(err instanceof Error ? err.message : "Couldn't delete the chat.");
    } finally {
      set_deleting_id(null);
    }
  }

  return (
    <main className={styles.page}>
      {can_manage && !is_archived && (
        <form className={styles.create_form} onSubmit={create_chat}>
          <label htmlFor="org-chat-name">New chat room</label>
          <div className={styles.create_controls}>
            <input
              id="org-chat-name"
              maxLength={100}
              required
              value={name}
              onChange={(event) => set_name(event.target.value)}
              placeholder="Chat room name"
            />
            <button type="submit" disabled={saving || !name.trim()}>
              {saving ? "Creating..." : "Create chat"}
            </button>
          </div>
          <p>New rooms are available to the owner and organizers.</p>
        </form>
      )}

      {error && <p className={styles.error} role="alert">{error}</p>}
      {loading ? (
        <p>Loading chat rooms...</p>
      ) : chats.length === 0 ? (
        <p>No chat rooms available.</p>
      ) : (
        <ul className={styles.chat_list}>
          {chats.map((chat) => {
            const is_default = chat.is_default || chat.channel_id === `org-${org_id}`;
            const chat_name = chat.name || "Organization chat";
            return (
              <li className={styles.chat_row} key={chat.cid}>
                <button
                    type="button"
                    className={styles.open_chat}
                    onClick={() =>
                    navigate(`/messages?c=${encodeURIComponent(chat.channel_id)}`)
                    }
                >
                    <span>{chat_name}</span>
                    {is_default && <span className={styles.default_badge}>Default</span>}
                </button>
                {can_manage && !is_archived && !is_default && (
                    <>
                    <button
                        type="button"
                        className={styles.settings_button}
                        onClick={() =>
                          navigate(
                            `/orgs/${org_id}/chats/${encodeURIComponent(chat.channel_id)}/settings`,
                          )
                        }
                    >
                        Settings
                    </button>
                    <button
                        type="button"
                        className={styles.delete_button}
                        disabled={deleting_id === chat.channel_id}
                        onClick={() => delete_chat(chat)}
                        aria-label={`Delete ${chat_name}`}
                    >
                    {deleting_id === chat.channel_id ? "Deleting..." : "Delete"}
                    </button>
                    </>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </main>
  );
}
