"""One-time, expiring password-reset tokens using itsdangerous.

Tokens are HMAC-signed with the app SECRET_KEY and a dedicated salt so they
cannot be confused with other signed values in the application.

The payload embeds a short fingerprint of the user's current password hash.
When the password is changed in Task 4, the fingerprint no longer matches and
any previously issued token is automatically invalidated — no DB table needed.
"""

from flask import current_app
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

TOKEN_MAX_AGE = 3600  # 1 hour


def _serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(
        current_app.config["SECRET_KEY"], salt="password-reset"
    )


def make_reset_token(user) -> str:
    """Return a signed, timestamped token for the given user."""
    return _serializer().dumps({"id": user.id, "h": user.pswd_hash[-12:]})


def verify_reset_token(token: str, max_age: int = TOKEN_MAX_AGE) -> dict | None:
    """Decode and verify a reset token.

    Returns the payload dict on success, or None if expired or tampered.
    """
    try:
        return _serializer().loads(token, max_age=max_age)
    except SignatureExpired:
        return None
    except BadSignature:
        return None
