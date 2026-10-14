"""Profile routes: view and edit the logged-in user's profile."""

from urllib.parse import urlparse

from flask import Blueprint, g, jsonify, request

from auth_utils import login_required
from extensions import db
from routes.auth import user_to_dict

profile_bp = Blueprint("profile", __name__, url_prefix="/api/profile")

MAX_DISPLAY_NAME_LENGTH = 50
MAX_BIOGRAPHY_LENGTH = 1000
MAX_PICTURE_URL_LENGTH = 500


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

    if not changed:
        return jsonify(error="Nothing to update."), 400

    db.session.commit()
    return jsonify(user_to_dict(user)), 200
