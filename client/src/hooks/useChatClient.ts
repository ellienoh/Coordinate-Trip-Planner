import { useChatContext } from "@/context/ChatContext";

export function useChatClient() {
  return useChatContext();
}