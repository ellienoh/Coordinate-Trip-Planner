"""Only TEMPORARY user auth for testing purposes until the actual authentication system is implemented."""

import os

from flask import session
from sqlalchemy import select

from extensions import db
from models import User


def get_temporary_user_id():
    """Return the logged-in user's id, or a dev user while auth is missing."""
    user_id = session.get("user_id")
    if user_id is not None:
        return user_id

    if os.environ.get("DEV_FAKE_USER") == "1":
        user = db.session.execute(
            select(User).where(User.username == "dev_user")
        ).scalar()
        if user is None:
            user = User(
                username="dev_user",
                display_name="Dev User",
                email="dev@example.com",
                pswd_hash="!",  # not a valid hash, so nobody can log in as this user
            )
            db.session.add(user)
            db.session.commit()
        return user.id

    return None