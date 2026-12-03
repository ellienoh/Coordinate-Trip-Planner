import { useEffect, useReducer, useState, } from "react";
import { useSearchParams } from "react-router";
import type { Channel } from "stream-chat";
import { useChatClient } from "@/hooks/useChatClient";
import NewGroupForm from "./NewGroupForm";
import ConversationView from "./ConversationView";
import GroupPanel from "./GroupPanel";
import { conversation_title } from "@/utils/channelUtils";
import "./messaging.css";

export default function Messages() {
  const { client, error } = useChatClient();
  const [search_params] = useSearchParams();
  const [channels, set_channels] = useState<Channel[]>([]);
  const [active, set_active] = useState<Channel | null>(null);
  const [show_new_group, set_show_new_group] = useState(false);
  const [panel_open, set_panel_open] = useState(false);
  const [, bump_unread] = useReducer((n: number) => n + 1, 0);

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
        if (match) {
          set_active(match);
        } else if (requested) {
          // Not among the most recent chats: fetch it on its own
          client
            .queryChannelsAndHydrate({
              filter_conditions: {
                type: { $in: ["messaging", "group"] },
                id: requested,
                members: { $in: [my_id] },
              },
              watch: true,
              state: true,
            })
            .then(([found]) => {
              if (cancelled || !found) return;
              set_channels((prev) => [found, ...prev.filter((c) => c.cid !== found.cid)]);
              set_active(found);
            })
            .catch(() => {});
        }
      });
    return () => {
      cancelled = true;
    };
  }, [client, search_params]);

  // Re-render badges whenever unread counts change
  useEffect(() => {
    if (!client) return;
    const subs = [
      client.on("message.new", bump_unread),
      client.on("notification.message_new", bump_unread),
      client.on("notification.mark_read", bump_unread),
      client.on("message.read", bump_unread),
    ];
    return () => subs.forEach((s) => s.unsubscribe());
  }, [client]);

  // Drop a chat from the list when we're removed from it (or leave in another tab)
  useEffect(() => {
    if (!client) return;
    const sub = client.on("notification.removed_from_channel", (event) => {
      const cid = event.channel?.cid ?? event.cid;
      if (cid) remove_channel(cid);
    });
    return () => sub.unsubscribe();
  }, [client]);

  function remove_channel(cid: string) {
    set_channels((prev) => prev.filter((c) => c.cid !== cid));
    set_active((cur) => (cur?.cid === cid ? null : cur));
    set_panel_open(false);
  }

  function open_conversation(ch: Channel) {
    set_show_new_group(false);
    if (ch.cid !== active?.cid) set_panel_open(false);
    set_active(ch);
  }

  async function handle_group_created(channel_id: string) {
    if (!client) return;
    const ch = client.channel("group", channel_id);
    await ch.watch();
    set_channels((prev) => [ch, ...prev.filter((c) => c.cid !== ch.cid)]);
    set_active(ch);
    set_show_new_group(false);
  }

  if (error === "unauthorized") return <p>Please log in to see your messages.</p>;
  if (error === "failed") return <p>Couldn't connect to messages. Try refreshing.</p>;
  if (!client) return <p>Loading messages…</p>;

  const my_id = client.userId!;
  const show_panel = panel_open && active?.type === "group" && !show_new_group;
  const target_message_id =
    active && active.id === search_params.get("c") ? search_params.get("m") : null;

return (
    <div className={`messages-page${show_panel ? " with-panel" : ""}`}>
      {/* Sidebar: still the plain version; restyle next */}
      <aside className="conversation-list">
        <button type="button" onClick={() => set_show_new_group(true)}>
          New group
        </button>
        {channels.length === 0 && <p>No conversations yet.</p>}
        {channels.map((ch) => (
          <button
            key={ch.cid}
            onClick={() => open_conversation(ch)}
            aria-current={ch.cid === active?.cid}
          >
            {conversation_title(ch, my_id)}
            {ch.countUnread() > 0 && (
              <span className="unread-badge" aria-label={`${ch.countUnread()} unread`}>
                {ch.countUnread() > 99 ? "99+" : ch.countUnread()}
              </span>
            )}
          </button>
        ))}
      </aside>
 
      {show_new_group ? (
        <section className="conversation">
          <NewGroupForm
            on_created={handle_group_created}
            on_cancel={() => set_show_new_group(false)}
          />
        </section>
      ) : active ? (
        <ConversationView
          key={`chat-${active.cid}`}
          channel={active}
          title={conversation_title(active, my_id)}
          my_id={my_id}
          panel_open={panel_open}
          on_toggle_panel={
            active.type === "group" ? () => set_panel_open((open) => !open) : undefined
          }
          target_message_id={target_message_id}
        />
      ) : (
        <section className="conversation conversation-empty">
          <p>Select a conversation</p>
        </section>
      )}
 
      {show_panel && active && (
        <GroupPanel
          key={`group-${active.cid}`}
          channel={active}
          my_id={my_id}
          on_left={() => remove_channel(active.cid)}
          on_close={() => set_panel_open(false)}
        />
      )}
    </div>
  );
}
