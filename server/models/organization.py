"""Organization model."""

from extensions import db


class Organization(db.Model):
    """An organization that can own trips."""

    __tablename__ = "organizations"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    about = db.Column(db.String(1000), nullable=True)
    owner_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    is_archived = db.Column(db.Boolean, nullable=False, default=False)
    org_type = db.Column(db.String(50), nullable=True)
    owner = db.relationship("User", back_populates="owned_organizations")
    members = db.relationship(
        "User", secondary="organization_members", back_populates="memberships"
    )


member_association_table = db.Table(
    "organization_members",
    db.Column(
        "user_id",
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    db.Column(
        "organization_id",
        db.Integer,
        db.ForeignKey("organizations.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)
