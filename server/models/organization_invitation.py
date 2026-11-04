"""Organization invitation model."""

from extensions import db


class OrganizationInvitation(db.Model):
    """A pending invitation for a user to join an organization."""

    __tablename__ = "organization_invitations"
    __table_args__ = (
        db.UniqueConstraint("organization_id", "invitee_id", name="uq_org_invitee"),
    )

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(
        db.Integer,
        db.ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    invitee_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    inviter_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    organization = db.relationship("Organization")
    invitee = db.relationship("User", foreign_keys=[invitee_id])
    inviter = db.relationship("User", foreign_keys=[inviter_id])
