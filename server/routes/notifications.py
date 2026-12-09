"""Notifications routes"""

from datetime import datetime, timezone

from flask import Blueprint, g, jsonify, request
from sqlalchemy import and_, select, update

from auth_utils import login_required
from extensions import db
from models import Notification, User

notifs_bp = Blueprint("notifs", __name__, url_prefix="/api/notifs")


def _serialize_notif(n):
    return dict(
        id=n.id,
        user_id=n.user_id,
        message=n.message,
        created_at=n.created_at,
        link=n.link,
    )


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


@notifs_bp.delete("/<int:notif_id>")
@login_required
def delete_notif(notif_id):
    """Delete a notification by id"""
    user_id = g.current_user.id
    notif = db.session.get(Notification, notif_id)

    if not notif:
        return jsonify(error="Notification not found"), 404

    if notif.user_id != user_id:
        return jsonify(error="Permission denied"), 403

    db.session.delete(notif)
    db.session.commit()

    return jsonify(success=True), 200


@notifs_bp.put("/<int:notif_id>/read")
@login_required
def read_notif(notif_id):
    """Toggle is_read on a notification"""
    user_id = g.current_user.id
    notif = db.session.get(Notification, notif_id)

    if not notif:
        return jsonify(error="Notification not found"), 404

    if notif.user_id != user_id:
        return jsonify(error="Permission denied"), 403

    if notif.is_read:
        return jsonify(error="Already read"), 400

    notif.is_read = True
    db.session.commit()

    return jsonify(is_read=notif.is_read), 200


@notifs_bp.get("<int:notif_id>")
@login_required
def get_notif(notif_id):
    """Get a specified notification"""
    user_id = g.current_user.id
    notif = db.session.get(Notification, notif_id)

    if not notif or notif.is_silent:
        return jsonify(error="Notification not found"), 404

    if notif.user_id != user_id:
        return jsonify(error="Permission denied"), 403

    return _serialize_notif(notif), 200


@notifs_bp.get("")
@login_required
def list_my_notifs():
    """Get all of my notifications"""
    user_id = g.current_user.id

    def fetch(is_read):
        rows = db.session.execute(
            select(Notification)
            .where(
                and_(Notification.user_id == user_id),
                Notification.is_read.is_(is_read),
                Notification.is_silent.is_(False),
            )
            .order_by(Notification.created_at.desc())
        ).scalars()
        return [_serialize_notif(n) for n in rows]

    return jsonify(read=fetch(True), not_read=fetch(False)), 200


@notifs_bp.delete("")
@login_required
def delete_all_my_notifs():
    """Delete all of the user's notifications"""
    user = db.session.get(User, g.current_user.id)
    user.notifications.clear()
    db.session.commit()
    return jsonify(success=True), 200


@notifs_bp.put("/read_all")
@login_required
def read_all_my_notifs():
    """Read all of the user's notifcations"""
    user_id = g.current_user.id
    stmt = (
        update(Notification)
        .where(
            and_(Notification.user_id == user_id),
            Notification.is_read.is_(False),
            Notification.is_silent.is_(False),
        )
        .values(is_read=True)
    )
    db.session.execute(stmt)
    db.session.commit()
    return jsonify(success=True), 200
