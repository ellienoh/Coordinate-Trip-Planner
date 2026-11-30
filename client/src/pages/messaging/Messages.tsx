import { useEffect, useState } from "react";
import { useSearchParams } from "react-router";
import { nsToDate, type Channel, type LocalMessage } from "stream-chat";
import { useChatClient } from "@/hooks/useChatClient";
import { leave_group } from "@/api/chat";
import NewGroupForm from "./NewGroupForm";

type CoordinateChannelData = { name?: string; owner_id?: string };

const channel_data = (ch: Channel) =>
  (ch.data?.custom ?? {}) as CoordinateChannelData;

/** Name stored on the channel (group chats and org rooms), if any. */
const channel_name = (ch: Channel): string | undefined => {
  const data = ch.data;
  if (data && "name" in data && typeof data.name === "string") return data.name;
  const custom_name = channel_data(ch).name;
  return typeof custom_name === "string" ? custom_name : undefined;
};

export default function Messages() {
  const { client, error } = useChatClient();
  const [search_params] = useSearchParams();
  const [channels, set_channels] = useState<Channel[]>([]);
  const [active, set_active] = useState<Channel | null>(null);
  const [messages, set_messages] = useState<LocalMessage[]>([]);
  const [frozen, set_frozen] = useState(false);
  const [draft, set_draft] = useState("");
  const [send_error, set_send_error] = useState("");
  const [show_new_group, set_show_new_group] = useState(false);
  const [leave_error, set_leave_error] = useState("");

  async function handle_group_created(channel_id: string) {
    if (!client) return;
    const ch = client.channel("group", channel_id);
    await ch.watch();
    set_channels((prev) => [ch, ...prev.filter((c) => c.cid !== ch.cid)]);
    set_active(ch);
    set_show_new_group(false);
  }

  async function handle_leave() {
    if (!active || active.type !== "group" || !active.id) return;
    if (!window.confirm(`Leave "${conversation_title(active)}"?`)) return;
    try {
      await leave_group(active.id);
      const left_cid = active.cid;
      set_channels((prev) => prev.filter((c) => c.cid !== left_cid));
      set_active(null);
      set_leave_error("");
    } catch {
      set_leave_error("Couldn't leave the group. Try again.");
    }
  }

  // Load the user's conversations, newest first
  useEffect(() => {
    if (!client) return;
    const my_id = client.userId!;
    let cancelled = false;
    client
      .queryChannelsAndHydrate({
        filter_conditions: { type: { $in: ["messaging", "group"] }, members: { $in: [my_id] } },
        sort: [{ field: "last_message_at", direction: -1 }],
        watch: true,
        state: true,
      })
      .then((result) => {
        if (cancelled) return;
        set_channels(result);
        // Open the conversation from ?c=<channel_id>, if given
        const requested = search_params.get("c");
        const match = result.find((ch) => ch.id === requested);
        if (match) set_active(match);
      });
    return () => {
      cancelled = true;
    };
  }, [client, search_params]);

  // Keep the open conversation's messages and frozen state live
  useEffect(() => {
    if (!active) return;
    // subscribe() runs the handler once right away with the current messages
    const unsubscribe_messages = active.messagePaginator.state.subscribe((state) =>
      set_messages(state.items ?? []),
    );
    const sync_frozen = () => set_frozen(Boolean(active.data?.frozen));
    const on_frozen = active.on("channel.frozen", sync_frozen);
    const on_unfrozen = active.on("channel.unfrozen", sync_frozen);
    const on_updated = active.on("channel.updated", sync_frozen);
    sync_frozen();
    return () => {
      unsubscribe_messages();
      on_frozen.unsubscribe();
      on_unfrozen.unsubscribe();
      on_updated.unsubscribe();
    };
  }, [active]);

  const conversation_title = (ch: Channel) =>
    channel_name(ch) ??
    (ch.type === "group"
      ? "Unnamed group"
      : Object.values(ch.state.members).find((m) => m.user_id !== client?.userId)
          ?.user?.name ?? "Unknown");

  function open_conversation(ch: Channel) {
    set_send_error("");
    set_active(ch);
  }

  async function send(e: React.FormEvent) {
    e.preventDefault();
    if (!active || !draft.trim()) return;
    try {
      await active.sendMessage({ message: { text: draft.trim() } });
      set_draft("");
      set_send_error("");
    } catch {
      set_send_error("You can't send messages in this conversation.");
    }
  }

  if (error === "unauthorized") return <p>Please log in to see your messages.</p>;
  if (error === "failed") return <p>Couldn't connect to messages. Try refreshing.</p>;
  if (!client) return <p>Loading messages…</p>;

  return (
    <div className="messages-page">
      <aside>
        {/* NEW: opens the form in the right-hand panel */}
        <button type="button" onClick={() => set_show_new_group(true)}>
          New group
        </button>

        {channels.length === 0 && <p>No conversations yet.</p>}
        {channels.map((ch) => (
          <button
            key={ch.cid}
            onClick={() => {
              set_show_new_group(false); // NEW: picking a chat closes the form
              open_conversation(ch);
            }}
            aria-current={ch.cid === active?.cid}
          >
            {conversation_title(ch)}
          </button>
        ))}
      </aside>

      <section>
        {/* NEW: form takes over the panel while it's open */}
        {show_new_group ? (
          <NewGroupForm
            on_created={handle_group_created}
            on_cancel={() => set_show_new_group(false)}
          />
        ) : active ? (
          <>
            <header>
                <h2>{conversation_title(active)}</h2>
                {active.type === "group" && (
                  <button type="button" onClick={handle_leave}>
                    Leave group
                  </button>
                )}
              </header>
              {leave_error && <p>{leave_error}</p>}
            <ul>
              {messages.map((m) => (
                <li key={m.id}>
                  <strong>{m.user?.name}</strong>{" "}
                  <time>{m.created_at ? nsToDate(m.created_at).toLocaleString() : ""}</time>
                  <p>{m.text}</p>
                </li>
              ))}
            </ul>

            {frozen ? (
              <p>You can no longer send messages in this conversation.</p>
            ) : (
              <form onSubmit={send}>
                <input
                  value={draft}
                  onChange={(e) => set_draft(e.target.value)}
                  placeholder="Write a message…"
                />
                <button type="submit" disabled={!draft.trim()}>
                  Send
                </button>
              </form>
            )}
            {send_error && <p>{send_error}</p>}
          </>
        ) : (
          <p>Select a conversation</p>
        )}
      </section>
    </div>
  );
}
