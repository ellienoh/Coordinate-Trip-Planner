import { useEffect, useState } from "react";
import { useChatClient } from "./useChatClient";

/** Total unread messages across all chats, kept live by Stream events. */
export function useTotalUnread() {
  const { client } = useChatClient();
  const [count, set_count] = useState(0);

  useEffect(() => {
    if (!client) {
      set_count(0);
      return;
    }
    set_count(Number(client.user?.total_unread_count ?? 0));
    // Many events (new message, mark read, ...) carry the updated total
    const sub = client.on((event) => {
        if ("total_unread_count" in event && typeof event.total_unread_count === "number") {
            set_count(event.total_unread_count);
        }
    });
    return () => sub.unsubscribe();
  }, [client]);

  return count;
}