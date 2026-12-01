import { useEffect, useReducer, useState } from "react";
import type { Channel } from "stream-chat";
import Avatar from "@/components/Avatar";
import { channel_data, channel_name } from "@/utils/channelUtils";
import { add_group_members, leave_group, remove_group_member, rename_group } from "@/api/chat";
import { get_friends } from "@/api/friends";
 
type Friend = { id: number; username: string; name?: string };
 
type Props = {
  channel: Channel;
  my_id: string;
  on_left: () => void;
  on_close: () => void;
};
 
/** Right-hand panel for group actions: members, add/remove (owner only), leave. */
export default function GroupPanel({ channel, my_id, on_left, on_close }: Props) {
  const [, rerender] = useReducer((n: number) => n + 1, 0);
  const [friends, set_friends] = useState<Friend[]>([]);
  const [to_add, set_to_add] = useState("");
  const [busy, set_busy] = useState(false);
  const [error, set_error] = useState("");
  const [editing, set_editing] = useState(false);
  const [name_draft, set_name_draft] = useState("");
  const current_name = channel_name(channel) ?? "Unnamed group";

  const handle_rename = () =>
    run(async () => {
      await rename_group(channel.id!, name_draft.trim());
      set_editing(false);
    });
 
  // Re-render when members join or leave, or ownership changes
  useEffect(() => {
    const subs = [
      channel.on("member.added", rerender),
      channel.on("member.removed", rerender),
      channel.on("channel.updated", rerender),
    ];
    return () => subs.forEach((s) => s.unsubscribe());
  }, [channel]);
 
  const owner_id = channel_data(channel).owner_id;
  const is_owner = owner_id === my_id;
 
  // Only the owner can add, so only the owner needs the friend list
  useEffect(() => {
    if (!is_owner) return;
    get_friends()
      .then((list) => set_friends(list as Friend[]))
      .catch(() => set_friends([]));
  }, [is_owner]);
 
  const members = Object.values(channel.state.members);
  const member_ids = new Set(members.map((m) => m.user_id));
  const addable = friends.filter((f) => !member_ids.has(String(f.id)));
 
  async function run(action: () => Promise<unknown>) {
    set_busy(true);
    set_error("");
    try {
      await action();
    } catch (e) {
      set_error(e instanceof Error ? e.message : "Something went wrong.");
    } finally {
      set_busy(false);
    }
  }
 
  const handle_add = () =>
    run(async () => {
      await add_group_members(channel.id!, [Number(to_add)]);
      set_to_add("");
    });
 
  const handle_remove = (user_id: string) =>
    run(() => remove_group_member(channel.id!, Number(user_id)));
 
  const handle_leave = () => {
    if (!window.confirm("Leave this group?")) return;
    run(async () => {
      await leave_group(channel.id!);
      on_left();
    });
  };
 
  return (
    <aside className="group-panel">
      <header className="group-panel-header">
        {editing ? (
          <form
            className="group-name-form"
            onSubmit={(e) => {
              e.preventDefault();
              if (name_draft.trim()) handle_rename();
            }}
          >
            <input
              value={name_draft}
              onChange={(e) => set_name_draft(e.target.value)}
              maxLength={50}
              autoFocus
              aria-label="Group name"
            />
            <div className="group-name-actions">
              <button
                type="submit"
                disabled={busy || !name_draft.trim() || name_draft.trim() === current_name}
              >
                Save
              </button>
              <button type="button" onClick={() => set_editing(false)}>
                Cancel
              </button>
            </div>
          </form>
        ) : (
          <div className="group-title">
            <h3>{current_name}</h3>
            {is_owner && (
              <button
                type="button"
                className="text-button"
                onClick={() => {
                  set_name_draft(current_name);
                  set_editing(true);
                }}
              >
                Rename
              </button>
            )}
          </div>
        )}
        <button
          type="button"
          className="icon-button"
          onClick={on_close}
          aria-label="Close group panel"
        >
          ×
        </button>
      </header>
 
      <h4>Members ({members.length})</h4>
      <ul className="member-list">
        {members.map((m) => (
          <li key={m.user_id}>
            <Avatar
              name={m.user?.name ?? ""}
              src={m.user?.image as string | undefined}
              size={40}
            />
            <span className="member-name">
              {m.user_id === my_id ? "You" : m.user?.name ?? "Unknown"}
            </span>
            {m.user_id === owner_id && <span className="tag">Owner</span>}
            {is_owner && m.user_id !== my_id && (
              <button
                type="button"
                className="link-button"
                disabled={busy}
                onClick={() => handle_remove(m.user_id!)}
              >
                Remove
              </button>
            )}
          </li>
        ))}
      </ul>
 
      {is_owner && (
        <form
          className="add-member"
          onSubmit={(e) => {
            e.preventDefault();
            if (to_add) handle_add();
          }}
        >
          <select value={to_add} onChange={(e) => set_to_add(e.target.value)}>
            <option value="">
              {addable.length ? "Add a friend…" : "No friends to add"}
            </option>
            {addable.map((f) => (
              <option key={f.id} value={f.id}>
                {f.name ?? f.username}
              </option>
            ))}
          </select>
          <button type="submit" disabled={!to_add || busy}>
            Add
          </button>
        </form>
      )}
 
      {error && <p className="panel-error">{error}</p>}
 
      <button type="button" className="leave-button" disabled={busy} onClick={handle_leave}>
        Leave group
      </button>
    </aside>
  );
}
 