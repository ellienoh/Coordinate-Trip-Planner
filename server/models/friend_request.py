"""FriendRequest model."""

from datetime import datetime, timezone

import sqlalchemy as sa

from extensions import db


class FriendRequest(db.Model):
    """A friend request between two users, tracking its full lifecycle."""

    __tablename__ = "friend_requests"

    id = db.Column(db.Integer, primary_key=True)
    requester_username = db.Column(db.String(50), nullable=False)
    requestee_username = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="pending")
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        sa.UniqueConstraint("requester_username", "requestee_username"),
        sa.CheckConstraint(
            "requester_username != requestee_username",
            name="ck_friend_requests_no_self",
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'accepted', 'declined')",
            name="ck_friend_requests_status",
        ),
    )
