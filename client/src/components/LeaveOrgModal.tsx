import { Modal, Button } from "react-bootstrap";

interface Props {
  on_no: () => void;
  on_yes: () => void;
  saving: boolean;
  will_leave: boolean;
}

export default function LeaveOrgModal({will_leave, saving, on_no, on_yes }: Props) {
  return (
    <Modal show={will_leave} onHide={on_no} centered>
      <Modal.Header closeButton>
        <Modal.Title>Confirm Delete</Modal.Title>
      </Modal.Header>
      <Modal.Body>
        <p>{`Are you sure you want to leave this organization?`}</p>
      </Modal.Body>
      <Modal.Footer>
        <Button variant="secondary" onClick={on_no}>No</Button>
        <Button variant="primary" onClick={on_yes} disabled={saving}>
          {saving ? "Leaving..." : "Leave"}
        </Button>
      </Modal.Footer>
    </Modal>
  );
}