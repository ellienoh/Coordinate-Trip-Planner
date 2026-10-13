"""Wish-list item model."""

from datetime import datetime, timezone

from sqlalchemy import UniqueConstraint

from extensions import db


class WishlistItem(db.Model):
    """A travel destination on a user's wish-list."""

    __tablename__ = "wishlist_items"
    __table_args__ = (UniqueConstraint("user_id", "destination"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    destination = db.Column(db.String(500), nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
