"""Authentication routes: signup, login, logout, current user, and password reset."""

import os
import re

from flask import Blueprint, current_app, jsonify, request, session
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash

from auth_utils import hash_password
from extensions import db
from models import User
from utils.email_sender import send_email
from utils.reset_token import make_reset_token, verify_reset_token

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

USERNAME_PATTERN = re.compile(r"^[a-z0-9_]{3,50}$")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128


def _clean(value) -> str:
    """Return a stripped string, or an empty string for non-text values."""
    return value.strip() if isinstance(value, str) else ""


def user_to_dict(user: User) -> dict:
    """Return the public fields of a user. Never include the password hash."""
    return {
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name,
        "email": user.email,
        "biography": user.biography,
        "profile_picture_url": user.profile_picture_url,
        "is_public": user.is_public,
        "dm_privacy": user.dm_privacy,
        "friends_list_visibility": user.friends_list_visibility,
        "notif_preference": user.notif_preference,
    }


@auth_bp.post("/signup")
def signup():
    """Create a new user account."""
    data = request.get_json(silent=True) or {}
    username = _clean(data.get("username")).lower()
    display_name = _clean(data.get("display_name"))
    email = _clean(data.get("email")).lower()
    password = data.get("password")
    if not isinstance(password, str):
        password = ""

    if not USERNAME_PATTERN.match(username):
        return (
            jsonify(
                error="Username must be 3-50 characters: letters, numbers, "
                "and underscores only."
            ),
            400,
        )
    if not 1 <= len(display_name) <= 50:
        return jsonify(error="Display name must be 1-50 characters."), 400
    if len(email) > 255 or not EMAIL_PATTERN.match(email):
        return jsonify(error="Please enter a valid email address."), 400
    if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
        return (
            jsonify(
                error=f"Password must be {MIN_PASSWORD_LENGTH}-"
                f"{MAX_PASSWORD_LENGTH} characters."
            ),
            400,
        )

    if db.session.execute(select(User).where(User.username == username)).first():
        return jsonify(error="That username is already taken."), 409
    if db.session.execute(select(User).where(User.email == email)).first():
        return jsonify(error="An account with that email already exists."), 409

    user = User(
        username=username,
        display_name=display_name,
        email=email,
        pswd_hash=hash_password(password),
    )
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="That username or email is already in use."), 409

    # login the user in after signup
    session.clear()
    session["user_id"] = user.id
    return jsonify(user_to_dict(user)), 201


@auth_bp.post("/login")
def login():
    """Log a user in with a username or email plus password."""
    data = request.get_json(silent=True) or {}
    identifier = _clean(data.get("identifier")).lower()
    password = data.get("password")
    if not identifier or not isinstance(password, str) or not password:
        return jsonify(error="Please enter your username or email and password."), 400

    column = User.email if "@" in identifier else User.username
    user = db.session.execute(select(User).where(column == identifier)).scalar()

    if user is None or not check_password_hash(user.pswd_hash, password):
        return jsonify(error="Invalid login or password."), 401

    session.clear()
    session["user_id"] = user.id
    return jsonify(user_to_dict(user)), 200


@auth_bp.post("/logout")
def logout():
    """Log the current user out."""
    session.clear()
    return jsonify(message="Logged out."), 200


@auth_bp.get("/me")
def me():
    """Return the logged-in user, or 401 if nobody is logged in."""
    user_id = session.get("user_id")
    user = db.session.get(User, user_id) if user_id is not None else None
    if user is None:
        session.clear()
        return jsonify(error="Not logged in."), 401
    return jsonify(user_to_dict(user)), 200


_RESET_GENERIC = "If that email is registered, a reset link has been sent."


@auth_bp.post("/forgot-password")
def forgot_password():
    """Send a password-reset email if the address matches an account.

    Always returns the same response to prevent user enumeration.
    """
    data = request.get_json(silent=True) or {}
    email = _clean(data.get("email")).lower()

    if email:
        user = db.session.execute(select(User).where(User.email == email)).scalar()
        if user is not None:
            token = make_reset_token(user)
            frontend_base = os.environ.get("FRONTEND_BASE_URL", "http://localhost:5173")
            reset_link = f"{frontend_base}/reset-password?token={token}"
            body = (
                f"Hi {user.display_name},\n\n"
                "You requested a password reset"
                " for your Coordinate account.\n\n"
                "Click the link below to set a"
                " new password (valid for 1 hour):\n"
                f"{reset_link}\n\n"
                "If you did not request this,"
                " you can safely ignore this email.\n"
            )
            try:
                send_email(
                    to_address=user.email,
                    subject="Reset your Coordinate password",
                    body=body,
                )
            except Exception:
                current_app.logger.exception(
                    "Password-reset email could not be sent (user: %s)", user.username
                )

    return jsonify(message=_RESET_GENERIC), 200


@auth_bp.post("/reset-password")
def reset_password():
    """Apply a password reset using a signed token.

    Rejects invalid, expired, tampered, and previously-used tokens.
    """
    data = request.get_json(silent=True) or {}
    token = data.get("token") if isinstance(data, dict) else None
    password = data.get("password") if isinstance(data, dict) else None

    if not isinstance(token, str) or not token:
        return jsonify(error="Reset token is required."), 400
    if not isinstance(password, str):
        password = ""
    if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
        return (
            jsonify(
                error=f"Password must be {MIN_PASSWORD_LENGTH}-"
                f"{MAX_PASSWORD_LENGTH} characters."
            ),
            400,
        )

    payload = verify_reset_token(token)
    if payload is None:
        return jsonify(error="This reset link is invalid or has expired."), 400

    user = db.session.get(User, payload["id"])
    if user is None or payload["h"] != user.pswd_hash[-12:]:
        return jsonify(
            error="This reset link is invalid or has already been used."
        ), 400

    user.pswd_hash = hash_password(password)
    db.session.commit()
    return jsonify(message="Your password has been updated. You can now log in."), 200
