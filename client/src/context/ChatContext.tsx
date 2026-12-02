import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { StreamChat } from "stream-chat";
import { get_chat_token } from "@/api/chat";

type ChatState = {
    client: StreamChat | null;
    error: "unauthorized" | "failed" | null;
};

const ChatContext = createContext<ChatState>({ client: null, error: null });

/** Connects to Stream once for everything inside it (navbar badge + Messages page). */
export function ChatProvider({ children }: { children: ReactNode }) {
    const [client, set_client] = useState<StreamChat | null>(null);
    const [error, set_error] = useState<ChatState["error"]>(null);

    useEffect(() => {
        let cancelled = false;
        let chat: StreamChat | null = null;

        (async () => {
            try {
                const { api_key, token, user_id, name } = await get_chat_token();
                chat = new StreamChat(api_key);
                await chat.connectUser({ id: user_id, name }, token);
                if (cancelled) chat.disconnectUser();
                else set_client(chat);
            } catch (err) {
                console.error("Chat connection failed:", err);
                if (!cancelled) {
                    set_error(
                        err instanceof Error && err.message === "unauthorized" ? "unauthorized" : "failed",
                    );
                }
            }
        })();

        return () => {
            cancelled = true;
            set_client(null);
            chat?.disconnectUser();
        };
    }, []);

    return <ChatContext.Provider value={{ client, error }}>{children}</ChatContext.Provider>;
}

export function useChatContext() {
    return useContext(ChatContext);
}