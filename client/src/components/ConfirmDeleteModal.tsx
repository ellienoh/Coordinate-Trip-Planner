import { Modal, Button } from "react-bootstrap";
import type { Trip } from "../types/Trip";
import type { Organization } from "../types/Organization";

interface Props {
  on_no: () => void;
  on_yes: () => void;
  saving: boolean;
  object: string;
  will_delete: boolean;
}

export default function ConfirmDeleteModal({will_delete, object, saving, on_no, on_yes }: Props) {
  return (
    <Modal show={will_delete} onHide={on_no} centered>
      <Modal.Header closeButton>
        <Modal.Title>Confirm Delete</Modal.Title>
      </Modal.Header>
      <Modal.Body>
        <p>{`Are you sure you want to delete this ${object}?`}</p>
      </Modal.Body>
      <Modal.Footer>
        <Button variant="secondary" onClick={on_no}>No</Button>
        <Button variant="primary" onClick={on_yes} disabled={saving}>
          {saving ? "Deleting..." : "Delete"}
        </Button>
      </Modal.Footer>
    </Modal>
  );
}