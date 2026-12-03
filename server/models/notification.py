"""Notifications model"""

from datetime import datetime, timezone

from extensions import db


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user = db.relationship("User", back_populates="notifications")
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    message = db.Column(db.String(255), nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.now(timezone.utc))
    link = db.Column(db.String(255), nullable=True)
    # True for dedup-only rows (e.g. mention anchors for email-only users) that
    # must not appear in the notification center or unread count.
    is_silent = db.Column(
        db.Boolean, nullable=False, default=False, server_default="false"
    )
