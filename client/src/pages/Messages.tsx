import { useEffect, useState } from "react";
import { useSearchParams } from "react-router";
import { nsToDate, type Channel, type LocalMessage } from "stream-chat";
import { useChatClient } from "@/hooks/useChatClient";

export default function Messages() {
  const { client, error } = useChatClient();
  const [search_params] = useSearchParams();
  const [channels, set_channels] = useState<Channel[]>([]);
  const [active, set_active] = useState<Channel | null>(null);
  const [messages, set_messages] = useState<LocalMessage[]>([]);
  const [frozen, set_frozen] = useState(false);
  const [draft, set_draft] = useState("");
  const [send_error, set_send_error] = useState("");

  // Load the user's conversations, newest first
  useEffect(() => {
    if (!client) return;
    const my_id = client.userId!;
    let cancelled = false;
    client
      .queryChannelsAndHydrate({
        filter_conditions: { type: "messaging", members: { $in: [my_id] } },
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

  // /** Name of the other person in a direct conversation. */
  // const other_name = (ch: Channel) =>
  //   Object.values(ch.state.members).find((m) => m.user_id !== client?.userId)?.user
  //     ?.name ?? "Unknown";

  /** Group channels have a name; direct messages use the other person's name. */
  const other_name = (ch: Channel) => {
    const data = ch.data;
    if (data && "name" in data && typeof data.name === "string") return data.name;
    const custom_data = data?.custom;
    if (
      custom_data &&
      "name" in custom_data &&
      typeof custom_data.name === "string"
    ) {
      return custom_data.name;
    }
    return (
      Object.values(ch.state.members).find((m) => m.user_id !== client?.userId)?.user
        ?.name ?? "Unknown"
    );
  };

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
        {channels.length === 0 && <p>No conversations yet.</p>}
        {channels.map((ch) => (
          <button
            key={ch.cid}
            onClick={() => open_conversation(ch)}
            aria-current={ch.cid === active?.cid}
          >
            {other_name(ch)}
          </button>
        ))}
      </aside>

      <section>
        {active ? (
          <>
            <h2>{other_name(active)}</h2>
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
