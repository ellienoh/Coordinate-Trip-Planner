import type { Channel } from "stream-chat";
 
export type CoordinateChannelData = { name?: string; owner_id?: string };
 
/** Custom fields we store on a channel (the JS client nests them under `custom`). */
export const channel_data = (ch: Channel) =>
  (ch.data?.custom ?? {}) as CoordinateChannelData;
 
/** Name stored on the channel (group chats and org rooms), if any. */
export const channel_name = (ch: Channel): string | undefined => {
  const data = ch.data;
  if (data && "name" in data && typeof data.name === "string") return data.name;
  const custom_name = channel_data(ch).name;
  return typeof custom_name === "string" ? custom_name : undefined;
};
 
/** The other person in a direct message. */
export const dm_partner = (ch: Channel, my_id: string) =>
  Object.values(ch.state.members).find((m) => m.user_id !== my_id)?.user;
 
export const conversation_title = (ch: Channel, my_id: string) =>
  channel_name(ch) ??
  (ch.type === "group" ? "Unnamed group" : dm_partner(ch, my_id)?.name ?? "Unknown");
 
/** Picture for the conversation header: the other person's for DMs, none for named chats. */
export const conversation_image = (ch: Channel, my_id: string) =>
  ch.type === "messaging" && !channel_name(ch)
    ? (dm_partner(ch, my_id)?.image as string | undefined)
    : undefined;