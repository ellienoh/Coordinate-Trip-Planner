import { Modal, Button } from "react-bootstrap";

interface Props {
  on_exit: () => void;
  on_join: () => void;
  on_request_to_join: () => void;
  on_cancel_request: () => void;
  saving: boolean;
  org_name: string | null;
  org_about: string | null;
  member_limit: number | null;
  member_count: number | null;
  already_member: boolean;
  already_owner: boolean;
  is_request_to_join: boolean;
  show_org: boolean;
  requesting_to_join: boolean;
}

export default function ViewPublicOrgModal({org_name, org_about, member_limit, member_count, saving, requesting_to_join, show_org,
  already_member, already_owner, is_request_to_join, on_join, on_exit, on_request_to_join, on_cancel_request }: Props) {
  return (
    <Modal show={show_org} onHide={on_exit} centered>
      <Modal.Header closeButton>
        <Modal.Title>{org_name}</Modal.Title>
      </Modal.Header>
      <Modal.Body>
        <p className="org-about">{org_about}</p>
        <p className="org-member-count">Members: {member_count} / {member_limit}</p>
        <p className="org-is-request-to-join">{is_request_to_join ? "This organization is request-to-join only." : ""}</p>
      </Modal.Body>
      <Modal.Footer>
        {already_member ? (
          <Button variant="secondary" onClick={on_exit} disabled={saving}>
            You are already a member
          </Button>
        ) : already_owner ? (
          <Button variant="secondary" onClick={on_exit} disabled={saving}>
            You own this organization
          </Button>
        ) : requesting_to_join ? (
          <Button variant="primary" onClick={on_cancel_request} disabled={saving}>
            Cancel join request
          </Button>
        ) : is_request_to_join ? (
          <Button variant="primary" onClick={on_request_to_join} disabled={saving}>
            {saving ? "Requesting..." : "Request to Join"}
          </Button>
        ) : (
          <Button variant="primary" onClick={on_join} disabled={saving}>
            {saving ? "Joining..." : "Join Organization"}
          </Button>
        )}
      </Modal.Footer>
    </Modal>
  );
}