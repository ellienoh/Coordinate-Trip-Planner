import { useEffect, useState } from "react";
import { useSearchParams } from "react-router";
import { nsToDate, type Channel, type LocalMessage } from "stream-chat";
import { useChatClient } from "../hooks/useChatClient";

export default function Messages() {
  const { client, error } = useChatClient();
  const [searchParams] = useSearchParams();
  const [channels, setChannels] = useState<Channel[]>([]);
  const [active, setActive] = useState<Channel | null>(null);
  const [messages, setMessages] = useState<LocalMessage[]>([]);
  const [frozen, setFrozen] = useState(false);
  const [draft, setDraft] = useState("");
  const [sendError, setSendError] = useState("");

  // Load the user's conversations, newest first
  useEffect(() => {
    if (!client) return;
    const myId = client.userId!;
    let cancelled = false;
    client
      .queryChannelsAndHydrate({
        filter_conditions: { type: "messaging", members: { $in: [myId] } },
        sort: [{ field: "last_message_at", direction: -1 }],
        watch: true,
        state: true,
      })
      .then((result) => {
        if (cancelled) return;
        setChannels(result);
        // Open the conversation from ?c=<channel_id>, if given
        const requested = searchParams.get("c");
        const match = result.find((ch) => ch.id === requested);
        if (match) setActive(match);
      });
    return () => {
      cancelled = true;
    };
  }, [client, searchParams]);

  // Keep the open conversation's messages and frozen state live
  useEffect(() => {
    if (!active) return;
    // subscribe() runs the handler once right away with the current messages
    const unsubscribeMessages = active.messagePaginator.state.subscribe((state) =>
      setMessages(state.items ?? []),
    );
    const syncFrozen = () => setFrozen(Boolean(active.data?.frozen));
    const onFrozen = active.on("channel.frozen", syncFrozen);
    const onUnfrozen = active.on("channel.unfrozen", syncFrozen);
    const onUpdated = active.on("channel.updated", syncFrozen);
    syncFrozen();
    return () => {
      unsubscribeMessages();
      onFrozen.unsubscribe();
      onUnfrozen.unsubscribe();
      onUpdated.unsubscribe();
    };
  }, [active]);

  /** Name of the other person in a direct conversation. */
  const otherName = (ch: Channel) =>
    Object.values(ch.state.members).find((m) => m.user_id !== client?.userId)?.user
      ?.name ?? "Unknown";

  function openConversation(ch: Channel) {
    setSendError("");
    setActive(ch);
  }

  async function send(e: React.FormEvent) {
    e.preventDefault();
    if (!active || !draft.trim()) return;
    try {
      await active.sendMessage({ message: { text: draft.trim() } });
      setDraft("");
      setSendError("");
    } catch {
      setSendError("You can't send messages in this conversation.");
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
            onClick={() => openConversation(ch)}
            aria-current={ch.cid === active?.cid}
          >
            {otherName(ch)}
          </button>
        ))}
      </aside>

      <section>
        {active ? (
          <>
            <h2>{otherName(active)}</h2>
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
                  onChange={(e) => setDraft(e.target.value)}
                  placeholder="Write a message…"
                />
                <button type="submit" disabled={!draft.trim()}>
                  Send
                </button>
              </form>
            )}
            {sendError && <p>{sendError}</p>}
          </>
        ) : (
          <p>Select a conversation</p>
        )}
      </section>
    </div>
  );
}
