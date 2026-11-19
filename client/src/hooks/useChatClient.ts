import { useEffect, useState } from "react";
import { StreamChat } from "stream-chat";
import { get_chat_token } from "../api/chat";

export function useChatClient() {
  const [client, setClient] = useState<StreamChat | null>(null);
  const [error, setError] = useState<"unauthorized" | "failed" | null>(null);

  useEffect(() => {
    let cancelled = false;
    let chat: StreamChat | null = null;

    (async () => {
      try {
        const { api_key, token, user_id, name } = await get_chat_token();
        chat = new StreamChat(api_key);
        await chat.connectUser({ id: user_id, name }, token);
        if (cancelled) chat.disconnectUser();
        else setClient(chat);
      } catch (err) {
        console.error("Chat connection failed:", err);
        if (!cancelled) {
          setError(err instanceof Error && err.message === "unauthorized" ? "unauthorized" : "failed");
        }
      }
    })();

    return () => {
      cancelled = true;
      setClient(null);
      chat?.disconnectUser();
    };
  }, []);

  return { client, error };
}