"""Profile picture model (image bytes stored in the database for now)."""

from datetime import datetime, timezone

from extensions import db


class ProfilePicture(db.Model):
    """The uploaded profile picture of one user."""

    __tablename__ = "profile_pictures"

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    content_type = db.Column(db.String(50), nullable=False)
    data = db.Column(db.LargeBinary, nullable=False)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
