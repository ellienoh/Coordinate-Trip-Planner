"""Helpers for routes that require a logged-in user."""

from functools import wraps

from flask import current_app, g, jsonify, session
from werkzeug.security import generate_password_hash

from extensions import db
from models import Organization, User


def login_required(view):
    """Reject the request with 401 unless a valid user is logged in.

    On success the user is available as ``g.current_user``.
    """

    @wraps(view)
    def wrapped(*args, **kwargs):
        """Check the session, then call the wrapped view."""
        user_id = session.get("user_id")
        user = db.session.get(User, user_id) if user_id is not None else None
        if user is None:
            session.clear()
            return jsonify(error="Authentication required"), 401
        g.current_user = user
        return view(*args, **kwargs)

    return wrapped


def hash_password(password):
    method = current_app.config.get("PASSWORD_HASH_METHOD", "scrypt")
    return generate_password_hash(password, method=method)


def membership_required(view):
    """Reject the request with 403 unless the user is a member of the organization."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        """Check the session, then call the wrapped view."""
        user_id = session.get("user_id")
        user = db.session.get(User, user_id) if user_id is not None else None
        # extra check for user existence
        if user is None:
            session.clear()
            return jsonify(error="Authentication required"), 401
        g.current_user = user
        org_id = kwargs.get("org_id")
        organization = db.session.get(Organization, org_id)
        if organization is None:
            return jsonify(error="Organization not found"), 404
        if g.current_user not in organization.all_members:
            return jsonify(error="Only members have permission"), 403
        return view(*args, **kwargs)

    return wrapped


def owner_required(view):
    """Reject the request with 403 unless the user is the owner of the organization."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        """Check the session, then call the wrapped view."""
        user_id = session.get("user_id")
        user = db.session.get(User, user_id) if user_id is not None else None
        # extra check for user existence
        if user is None:
            session.clear()
            return jsonify(error="Authentication required"), 401
        g.current_user = user
        org_id = kwargs.get("org_id")
        organization = db.session.get(Organization, org_id)
        if organization is None:
            return jsonify(error="Organization not found"), 404
        if g.current_user.id != organization.owner_id:
            return jsonify(error="Only the owner has permission"), 403
        return view(*args, **kwargs)

    return wrapped


def organizer_required(view):
    """Reject the request with 403 unless the user is an organizer."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        """Check the session, then call the wrapped view."""
        user_id = session.get("user_id")
        user = db.session.get(User, user_id) if user_id is not None else None
        # extra check for user existence
        if user is None:
            session.clear()
            return jsonify(error="Authentication required"), 401
        g.current_user = user
        org_id = kwargs.get("org_id")
        organization = db.session.get(Organization, org_id)
        if organization is None:
            return jsonify(error="Organization not found"), 404
        if (
            g.current_user not in organization.organizers
            and g.current_user.id != organization.owner_id
        ):
            return jsonify(error="Only organizers or owner have permission"), 403
        return view(*args, **kwargs)

    return wrapped
