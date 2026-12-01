import { useEffect, useState } from "react";
import { useSearchParams } from "react-router";
import type { Channel } from "stream-chat";
import { useChatClient } from "@/hooks/useChatClient";
import NewGroupForm from "./NewGroupForm";
import ConversationView from "./ConversationView";
import GroupPanel from "./GroupPanel";
import { conversation_title } from "@/utils/channelUtils";
import "./messaging.css";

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
  const [show_new_group, set_show_new_group] = useState(false);
  const [panel_open, set_panel_open] = useState(false);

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
    set_active((cur) => {
      if (cur?.cid !== cid) return cur;
      set_panel_open(false);
      return null;
    });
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
          key={active.cid}
          channel={active}
          title={conversation_title(active, my_id)}
          my_id={my_id}
          panel_open={panel_open}
          on_toggle_panel={
            active.type === "group" ? () => set_panel_open((open) => !open) : undefined
          }
        />
      ) : (
        <section className="conversation conversation-empty">
          <p>Select a conversation</p>
        </section>
      )}
 
      {show_panel && active && (
        <GroupPanel
          key={active.cid}
          channel={active}
          my_id={my_id}
          on_left={() => remove_channel(active.cid)}
          on_close={() => set_panel_open(false)}
        />
      )}
    </div>
  );
}
