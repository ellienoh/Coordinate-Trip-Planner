"""Profile routes: view and edit the logged-in user's profile."""

import time
from urllib.parse import urlparse

from flask import Blueprint, g, jsonify, request, session
from sqlalchemy import delete, or_, select, update
from werkzeug.security import check_password_hash

from auth_utils import login_required
from extensions import db
from models import (
    FriendRequest,
    Organization,
    ProfilePicture,
    Trip,
    TripInvitation,
    TripParticipant,
)
from models.organization import member_association_table
from routes.auth import user_to_dict
from routes.chat import refresh_all_dms_for
from utils.notifications import NOTIF_PREFERENCE_OPTIONS
from utils.privacy import DM_OPTIONS, FRIENDS_LIST_VISIBILITY_OPTIONS

profile_bp = Blueprint("profile", __name__, url_prefix="/api/profile")

MAX_DISPLAY_NAME_LENGTH = 50
MAX_BIOGRAPHY_LENGTH = 1000
MAX_PICTURE_URL_LENGTH = 500
MAX_PICTURE_BYTES = 10 * 1024 * 1024  # 10 MB upload limit


def _detect_image_type(data):
    """Return the image MIME type from the file's first bytes, or None.

    The browser-supplied filename and content type are not trusted.
    SVG is deliberately not allowed because it can contain scripts.
    """
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


@profile_bp.get("")
@login_required
def get_profile():
    """Return the logged-in user's profile."""
    return jsonify(user_to_dict(g.current_user)), 200


