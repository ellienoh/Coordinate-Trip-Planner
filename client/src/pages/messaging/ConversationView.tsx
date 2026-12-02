import { useEffect, useRef, useState } from "react";
import { nsToDate, type Channel, type LocalMessage } from "stream-chat";
import Avatar from "@/components/Avatar"; // adjust to where your Avatar lives
import { conversation_image } from "@/utils/channelUtils";
import TripCard, { type SharedTrip } from "./TripCard";
import { share_trip } from "@/api/chat";          // your chat API file
import { list_my_trips } from "@/api/trips";

const MAX_MESSAGE_LENGTH = 2000;

type Props = {
  channel: Channel;
  title: string;
  my_id: string;
  panel_open: boolean;
  /** Only passed for group chats; shows the button that opens the group panel. */
  on_toggle_panel?: () => void;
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
}: Props) {
  const [messages, set_messages] = useState<LocalMessage[]>([]);
  const [frozen, set_frozen] = useState(false);
  const [draft, set_draft] = useState("");
  const [send_error, set_send_error] = useState("");
  const list_ref = useRef<HTMLOListElement>(null);
  const [show_share, set_show_share] = useState(false);
  const [trips, set_trips] = useState<{ id: number; name: string }[]>([]);
  const [trips_loading, set_trips_loading] = useState(false);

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

  async function send(e: React.FormEvent) {
    e.preventDefault();
    const text = draft.trim();
    if (!text) return;
    try {
      await channel.sendMessage({ message: { text } });
      set_draft("");
      set_send_error("");
    } catch {
      set_send_error("You can't send messages in this conversation.");
    }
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
          return (
            <li key={m.id} className={mine ? "message mine" : "message"}>
              <div className="message-row">
                <Avatar
                  name={m.user?.name ?? ""}
                  src={m.user?.image as string | undefined}
                  size={40}
                />
                {trip ? <TripCard trip={trip} /> : <p className="bubble">{m.text}</p>}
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
                value={draft}
                onChange={(e) => set_draft(e.target.value)}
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