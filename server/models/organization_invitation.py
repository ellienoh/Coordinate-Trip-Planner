from extensions import db


class OrganizationInvitation(db.Model):
    """A pending or resolved invitation to join an organization."""

    __tablename__ = "organization_invitations"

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
    status = db.Column(db.String(20), nullable=False, default="pending")
    invitee = db.relationship("User", foreign_keys=[invitee_id])
    inviter = db.relationship("User", foreign_keys=[inviter_id])
