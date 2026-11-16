"""User routes: search for users and view another user's profile."""

from datetime import date

from flask import Blueprint, Response, g, jsonify, request
from sqlalchemy import case, or_, select

from auth_utils import login_required
from extensions import db
from models import FriendRequest, ProfilePicture, Trip, User, WishlistItem
from utils.privacy import get_friend_usernames

users_bp = Blueprint("users", __name__, url_prefix="/api/users")

MAX_QUERY_LENGTH = 50
MAX_RESULTS = 20


def _search_result(user):
    """Return the small public summary shown in search results."""
    return {
        "username": user.username,
        "display_name": user.display_name,
        "profile_picture_url": user.profile_picture_url,
    }


def _wishlist_item_dict(item):
    return {"destination": item.destination, "created_at": item.created_at.isoformat()}


def _past_trip_dict(trip):
    return {
        "id": trip.id,
        "title": trip.title,
        "start_date": trip.start_date.isoformat(),
        "end_date": trip.end_date.isoformat(),
    }


@users_bp.get("/search")
@login_required
def search_users():
    """Find users whose username contains the query (case-insensitive)."""
    query = request.args.get("q", "")
    query = query.strip().lower().lstrip("@")

    # An empty search does no search at all
    if not query:
        return jsonify(users=[]), 200
    if len(query) > MAX_QUERY_LENGTH:
        return (
            jsonify(error=f"Search must be at most {MAX_QUERY_LENGTH} characters."),
            400,
        )

    # "_" and "%" are wildcards in LIKE, and "_" is a legal username character
    escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    rank = case(
        (User.username == query, 0),
        (User.username.like(f"{escaped}%", escape="\\"), 1),
        else_=2,
    )
    stmt = (
        select(User)
        .where(
            User.username.like(f"%{escaped}%", escape="\\"),
            User.id != g.current_user.id,
        )
        .order_by(rank, User.username)
        .limit(MAX_RESULTS)
    )
    users = db.session.execute(stmt).scalars().all()
    return jsonify(users=[_search_result(u) for u in users]), 200


@users_bp.get("/<string:username>")
@login_required
def get_user_profile(username):
    """Return another user's profile; private profiles hide their details."""
    user = db.session.execute(
        select(User).where(User.username == username.strip().lower())
    ).scalar()
    if user is None:
        return jsonify(error="User not found."), 404

    data = _search_result(user)
    data["id"] = user.id
    data["is_public"] = user.is_public
    data["biography"] = user.biography if user.is_public else None
    return jsonify(data), 200


@users_bp.get("/<string:username>/picture")
def get_user_picture(username):
    """Serve a user's uploaded profile picture.

    Public on purpose for the MVP: <img> tags on a different domain (the
    deployed frontend) cannot send the login cookie.
    """
    picture = db.session.execute(
        select(ProfilePicture)
        .join(User, User.id == ProfilePicture.user_id)
        .where(User.username == username.strip().lower())
    ).scalar()
    if picture is None:
        return jsonify(error="No profile picture."), 404

    response = Response(picture.data, mimetype=picture.content_type)
    response.headers["Cache-Control"] = "public, max-age=86400"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@users_bp.get("/<string:username>/wishlist")
@login_required
def get_user_wishlist(username):
    """Return another user's wish-list; private profiles return 403."""
    target = db.session.execute(
        select(User).where(User.username == username.strip().lower())
    ).scalar()
    if target is None:
        return jsonify(error="User not found."), 404

    is_self = g.current_user.id == target.id
    if not is_self and not target.is_public:
        return jsonify(error="This profile is private."), 403

    items = (
        db.session.execute(
            select(WishlistItem)
            .where(WishlistItem.user_id == target.id)
            .order_by(WishlistItem.created_at, WishlistItem.id)
        )
        .scalars()
        .all()
    )
    return jsonify(items=[_wishlist_item_dict(i) for i in items]), 200


@users_bp.get("/<string:username>/trips")
@login_required
def get_user_past_trips(username):
    """Return another user's past trips (end_date before today).

    Private profiles return 403.
    """
    target = db.session.execute(
        select(User).where(User.username == username.strip().lower())
    ).scalar()
    if target is None:
        return jsonify(error="User not found."), 404

    is_self = g.current_user.id == target.id
    if not is_self and not target.is_public:
        return jsonify(error="This profile is private."), 403

    trips = (
        db.session.execute(
            select(Trip)
            .where(Trip.owner_id == target.id, Trip.end_date < date.today())
            .order_by(Trip.end_date.desc())
        )
        .scalars()
        .all()
    )
    return jsonify(trips=[_past_trip_dict(t) for t in trips]), 200


@users_bp.get("/<string:username>/friends")
@login_required
def get_user_friends(username):
    """Return another user's friends list, enforcing friends_list_visibility."""
    target = db.session.execute(
        select(User).where(User.username == username.strip().lower())
    ).scalar()
    if target is None:
        return jsonify(error="User not found."), 404

    is_self = g.current_user.id == target.id
    if not is_self and not target.is_public:
        return jsonify(error="This profile is private."), 403
    if not is_self:
        visibility = target.friends_list_visibility
        if visibility == "nobody":
            return jsonify(error="This user's friends list is private."), 403
        if visibility == "friends":
            if g.current_user.username not in get_friend_usernames(target.username):
                return (
                    jsonify(
                        error="This user's friends list is only visible to friends."
                    ),
                    403,
                )

    rows = (
        db.session.execute(
            select(FriendRequest).where(
                FriendRequest.status == "accepted",
                or_(
                    FriendRequest.requester_username == target.username,
                    FriendRequest.requestee_username == target.username,
                ),
            )
        )
        .scalars()
        .all()
    )
    friend_names = [
        r.requestee_username
        if r.requester_username == target.username
        else r.requester_username
        for r in rows
    ]
    display_map = {}
    if friend_names:
        name_set = set(friend_names)
        users = (
            db.session.execute(select(User).where(User.username.in_(name_set)))
            .scalars()
            .all()
        )
        display_map = {u.username: u.display_name for u in users}

    return jsonify(
        friends=[
            {"username": n, "display_name": display_map.get(n)} for n in friend_names
        ]
    ), 200
