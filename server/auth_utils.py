"""Helpers for routes that require a logged-in user."""

from functools import wraps

from flask import g, jsonify, session

from extensions import db
from models import User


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
