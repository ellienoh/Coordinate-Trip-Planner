"""Friend request routes."""

from flask import Blueprint, jsonify, request, session
from sqlalchemy import and_, or_, select
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import User
from models.friend_request import FriendRequest
from routes.chat import refresh_dm_frozen
from utils.notifications import notify_friend_request
from utils.privacy import get_block_message

friends_bp = Blueprint("friends", __name__, url_prefix="/api")

_ACTION_TO_STATUS = {"accept": "accepted", "decline": "declined"}


def _require_login():
    """Return (user, None) if logged in, else (None, error_response)."""
    user_id = session.get("user_id")
    user = db.session.get(User, user_id) if user_id is not None else None
    if user is None:
        session.clear()
        return None, (jsonify(error="Not logged in."), 401)
    return user, None


def _friendship_exists(username_a: str, username_b: str) -> bool:
    """Return True if an accepted friendship exists between the two users."""
    return (
        db.session.execute(
            select(FriendRequest).where(
                FriendRequest.status == "accepted",
                or_(
                    and_(
                        FriendRequest.requester_username == username_a,
                        FriendRequest.requestee_username == username_b,
                    ),
                    and_(
                        FriendRequest.requester_username == username_b,
                        FriendRequest.requestee_username == username_a,
                    ),
                ),
            )
        ).scalar()
        is not None
    )


@friends_bp.post("/friend-requests")
def send_friend_request():
    """Send a friend request to another user."""
    me, err = _require_login()
    if err:
        return err

    data = request.get_json(silent=True) or {}
    _v = data.get("requestee_username")
    requestee_username = (_v if isinstance(_v, str) else "").strip()

    if not requestee_username:
        return jsonify(error="requestee_username is required"), 400

    if requestee_username == me.username:
        return jsonify(error="Cannot send a friend request to yourself"), 400

    requestee = db.session.execute(
        select(User).where(User.username == requestee_username)
    ).scalar()
    if requestee is None:
        return jsonify(error="No user with that username exists"), 404

    block_message = get_block_message(me.id, requestee.id)
    if block_message:
        return jsonify(error=block_message), 403

    if _friendship_exists(me.username, requestee_username):
        return jsonify(error="Already friends with this user"), 409

    existing = db.session.execute(
        select(FriendRequest).where(
            FriendRequest.requester_username == me.username,
            FriendRequest.requestee_username == requestee_username,
        )
    ).scalar()

    if existing is not None and existing.status == "pending":
        return jsonify(error="A pending request to this user already exists"), 409

    # Check if there's a pending request from the other direction
    reverse_pending = db.session.execute(
        select(FriendRequest).where(
            FriendRequest.requester_username == requestee_username,
            FriendRequest.requestee_username == me.username,
            FriendRequest.status == "pending",
        )
    ).scalar()
    if reverse_pending is not None:
        return jsonify(error="That user has already sent you a friend request"), 409

    fr = FriendRequest(
        requester_username=me.username,
        requestee_username=requestee_username,
    )
    db.session.add(fr)
    notify_friend_request(me.display_name or me.username, requestee.id)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="A pending request to this user already exists"), 409

    return (
        jsonify(
            id=fr.id,
            requester_username=fr.requester_username,
            requestee_username=fr.requestee_username,
            status=fr.status,
        ),
        201,
    )


@friends_bp.get("/friend-requests/incoming")
def list_incoming_requests():
    """List pending friend requests sent to the logged-in user."""
    me, err = _require_login()
    if err:
        return err

    rows = (
        db.session.execute(
            select(FriendRequest).where(
                FriendRequest.requestee_username == me.username,
                FriendRequest.status == "pending",
            )
        )
        .scalars()
        .all()
    )

    requester_names = {r.requester_username for r in rows}
    display_names = {}
    if requester_names:
        users = (
            db.session.execute(select(User).where(User.username.in_(requester_names)))
            .scalars()
            .all()
        )
        display_names = {u.username: u.display_name for u in users}

    return jsonify(
        requests=[
            {
                "id": r.id,
                "requester_username": r.requester_username,
                "requester_display_name": display_names.get(r.requester_username),
                "status": r.status,
            }
            for r in rows
        ]
    )