@profile_bp.patch("")
@login_required
def update_profile():
    """Update the display name and/or biography of the logged-in user."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}

    user = g.current_user
    changed = False

    if "display_name" in data:
        raw = data["display_name"]
        display_name = raw.strip() if isinstance(raw, str) else ""
        if not 1 <= len(display_name) <= MAX_DISPLAY_NAME_LENGTH:
            return (
                jsonify(
                    error=f"Display name must be 1-{MAX_DISPLAY_NAME_LENGTH} "
                    "characters."
                ),
                400,
            )
        user.display_name = display_name
        changed = True

    if "biography" in data:
        raw = data["biography"]
        if raw is None:
            biography = None
        elif isinstance(raw, str):
            biography = raw.strip() or None
        else:
            return jsonify(error="Biography must be text."), 400
        if biography is not None and len(biography) > MAX_BIOGRAPHY_LENGTH:
            return (
                jsonify(
                    error=f"Biography must be at most {MAX_BIOGRAPHY_LENGTH} "
                    "characters."
                ),
                400,
            )
        user.biography = biography
        changed = True

    if "profile_picture_url" in data:
        raw = data["profile_picture_url"]
        url = raw.strip() if isinstance(raw, str) else ""
        if url and (
            len(url) > MAX_PICTURE_URL_LENGTH
            or urlparse(url).scheme not in ("http", "https")
        ):
            return jsonify(error="Profile picture must be a valid http(s) URL."), 400
        user.profile_picture_url = url or None
        changed = True

    if "is_public" in data:
        if not isinstance(data["is_public"], bool):
            return jsonify(error="is_public must be true or false."), 400
        user.is_public = data["is_public"]
        changed = True

    if "dm_privacy" in data:
        if data["dm_privacy"] not in DM_OPTIONS:
            return (
                jsonify(error="dm_privacy must be one of: " + ", ".join(DM_OPTIONS)),
                400,
            )
        dm_privacy_changed = user.dm_privacy != data["dm_privacy"]
        user.dm_privacy = data["dm_privacy"]
        changed = True
        if not changed:
            return jsonify(error="Nothing to update."), 400

        db.session.commit()
        if dm_privacy_changed:
            refresh_all_dms_for(user)
        return jsonify(user_to_dict(user)), 200

    if "friends_list_visibility" in data:
        if data["friends_list_visibility"] not in FRIENDS_LIST_VISIBILITY_OPTIONS:
            return (
                jsonify(
                    error="friends_list_visibility must be one of: "
                    + ", ".join(FRIENDS_LIST_VISIBILITY_OPTIONS)
                ),
                400,
            )
        user.friends_list_visibility = data["friends_list_visibility"]
        changed = True

    if "notif_preference" in data:
        if data["notif_preference"] not in NOTIF_PREFERENCE_OPTIONS:
            return (
                jsonify(
                    error="notif_preference must be one of: "
                    + ", ".join(NOTIF_PREFERENCE_OPTIONS)
                ),
                400,
            )
        user.notif_preference = data["notif_preference"]
        changed = True

    if not changed:
        return jsonify(error="Nothing to update."), 400

    db.session.commit()
    return jsonify(user_to_dict(user)), 200


@profile_bp.delete("")
@login_required
def delete_account():
    """Permanently delete the logged-in user and all of their data."""
    data = request.get_json(silent=True)
    password = data.get("password") if isinstance(data, dict) else None
    user = g.current_user

    if not isinstance(password, str) or not check_password_hash(
        user.pswd_hash, password
    ):
        return jsonify(error="Incorrect password."), 403

    username = user.username

    # Organizations the user belongs to (not owns) now have one less member
    db.session.execute(
        update(Organization)
        .where(
            Organization.id.in_(
                select(member_association_table.c.organization_id).where(
                    member_association_table.c.user_id == user.id,
                    member_association_table.c.role != "owner",
                )
            )
        )
        .values(member_count=Organization.member_count - 1)
    )

    # Rows on OTHER people's trips that point at this user by username text
    db.session.execute(
        delete(TripParticipant).where(TripParticipant.user_id == user.id)
    )
    db.session.execute(
        delete(TripInvitation).where(TripInvitation.invitee_id == user.id)
    )
    db.session.execute(
        delete(FriendRequest).where(
            or_(
                FriendRequest.requester_username == username,
                FriendRequest.requestee_username == username,
            )
        )
    )

    # Rows on this user's OWN trips (the trips are deleted by the cascade below)
    own_trip_ids = select(Trip.id).where(Trip.owner_id == user.id)
    db.session.execute(
        delete(TripParticipant).where(TripParticipant.trip_id.in_(own_trip_ids))
    )
    db.session.execute(
        delete(TripInvitation).where(TripInvitation.trip_id.in_(own_trip_ids))
    )

    db.session.delete(user)  # cascades: trips, activities, wishlist, orgs
    db.session.commit()
    session.clear()
    return jsonify(message="Your account has been deleted."), 200


@profile_bp.put("/picture")
@login_required
def upload_picture():
    """Save an uploaded profile picture (PNG, JPEG, GIF or WebP, max 10 MB)."""
    file = request.files.get("picture")
    if file is None:
        return jsonify(error="No picture was uploaded."), 400

    data = file.read(MAX_PICTURE_BYTES + 1)
    if not data:
        return jsonify(error="The uploaded file is empty."), 400
    if len(data) > MAX_PICTURE_BYTES:
        return jsonify(error="Picture must be 10 MB or smaller."), 413

    content_type = _detect_image_type(data)
    if content_type is None:
        return jsonify(error="Picture must be a PNG, JPEG, GIF or WebP image."), 400

    user = g.current_user
    picture = db.session.get(ProfilePicture, user.id)
    if picture is None:
        picture = ProfilePicture(user_id=user.id, content_type=content_type, data=data)
        db.session.add(picture)
    else:
        picture.content_type = content_type
        picture.data = data

    # ?v= changes on every upload so browsers don't show the old picture
    user.profile_picture_url = (
        f"/api/users/{user.username}/picture?v={int(time.time())}"
    )
    db.session.commit()
    return jsonify(user_to_dict(user)), 200


@profile_bp.delete("/picture")
@login_required
def delete_picture():
    """Remove the logged-in user's profile picture."""
    user = g.current_user
    picture = db.session.get(ProfilePicture, user.id)
    if picture is not None:
        db.session.delete(picture)
    user.profile_picture_url = None
    db.session.commit()
    return jsonify(user_to_dict(user)), 200
