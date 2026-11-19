import { useState } from "react";
import { useNavigate } from "react-router";
import { MessageCircle } from "lucide-react";
import { start_dm } from "@/api/chat";

type MessageButtonProps = {
  user_id: number;
};

/** Opens (or creates) a direct conversation with this user. */
export default function MessageButton({ user_id }: MessageButtonProps) {
  const navigate = useNavigate();
  const [error, set_error] = useState("");
  const [loading, set_loading] = useState(false);

  async function handle_click() {
    set_loading(true);
    set_error("");
    try {
      const { channel_id } = await start_dm(user_id);
      navigate(`/messages?c=${channel_id}`);
    } catch (err) {
      set_error(err instanceof Error ? err.message : "Couldn't start the conversation.");
    } finally {
      set_loading(false);
    }
  }

  return (
    <>
      <button type="button" className="submit-button" onClick={handle_click} disabled={loading}>
        <MessageCircle size={16} /> {loading ? "Opening…" : "Message"}
      </button>
      {error && <p role="alert">{error}</p>}
    </>
  );
}