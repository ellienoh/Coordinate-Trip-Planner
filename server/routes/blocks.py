"""Block routes: block and unblock users, and check who may message whom."""

from flask import Blueprint, g, jsonify, request
from sqlalchemy import and_, delete, or_, select

from auth_utils import login_required
from extensions import db
from models import (
    FriendRequest,
    OrganizationInvitation,
    Trip,
    TripInvitation,
    User,
    UserBlock,
)
from routes.chat import set_dm_frozen
from utils.privacy import can_send_message

blocks_bp = Blueprint("blocks", __name__, url_prefix="/api")


def _find_user(username):
    """Return the user with this username, or None."""
    return db.session.execute(
        select(User).where(User.username == username.strip().lower())
    ).scalar()


@blocks_bp.get("/blocks")
@login_required
def list_blocked_users():
    """List the users the logged-in user has blocked."""
    rows = db.session.execute(
        select(User)
        .join(UserBlock, UserBlock.blocked_id == User.id)
        .where(UserBlock.blocker_id == g.current_user.id)
        .order_by(User.username)
    ).scalars()
    return jsonify(
        blocked=[{"username": u.username, "display_name": u.display_name} for u in rows]
    )


@blocks_bp.post("/blocks")
@login_required
def block_user():
    """Block a user. Blocking someone twice is fine."""
    data = request.get_json(silent=True) or {}
    username = data.get("username")
    if not isinstance(username, str) or not username.strip():
        return jsonify(error="username is required"), 400

    target = _find_user(username)
    if target is None:
        return jsonify(error="User not found."), 404
    if target.id == g.current_user.id:
        return jsonify(error="You can't block yourself."), 400

    already = db.session.execute(
        select(UserBlock).where(
            UserBlock.blocker_id == g.current_user.id,
            UserBlock.blocked_id == target.id,
        )
    ).scalar()
    if already is not None:
        return jsonify(username=target.username), 200

    db.session.add(UserBlock(blocker_id=g.current_user.id, blocked_id=target.id))

    # Blocking ends any friendship or pending friend request
    me = g.current_user.username
    db.session.execute(
        delete(FriendRequest).where(
            or_(
                and_(
                    FriendRequest.requester_username == me,
                    FriendRequest.requestee_username == target.username,
                ),
                and_(
                    FriendRequest.requester_username == target.username,
                    FriendRequest.requestee_username == me,
                ),
            )
        )
    )

    # It also cancels pending trip invitations between them, in both directions
    my_trips = select(Trip.id).where(Trip.owner_id == g.current_user.id)
    their_trips = select(Trip.id).where(Trip.owner_id == target.id)
    db.session.execute(
        delete(TripInvitation).where(
            TripInvitation.status == "pending",
            or_(
                and_(
                    TripInvitation.trip_id.in_(my_trips),
                    TripInvitation.invitee_id == target.id,
                ),
                and_(
                    TripInvitation.trip_id.in_(their_trips),
                    TripInvitation.invitee_id == g.current_user.id,
                ),
            ),
        )
    )
    db.session.execute(
        delete(OrganizationInvitation).where(
            or_(
                and_(
                    OrganizationInvitation.inviter_id == g.current_user.id,
                    OrganizationInvitation.invitee_id == target.id,
                ),
                and_(
                    OrganizationInvitation.inviter_id == target.id,
                    OrganizationInvitation.invitee_id == g.current_user.id,
                ),
            )
        )
    )
    db.session.commit()
    set_dm_frozen(g.current_user.id, target.id, True)
    return jsonify(username=target.username), 201


@blocks_bp.delete("/blocks/<string:username>")
@login_required
def unblock_user(username):
    """Unblock a user the logged-in user has blocked."""
    target = _find_user(username)
    block = None
    if target is not None:
        block = db.session.execute(
            select(UserBlock).where(
                UserBlock.blocker_id == g.current_user.id,
                UserBlock.blocked_id == target.id,
            )
        ).scalar()
    if block is None:
        return jsonify(error="You have not blocked this user."), 404

    db.session.delete(block)
    db.session.commit()

    if (
        can_send_message(g.current_user, target)[0]
        and can_send_message(target, g.current_user)[0]
    ):
        set_dm_frozen(g.current_user.id, target.id, False)
    return jsonify(message="User unblocked"), 200


@blocks_bp.get("/users/<string:username>/can-message")
@login_required
def check_can_message(username):
    """Say whether the logged-in user may send a direct message to this user."""
    recipient = _find_user(username)
    if recipient is None:
        return jsonify(error="User not found."), 404

    allowed, reason = can_send_message(g.current_user, recipient)
    return jsonify(allowed=allowed, reason=reason), 200
