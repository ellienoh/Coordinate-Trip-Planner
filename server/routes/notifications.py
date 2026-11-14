"""Notifications routes"""

from datetime import datetime, timezone

from flask import Blueprint, g, jsonify, request

from auth_utils import login_required
from extensions import db
from models import Notification

notifs_bp = Blueprint("notifs", __name__, url_prefix="/api/notifs")


@notifs_bp.post("")
@login_required
def create_notif():
    """Return the given notification"""
    user_id = g.current_user.id
    data = request.get_json(silent=True) or {}
    message = data.get("message", "").strip()

    if not message:
        return jsonify(error="No notification message was given"), 400

    notif = Notification(
        user_id=user_id,
        message=message,
        is_read=False,
        created_at=datetime.now(timezone.utc),
    )
    db.session.add(notif)
    db.session.commit()

    return (
        jsonify(
            id=notif.id,
            user_id=notif.user_id,
            message=notif.message,
            is_read=notif.is_read,
            created_at=notif.created_at.isoformat(),
        ),
        201,
    )
