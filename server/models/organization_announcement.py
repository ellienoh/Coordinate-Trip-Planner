"""Organization announcement model."""

from datetime import datetime, timezone

from extensions import db


class OrganizationAnnouncement(db.Model):
    """An announcement posted by an organizer for all members of an organization."""

    __tablename__ = "organization_announcements"

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(
        db.Integer,
        db.ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    author_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.String(2000), nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at = db.Column(db.DateTime(timezone=True), nullable=True)
    organization = db.relationship("Organization")
    author = db.relationship("User")
