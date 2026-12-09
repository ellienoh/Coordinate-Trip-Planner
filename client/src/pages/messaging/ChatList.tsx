import { useState } from "react";
import type { Channel } from "stream-chat";
import { conversation_title } from "@/utils/channelUtils";
import Avatar from "@/components/Avatar";
import "./messaging.css";
 
// DMs show the other person's avatar. Group chats show the group's image if
// it has one; otherwise Avatar shows the first letter of the title.
function chat_avatar_src(ch: Channel, my_id: string): string | null {
  if (ch.type !== "group") {
    const other = Object.values(ch.state.members).find((m) => m.user?.id !== my_id);
    const image = other?.user?.image;
    if (typeof image === "string" && image) return image;
  }
  const image = (ch.data as { image?: string } | undefined)?.image;
  return image || null;
}
 
type ChatListProps = {
  channels: Channel[];
  active_cid?: string;
  my_id: string;
  on_select: (channel: Channel) => void;
  on_new_group: () => void;
};
 
// Left panel of the Messages page: search pill + "new group" button, then the chats.
export default function ChatList({ channels, active_cid, my_id, on_select, on_new_group }: ChatListProps) {
  const [query, set_query] = useState("");
  const needle = query.trim().toLowerCase();
 
  const visible = needle
    ? channels.filter((ch) => conversation_title(ch, my_id).toLowerCase().includes(needle))
    : channels;
 
  return (
    <aside className="chat-list">
      <div className="chat-list__search">
        <input
          type="search"
          placeholder="Search Messages"
          value={query}
          onChange={(e) => set_query(e.target.value)}
          aria-label="Search messages"
        />
        <button
          type="button"
          className="chat-list__new-group"
          onClick={on_new_group}
          aria-label="New group"
          title="New group"
        >
          +
        </button>
      </div>
 
      <div className="chat-list__items">
        {visible.map((ch) => {
          const active = ch.cid === active_cid;
          const title = conversation_title(ch, my_id);
          const unread = active ? 0 : ch.countUnread();
          return (
            <button
              key={ch.cid}
              type="button"
              className={`chat-list-item${active ? " chat-list-item--active" : ""}`}
              onClick={() => on_select(ch)}
              aria-current={active}
            >
              <span className="chat-list-item__avatar" aria-hidden="true">
                <Avatar name={title} src={chat_avatar_src(ch, my_id)} size={46} />
              </span>
              <span className="chat-list-item__name">{title}</span>
              {unread > 0 && (
                <span className="chat-list-item__unread" aria-label={`${unread} unread`}>
                  {unread > 99 ? "99+" : unread}
                </span>
              )}
            </button>
          );
        })}
        {visible.length === 0 && (
          <p className="chat-list__empty">
            {needle ? "No chats match your search" : "No conversations yet."}
          </p>
        )}
      </div>
    </aside>
  );
}
 