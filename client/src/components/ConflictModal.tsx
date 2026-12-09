import { Modal, Button } from "react-bootstrap";
import type { Activity } from "../types/Activity";
import { formatTimeRange } from "../utils/TimeFormatter";

interface Props {
  conflicts: Activity[];
  on_edit: () => void;
  on_save_anyway: () => void;
  saving: boolean;
}

export default function ConflictModal({ conflicts, saving, on_edit, on_save_anyway }: Props) {
  return (
    <Modal show={conflicts.length > 0} onHide={on_edit} centered>
      <Modal.Header closeButton>
        <Modal.Title>Time conflict</Modal.Title>
      </Modal.Header>
      <Modal.Body>
        <p>This activity overlaps with:</p>
        <ul>
          {conflicts.map(c => (
            <li key={c.id}>
              <strong>{c.title}</strong>: {formatTimeRange(c.start_time, c.end_time)} @ {c.location}
            </li>
          ))}
        </ul>
      </Modal.Body>
      <Modal.Footer>
        <Button variant="secondary" onClick={on_edit}>I changed my mind</Button>
        <Button variant="primary" onClick={on_save_anyway} disabled={saving}>
          {saving ? "Saving..." : "Continue Anyway"}
        </Button>
      </Modal.Footer>
    </Modal>
  );
}