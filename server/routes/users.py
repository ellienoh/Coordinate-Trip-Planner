"""User routes: search for users and view another user's profile."""

from flask import Blueprint, Response, g, jsonify, request
from sqlalchemy import case, select

from auth_utils import login_required
from extensions import db
from models import ProfilePicture, User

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