@friends_bp.get("/friend-requests/outgoing")
def list_outgoing_requests():
    """List pending friend requests sent by the logged-in user."""
    me, err = _require_login()
    if err:
        return err

    rows = (
        db.session.execute(
            select(FriendRequest).where(
                FriendRequest.requester_username == me.username,
                FriendRequest.status == "pending",
            )
        )
        .scalars()
        .all()
    )

    requestee_names = {r.requestee_username for r in rows}
    display_names = {}
    if requestee_names:
        users = (
            db.session.execute(select(User).where(User.username.in_(requestee_names)))
            .scalars()
            .all()
        )
        display_names = {u.username: u.display_name for u in users}

    return jsonify(
        requests=[
            {
                "id": r.id,
                "requestee_username": r.requestee_username,
                "requestee_display_name": display_names.get(r.requestee_username),
                "status": r.status,
            }
            for r in rows
        ]
    )


@friends_bp.patch("/friend-requests/<int:request_id>")
def respond_to_friend_request(request_id):
    """Accept or decline a pending friend request sent to the logged-in user."""
    me, err = _require_login()
    if err:
        return err

    fr = db.session.get(FriendRequest, request_id)
    if fr is None:
        return jsonify(error="Friend request not found"), 404

    if fr.requestee_username != me.username:
        return jsonify(error="Not authorized to respond to this request"), 403

    if fr.status != "pending":
        return jsonify(error="This request has already been resolved"), 409

    data = request.get_json(silent=True) or {}
    _v = data.get("action")
    action = (_v if isinstance(_v, str) else "").strip()

    if action not in _ACTION_TO_STATUS:
        return jsonify(error="action must be 'accept' or 'decline'"), 400

    if action == "decline":
        db.session.delete(fr)
        db.session.commit()
        return jsonify(message="Friend request declined"), 200

    requester_username = fr.requester_username
    requestee_username = fr.requestee_username
    fr.status = _ACTION_TO_STATUS[action]
    db.session.commit()

    user_a = db.session.execute(
        select(User).where(User.username == requester_username)
    ).scalar()
    user_b = db.session.execute(
        select(User).where(User.username == requestee_username)
    ).scalar()
    if user_a is not None and user_b is not None:
        refresh_dm_frozen(user_a, user_b)

    return jsonify(
        id=fr.id,
        requester_username=fr.requester_username,
        requestee_username=fr.requestee_username,
        status=fr.status,
    )


@friends_bp.delete("/friend-requests/<int:request_id>")
def cancel_or_remove_friend_request(request_id):
    """Cancel a pending request (requester only) or remove an accepted friendship."""
    me, err = _require_login()
    if err:
        return err

    fr = db.session.get(FriendRequest, request_id)
    if fr is None:
        return jsonify(error="Friend request not found"), 404

    is_participant = me.username in (fr.requester_username, fr.requestee_username)

    if fr.status == "pending":
        if fr.requester_username != me.username:
            return jsonify(error="Only the sender can cancel a pending request"), 403
        db.session.delete(fr)
        db.session.commit()
        return jsonify(message="Friend request cancelled"), 200

    if fr.status == "accepted":
        if not is_participant:
            return jsonify(error="Not authorized to remove this friendship"), 403
        user_a = db.session.execute(
            select(User).where(User.username == fr.requester_username)
        ).scalar()
        user_b = db.session.execute(
            select(User).where(User.username == fr.requestee_username)
        ).scalar()
        db.session.delete(fr)
        db.session.commit()
        if user_a is not None and user_b is not None:
            refresh_dm_frozen(user_a, user_b)
        return jsonify(message="Friendship removed"), 200

    return jsonify(error="This request cannot be deleted"), 409


@friends_bp.get("/friends")
def list_friends():
    """List all accepted friends of the logged-in user."""
    me, err = _require_login()
    if err:
        return err

    rows = (
        db.session.execute(
            select(FriendRequest).where(
                FriendRequest.status == "accepted",
                or_(
                    FriendRequest.requester_username == me.username,
                    FriendRequest.requestee_username == me.username,
                ),
            )
        )
        .scalars()
        .all()
    )

    fr_id_by_name = {
        (
            r.requestee_username
            if r.requester_username == me.username
            else r.requester_username
        ): r.id
        for r in rows
    }

    users = []
    if fr_id_by_name:
        users = (
            db.session.execute(select(User).where(User.username.in_(fr_id_by_name)))
            .scalars()
            .all()
        )

    return jsonify(
        friends=[
            {
                "id": u.id,
                "username": u.username,
                "display_name": u.display_name,
                "profile_picture_url": u.profile_picture_url,
                "friend_request_id": fr_id_by_name[u.username],
            }
            for u in users
        ]
    )
