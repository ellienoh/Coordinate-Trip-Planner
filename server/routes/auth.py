"""Authentication routes: signup, login, logout, and current user."""

import re

from flask import Blueprint, jsonify, request, session
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db
from models import User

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
        pswd_hash=generate_password_hash(password),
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
