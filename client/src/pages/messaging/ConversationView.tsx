import { useEffect, useRef, useState } from "react";
import { nsToDate, type Channel, type LocalMessage } from "stream-chat";
import Avatar from "@/components/Avatar"; // adjust to where your Avatar lives
import {conversation_image } from "@/utils/channelUtils";
import TripCard, { type SharedTrip } from "./TripCard";
import { delete_org_chat_message, notify_mentions, share_trip } from "@/api/chat";          // your chat API file
import { list_my_trips } from "@/api/trips";

type MemberOption = { id: string; name: string };

const escape_regex = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const MAX_MESSAGE_LENGTH = 2000;

type Props = {
  channel: Channel;
  title: string;
  my_id: string;
  panel_open: boolean;
  /** Only passed for group chats; shows the button that opens the group panel. */
  on_toggle_panel?: () => void;
  target_message_id?: string | null;
};

const format_time = (created_at: LocalMessage["created_at"]) =>
  created_at
    ? nsToDate(created_at).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })
    : "";

const shared_trip_of = (m: LocalMessage) => {
  const msg = m as unknown as {
    shared_trip?: SharedTrip;
    custom?: { shared_trip?: SharedTrip };
  };
  return msg.shared_trip ?? msg.custom?.shared_trip;
};

/** The chat area: header, message list and composer. Render with key={channel.cid}. */
export default function ConversationView({
  channel,
  title,
  my_id,
  panel_open,
  on_toggle_panel,
  target_message_id,
}: Props) {
  const [messages, set_messages] = useState<LocalMessage[]>([]);
  const [frozen, set_frozen] = useState(false);
  const [draft, set_draft] = useState("");
  const [send_error, set_send_error] = useState("");
  const list_ref = useRef<HTMLOListElement>(null);
  const [show_share, set_show_share] = useState(false);
  const [trips, set_trips] = useState<{ id: number; name: string }[]>([]);
  const [trips_loading, set_trips_loading] = useState(false);
  const input_ref = useRef<HTMLInputElement>(null);
  const [mention_query, set_mention_query] = useState<string | null>(null);
  const [mention_index, set_mention_index] = useState(0);
  const [mentioned, set_mentioned] = useState<Record<string, string>>({}); // id -> name
  const [highlighted, set_highlighted] = useState<string | null>(null);
  const [deleting_id, set_deleting_id] = useState<string | null>(null);
  const handled_target = useRef<string | null>(null);
  const channel_fields = channel.data as
    | { org_id?: number; custom?: { org_id?: number } }
    | undefined;
  const org_id = channel_fields?.org_id ?? channel_fields?.custom?.org_id;

  // Staff are added as moderators when a room is created, so this covers them too
  const membership = channel.state.membership as
    | { channel_role?: string; is_moderator?: boolean }
    | undefined;
  const can_moderate =
    org_id != null &&
    (membership?.is_moderator === true || membership?.channel_role === "channel_moderator");

  const members: MemberOption[] = Object.values(channel.state.members)
    .filter((m) => m.user_id && m.user_id !== my_id)
    .map((m) => ({ id: m.user_id!, name: m.user?.name ?? "Unknown" }));
  
  const member_names: Record<string, string> = Object.fromEntries(
    Object.values(channel.state.members)
      .filter((m) => m.user_id)
      .map((m) => [m.user_id!, m.user?.name ?? ""]),
    );

  const suggestions =
    mention_query === null
      ? []
      : members
          .filter((m) => m.name.toLowerCase().includes(mention_query.toLowerCase()))
          .slice(0, 5);

  async function open_share() {
    set_show_share((open) => !open);
    if (trips.length || trips_loading) return;
    set_trips_loading(true);
    try {
      const result = await list_my_trips();
      set_trips(Array.isArray(result) ? result : []);
    } catch (e) {
      set_send_error(e instanceof Error ? e.message : "Couldn't load your trips.");
    } finally {
      set_trips_loading(false);
    }
  }

  async function handle_share(trip_id: number) {
    try {
      await share_trip(channel.type, channel.id!, trip_id);
      set_show_share(false);
      set_send_error("");
    } catch (e) {
      set_send_error(e instanceof Error ? e.message : "Couldn't share trip.");
    }
  }

  async function handle_delete(message_id: string) {
  if (org_id == null || !channel.id) return;
  if (!window.confirm("Delete this message for everyone?")) return;
  set_deleting_id(message_id);
  try {
    await delete_org_chat_message(org_id, channel.id, message_id);
    set_send_error("");
  } catch (e) {
    set_send_error(e instanceof Error ? e.message : "Couldn't delete the message.");
  } finally {
    set_deleting_id(null);
  }
}

  /** Show suggestions when the text right before the cursor is "@something". */
  function update_mention_query(value: string, caret: number | null) {
    const before = value.slice(0, caret ?? value.length);
    const match = /(^|\s)@(\w*)$/.exec(before);
    set_mention_query(match ? match[2] : null);
    set_mention_index(0);
  }

  function insert_mention(member: MemberOption) {
    const input = input_ref.current;
    const caret = input?.selectionStart ?? draft.length;
    const before = draft.slice(0, caret).replace(/@(\w*)$/, () => `@${member.name} `);
    const next = (before + draft.slice(caret)).slice(0, MAX_MESSAGE_LENGTH);
    set_draft(next);
    set_mentioned((prev) => ({ ...prev, [member.id]: member.name }));
    set_mention_query(null);
    requestAnimationFrame(() => {
      input?.focus();
      input?.setSelectionRange(before.length, before.length);
    });
  }

  function handle_key(e: React.KeyboardEvent<HTMLInputElement>) {
    if (!suggestions.length) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      set_mention_index((i) => (i + 1) % suggestions.length);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      set_mention_index((i) => (i - 1 + suggestions.length) % suggestions.length);
    } else if (e.key === "Enter" || e.key === "Tab") {
      e.preventDefault(); // pick the suggestion instead of sending
      insert_mention(suggestions[mention_index]);
    } else if (e.key === "Escape") {
      set_mention_query(null);
    }
  }

  // Keep messages and frozen state live
  useEffect(() => {
    // subscribe() runs the handler once right away with the current messages
    const unsubscribe_messages = channel.messagePaginator.state.subscribe((state) =>
      set_messages(state.items ?? []),
    );

    const mark_read = () => {
      if (document.visibilityState === "visible") channel.markRead().catch(() => {});
    };
    mark_read();
    const on_new = channel.on("message.new", mark_read);

    const sync_frozen = () => set_frozen(Boolean(channel.data?.frozen));
    const on_frozen = channel.on("channel.frozen", sync_frozen);
    const on_unfrozen = channel.on("channel.unfrozen", sync_frozen);
    const on_updated = channel.on("channel.updated", sync_frozen);
    sync_frozen();
    return () => {
      unsubscribe_messages();
      on_frozen.unsubscribe();
      on_unfrozen.unsubscribe();
      on_updated.unsubscribe();
      on_new.unsubscribe();
    };
  }, [channel]);

  // Stay scrolled to the newest message
  useEffect(() => {
    const list = list_ref.current;
    if (list) list.scrollTop = list.scrollHeight;
  }, [messages]);

  // If the message is older than what's loaded, ask Stream for the page containing it
  useEffect(() => {
    if (!target_message_id) return;
    const loaded = channel.messagePaginator.state.getLatestValue().items ?? [];
    if (loaded.some((m) => m.id === target_message_id)) return;
    const paginator = channel.messagePaginator as unknown as {
      jumpToMessage?: (id: string) => Promise<unknown>;
    };
    paginator.jumpToMessage?.(target_message_id).catch(() => {});
  }, [channel, target_message_id]);

  // Once it's on screen, scroll to it and highlight it (only once)
    useEffect(() => {
      if (!target_message_id || handled_target.current === target_message_id) return;
      const el = document.getElementById(`msg-${target_message_id}`);
      if (!el) return; // not rendered yet; runs again when messages change
      handled_target.current = target_message_id;
      el.scrollIntoView({ block: "center" });
      set_highlighted(target_message_id);
      window.setTimeout(() => set_highlighted(null), 2500);
    }, [messages, target_message_id]);

  async function send(e: React.FormEvent) {
  e.preventDefault();
  const text = draft.trim();
  if (!text) return;
  const mentioned_users = Object.entries(mentioned)
    .filter(([, name]) => text.includes(`@${name}`))
    .map(([id]) => id);
  try {
    const resp = await channel.sendMessage({ message: { text, mentioned_users } });
    set_draft("");
    set_mentioned({});
    set_mention_query(null);
    set_send_error("");
    if (mentioned_users.length && resp?.message?.id) {
      // Best-effort: the message is already sent even if this fails
      notify_mentions(channel.type, channel.id!, resp.message.id).catch(() => {});
    }
  } catch {
    set_send_error("You can't send messages in this conversation.");
  }
}
  
  function render_text(m: LocalMessage) {
    const raw = (m.mentioned_users ?? []) as Array<string | { id: string; name?: string }>;
    const users = raw
      .map((u) =>
        typeof u === "string"
          ? { id: u, name: member_names[u] }
          : { id: u.id, name: u.name ?? member_names[u.id] },
      )
      .filter((u): u is { id: string; name: string } => Boolean(u.name));
    if (!m.text || !users.length) return m.text;
    const names = users.map((u) => u.name);
    const pattern = new RegExp(`(@(?:${names.map(escape_regex).join("|")}))`, "g");
    return m.text.split(pattern).map((part, i) => {
      const user = users.find((u) => `@${u.name}` === part);
      if (!user) return part;
      return (
        <span key={i} className={user.id === my_id ? "mention mention-me" : "mention"}>
          {part}
        </span>
      );
    });
  }

  return (
    <section className="conversation">
      <header className="conversation-header">
        <Avatar name={title} src={conversation_image(channel, my_id)} size={64} />
        <h2>{title}</h2>
        {on_toggle_panel && (
          <button
            type="button"
            className="icon-button"
            onClick={on_toggle_panel}
            aria-pressed={panel_open}
            aria-label="Group settings"
          >
            ⋯
          </button>
        )}
      </header>

      <ol className="message-list" ref={list_ref}>
        {messages.map((m) => {
          const mine = m.user?.id === my_id;
          const trip = shared_trip_of(m);
          const deleted = m.type === "deleted";
          return (
            <li
              key={m.id}
              id={`msg-${m.id}`}
              className={[
                "message",
                mine ? "mine" : "",
                highlighted === m.id ? "message-highlight" : "",
              ].join(" ")}
            >
                <div className="message-row">
                <Avatar name={m.user?.name ?? ""} src={m.user?.image as string | undefined} size={40} />
                {deleted ? (
                  <p className="bubble bubble-deleted">This message was deleted</p>
                ) : trip ? (
                  <TripCard trip={trip} />
                ) : (
                  <p className="bubble">{render_text(m)}</p>
                )}
                {can_moderate && !deleted && (
                  <button
                    type="button"
                    className="message-delete"
                    disabled={deleting_id === m.id}
                    onClick={() => handle_delete(m.id)}
                    aria-label="Delete message"
                  >
                    Delete
                  </button>
                )}
              </div>
              <span className="message-meta">
                {mine ? "You" : m.user?.name ?? "Unknown"} · {format_time(m.created_at)}
              </span>
            </li>
          );

        })}
      </ol>

      <footer className="composer">
        {frozen ? (
          <p className="composer-note">You can no longer send messages in this conversation.</p>
        ) : (
          <>
            {show_share && (
              <ul className="share-picker">
                {trips.length === 0 && <li className="share-empty">No trips to share</li>}
                {trips.map((t) => (
                  <li key={t.id}>
                    <button type="button" onClick={() => handle_share(t.id)}>
                      {t.name}
                    </button>
                  </li>
                ))}
              </ul>
            )}
            {suggestions.length > 0 && (
              <ul className="mention-list" role="listbox" aria-label="Mention a member">
                {suggestions.map((s, i) => (
                  <li key={s.id} role="option" aria-selected={i === mention_index}>
                    <button
                      type="button"
                      onMouseDown={(e) => e.preventDefault()} // keep focus in the input
                      onClick={() => insert_mention(s)}
                    >
                      @{s.name}
                    </button>
                  </li>
                ))}
              </ul>
            )}

            <form onSubmit={send} className="composer-row">
              <button
                type="button"
                className="icon-button"
                onClick={open_share}
                aria-expanded={show_share}
                aria-label="Share a trip"
              >
                +
              </button>
              <input
                ref={input_ref}
                value={draft}
                onChange={(e) => {
                  set_draft(e.target.value);
                  update_mention_query(e.target.value, e.target.selectionStart);
                }}
                onKeyDown={handle_key}
                onBlur={() => set_mention_query(null)}
                maxLength={MAX_MESSAGE_LENGTH}
                placeholder={`Message ${title}`}
                aria-label={`Message ${title}`}
              />
            </form>
            {draft.length > MAX_MESSAGE_LENGTH - 200 && (
              <span className="char-count">
                {draft.length}/{MAX_MESSAGE_LENGTH}
              </span>
            )}
          </>
        )}
        {send_error && <p className="composer-note error">{send_error}</p>}
      </footer>
    </section>
  );
}