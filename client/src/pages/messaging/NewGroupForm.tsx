import { useEffect, useState } from "react";
import { create_group } from "@/api/chat";
import { get_friends, type Friend } from "@/api/friends.ts";

type Props = {
  on_created: (channel_id: string) => void;
  on_cancel: () => void;
};

export default function NewGroupForm({ on_created, on_cancel }: Props) {
  const [friends, set_friends] = useState<Friend[]>([]);
  const [name, set_name] = useState("");
  const [selected, set_selected] = useState<Set<number>>(new Set());
  const [error, set_error] = useState("");
  const [submitting, set_submitting] = useState(false);

  useEffect(() => {
    get_friends().then(set_friends).catch(() => set_error("Couldn't load your friends."));
  }, []);

  function toggle(id: number) {
    set_selected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  const can_submit = name.trim() !== "" && selected.size >= 2 && !submitting;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!can_submit) return;
    set_submitting(true);
    set_error("");
    try {
      const group = await create_group(name.trim(), [...selected]);
      on_created(group.channel_id);
    } catch (err) {
      set_error(err instanceof Error ? err.message : "Could not create group.");
    } finally {
      set_submitting(false);
    }
  }

  return (
    <form onSubmit={submit}>
      <h2>New group</h2>
      <input
        value={name}
        onChange={(e) => set_name(e.target.value)}
        placeholder="Group name"
        maxLength={100}
      />
      {friends.length < 2 && <p>You need at least two friends to start a group.</p>}
      <ul>
        {friends.map((f) => (
          <li key={f.id}>
            <label>
              <input type="checkbox" checked={selected.has(f.id)} onChange={() => toggle(f.id)} />
              {f.display_name}
            </label>
          </li>
        ))}
      </ul>
      {error && <p>{error}</p>}
      <button type="button" onClick={on_cancel}>Cancel</button>
      <button type="submit" disabled={!can_submit}>
        {submitting ? "Creating…" : "Create group"}
      </button>
    </form>
  );
}