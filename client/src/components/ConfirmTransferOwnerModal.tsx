import { Modal, Button } from "react-bootstrap";

interface Props {
  on_no: () => void;
  on_yes: () => void;
  saving: boolean;
  user_to_transfer: string | null;
  will_transfer: boolean;
}

export default function ConfirmTransferOwnerModal({will_transfer, user_to_transfer, saving, on_no, on_yes }: Props) {
  return (
    <Modal show={will_transfer} onHide={on_no} centered>
      <Modal.Header closeButton>
        <Modal.Title>Confirm Transfer Ownership</Modal.Title>
      </Modal.Header>
      <Modal.Body>
        <p>{`Are you sure you want to transfer ownership to ${user_to_transfer}?`}</p>
      </Modal.Body>
      <Modal.Footer>
        <Button variant="secondary" onClick={on_no}>No</Button>
        <Button variant="primary" onClick={on_yes} disabled={saving}>
          {saving ? "Transferring..." : "Transfer Ownership"}
        </Button>
      </Modal.Footer>
    </Modal>
  );
}