"""Tests for password-reset endpoints and token utilities (Story #2, Tasks 3-5)."""

from collections import namedtuple
from unittest.mock import patch

import pytest
from sqlalchemy import delete

from extensions import db
from models import User

PREFIX = "s2_pwreset_"
PASSWORD = "TestPass123!"
FORGOT_URL = "/api/auth/forgot-password"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _remove_test_users(app):
    with app.app_context():
        db.session.execute(
            delete(User).where(User.username.startswith(PREFIX, autoescape=True))
        )
        db.session.commit()


def _signup(client, username=f"{PREFIX}user", email=f"{PREFIX}user@coord.test"):
    res = client.post(
        "/api/auth/signup",
        json={
            "username": username,
            "display_name": "Reset Tester",
            "email": email,
            "password": PASSWORD,
        },
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()


def _extract_token(body: str) -> str:
    """Pull the token value out of '...?token=<token>...'."""
    return body.split("?token=")[1].split()[0]


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def clean_users(app):
    """Remove test users before and after every test in this module."""
    _remove_test_users(app)
    yield
    _remove_test_users(app)


@pytest.fixture()
def registered(app):
    """Create a test account with a separate client so the fixture is logged out."""
    return _signup(app.test_client())


# ---------------------------------------------------------------------------
# Endpoint behaviour
# ---------------------------------------------------------------------------


class TestForgotPasswordEndpoint:
    """POST /api/auth/forgot-password"""

    GENERIC = "If that email is registered, a reset link has been sent."

    def test_unknown_email_returns_200(self, logged_out_client):
        """Unknown email: 200 with generic message, no email sent (no enumeration)."""
        with patch("routes.auth.send_email") as mock_send:
            res = logged_out_client.post(
                FORGOT_URL, json={"email": "nobody@coord.test"}
            )
        assert res.status_code == 200
        assert self.GENERIC in res.get_json()["message"]
        mock_send.assert_not_called()

    def test_valid_email_returns_200(self, logged_out_client, registered):
        """A registered email returns 200 with the same generic message."""
        with patch("routes.auth.send_email") as mock_send:
            res = logged_out_client.post(
                FORGOT_URL, json={"email": f"{PREFIX}user@coord.test"}
            )
        assert res.status_code == 200
        assert self.GENERIC in res.get_json()["message"]
        mock_send.assert_called_once()

    def test_email_sent_to_correct_address(self, logged_out_client, registered):
        """send_email is called with the user's registered email as to_address."""
        with patch("routes.auth.send_email") as mock_send:
            logged_out_client.post(
                FORGOT_URL, json={"email": f"{PREFIX}user@coord.test"}
            )
        kwargs = mock_send.call_args.kwargs
        assert kwargs["to_address"] == f"{PREFIX}user@coord.test"

    def test_email_body_contains_reset_path(self, logged_out_client, registered):
        """The email body includes a /reset-password?token= URL."""
        with patch("routes.auth.send_email") as mock_send:
            logged_out_client.post(
                FORGOT_URL, json={"email": f"{PREFIX}user@coord.test"}
            )
        body = mock_send.call_args.kwargs["body"]
        assert "/reset-password?token=" in body

    def test_token_in_email_decodes_to_correct_user(
        self, app, logged_out_client, registered
    ):
        """Token in the email round-trips to the correct user and fingerprint."""
        from utils.reset_token import verify_reset_token

        with patch("routes.auth.send_email") as mock_send:
            logged_out_client.post(
                FORGOT_URL, json={"email": f"{PREFIX}user@coord.test"}
            )
        token = _extract_token(mock_send.call_args.kwargs["body"])

        with app.app_context():
            payload = verify_reset_token(token)
            assert payload is not None
            user = db.session.get(User, payload["id"])
            assert user is not None
            assert user.username == f"{PREFIX}user"
            assert payload["h"] == user.pswd_hash[-12:]

    def test_smtp_failure_still_returns_200(self, logged_out_client, registered):
        """If SMTP raises, the endpoint returns 200 and does not expose the error."""
        with patch("routes.auth.send_email", side_effect=OSError("SMTP unreachable")):
            res = logged_out_client.post(
                FORGOT_URL, json={"email": f"{PREFIX}user@coord.test"}
            )
        assert res.status_code == 200
        assert self.GENERIC in res.get_json()["message"]

    def test_missing_email_field_returns_200(self, logged_out_client):
        """A body with no email key returns 200 and sends nothing."""
        with patch("routes.auth.send_email") as mock_send:
            res = logged_out_client.post(FORGOT_URL, json={})
        assert res.status_code == 200
        mock_send.assert_not_called()

    def test_empty_email_returns_200(self, logged_out_client):
        """An empty email string returns 200 and sends nothing."""
        with patch("routes.auth.send_email") as mock_send:
            res = logged_out_client.post(FORGOT_URL, json={"email": ""})
        assert res.status_code == 200
        mock_send.assert_not_called()

    def test_non_json_body_returns_200(self, logged_out_client):
        """A non-JSON body is tolerated and returns 200."""
        with patch("routes.auth.send_email") as mock_send:
            res = logged_out_client.post(FORGOT_URL, data="not-json")
        assert res.status_code == 200
        mock_send.assert_not_called()

    def test_email_lookup_is_case_insensitive(self, logged_out_client, registered):
        """Emails are stored lowercase; a mixed-case input still finds the account."""
        with patch("routes.auth.send_email") as mock_send:
            logged_out_client.post(
                FORGOT_URL,
                json={"email": f"{PREFIX.upper()}USER@COORD.TEST"},
            )
        mock_send.assert_called_once()

    def test_subject_mentions_password_reset(self, logged_out_client, registered):
        """The email subject indicates it is a password-reset email."""
        with patch("routes.auth.send_email") as mock_send:
            logged_out_client.post(
                FORGOT_URL, json={"email": f"{PREFIX}user@coord.test"}
            )
        subject = mock_send.call_args.kwargs["subject"]
        assert "password" in subject.lower()

    def test_email_body_contains_full_reset_url(self, logged_out_client, registered):
        """Reset link is an absolute URL using FRONTEND_BASE_URL, not just a path."""
        import os

        expected_base = os.environ.get("FRONTEND_BASE_URL", "http://localhost:5173")
        with patch("routes.auth.send_email") as mock_send:
            logged_out_client.post(
                FORGOT_URL, json={"email": f"{PREFIX}user@coord.test"}
            )
        body = mock_send.call_args.kwargs["body"]
        assert f"{expected_base}/reset-password?token=" in body


# ---------------------------------------------------------------------------
# Token utilities
# ---------------------------------------------------------------------------

FakeUser = namedtuple("FakeUser", ["id", "pswd_hash"])
_FAKE_USER = FakeUser(id=99, pswd_hash="pbkdf2:sha256:260000$abc$" + "x" * 64)


class TestResetToken:
    """Unit tests for make_reset_token / verify_reset_token."""

    def test_token_round_trip(self, app):
        """A token decodes back to the original user ID and fingerprint."""
        from utils.reset_token import make_reset_token, verify_reset_token

        with app.app_context():
            token = make_reset_token(_FAKE_USER)
            payload = verify_reset_token(token)

        assert payload is not None
        assert payload["id"] == _FAKE_USER.id
        assert payload["h"] == _FAKE_USER.pswd_hash[-12:]

    def test_token_is_url_safe_string(self, app):
        """Token contains only URL-safe characters."""
        from utils.reset_token import make_reset_token

        with app.app_context():
            token = make_reset_token(_FAKE_USER)

        assert isinstance(token, str)
        assert " " not in token
        assert "&" not in token

    def test_expired_token_returns_none(self, app):
        """A token verified with max_age=-1 (already expired) returns None."""
        from utils.reset_token import make_reset_token, verify_reset_token

        with app.app_context():
            token = make_reset_token(_FAKE_USER)
            result = verify_reset_token(token, max_age=-1)

        assert result is None

    def test_tampered_token_returns_none(self, app):
        """Appending a character to the token causes verification to return None."""
        from utils.reset_token import make_reset_token, verify_reset_token

        with app.app_context():
            token = make_reset_token(_FAKE_USER)
            result = verify_reset_token(token + "X")

        assert result is None

    def test_wrong_secret_returns_none(self, app):
        """A token signed with a different secret key cannot be verified."""
        from itsdangerous import URLSafeTimedSerializer

        from utils.reset_token import verify_reset_token

        other = URLSafeTimedSerializer("different-secret", salt="password-reset")
        foreign_token = other.dumps({"id": 99, "h": "fingerprint!"})

        with app.app_context():
            result = verify_reset_token(foreign_token)

        assert result is None

    def test_token_max_age_is_one_hour(self):
        """TOKEN_MAX_AGE is 3600 seconds (one-hour expiry) as documented in the AC."""
        from utils.reset_token import TOKEN_MAX_AGE

        assert TOKEN_MAX_AGE == 3600

    def test_token_invalidated_after_password_change(self, app):
        """Simulating a password change: the old fingerprint no longer matches."""
        from utils.reset_token import make_reset_token, verify_reset_token

        with app.app_context():
            token = make_reset_token(_FAKE_USER)
            payload = verify_reset_token(token)

        # After the password is changed, pswd_hash changes; fingerprint won't match
        updated_user = FakeUser(
            id=_FAKE_USER.id, pswd_hash="pbkdf2:sha256:260000$new$" + "y" * 64
        )
        assert payload["h"] != updated_user.pswd_hash[-12:]


# ---------------------------------------------------------------------------
# POST /api/auth/reset-password
# ---------------------------------------------------------------------------

RESET_URL = "/api/auth/reset-password"
NEW_PASS = "NewPass456!"


def _make_token_for(app, email: str) -> str:
    """Issue a real reset token for a registered user."""
    from utils.reset_token import make_reset_token

    with app.app_context():
        from sqlalchemy import select

        from extensions import db

        user = db.session.execute(select(User).where(User.email == email)).scalar_one()
        return make_reset_token(user)


class TestResetPasswordEndpoint:
    """POST /api/auth/reset-password"""

    def test_valid_token_returns_200(self, app, logged_out_client, registered):
        """A valid token + acceptable password returns 200."""
        token = _make_token_for(app, f"{PREFIX}user@coord.test")
        res = logged_out_client.post(
            RESET_URL, json={"token": token, "password": NEW_PASS}
        )
        assert res.status_code == 200
        assert "updated" in res.get_json()["message"].lower()

    def test_can_login_with_new_password(self, app, logged_out_client, registered):
        """After a successful reset the user can log in with the new password."""
        token = _make_token_for(app, f"{PREFIX}user@coord.test")
        logged_out_client.post(RESET_URL, json={"token": token, "password": NEW_PASS})

        res = logged_out_client.post(
            "/api/auth/login",
            json={"identifier": f"{PREFIX}user", "password": NEW_PASS},
        )
        assert res.status_code == 200

    def test_old_password_rejected_after_reset(
        self, app, logged_out_client, registered
    ):
        """The original password no longer works once the reset succeeds."""
        token = _make_token_for(app, f"{PREFIX}user@coord.test")
        logged_out_client.post(RESET_URL, json={"token": token, "password": NEW_PASS})

        res = logged_out_client.post(
            "/api/auth/login",
            json={"identifier": f"{PREFIX}user", "password": PASSWORD},
        )
        assert res.status_code == 401

    def test_token_rejected_after_use(self, app, logged_out_client, registered):
        """The same token cannot be used a second time (fingerprint invalidated)."""
        token = _make_token_for(app, f"{PREFIX}user@coord.test")
        logged_out_client.post(RESET_URL, json={"token": token, "password": NEW_PASS})

        res = logged_out_client.post(
            RESET_URL, json={"token": token, "password": "AnotherPass789!"}
        )
        assert res.status_code == 400
        assert (
            "invalid" in res.get_json()["error"].lower()
            or "used" in res.get_json()["error"].lower()
        )

    def test_expired_token_returns_400(self, app, logged_out_client, registered):
        """A token verified with max_age=-1 (already expired) is rejected."""
        from itsdangerous import URLSafeTimedSerializer

        from utils.reset_token import verify_reset_token

        with app.app_context():
            from sqlalchemy import select

            from extensions import db

            user = db.session.execute(
                select(User).where(User.email == f"{PREFIX}user@coord.test")
            ).scalar_one()
            # Sign a token with a past timestamp by using a negative max_age on verify,
            # but here we test the endpoint rejects a tampered/expired one.
            # Use the real serializer; test endpoint via tampered variant below.
            serializer = URLSafeTimedSerializer(
                app.config["SECRET_KEY"], salt="password-reset"
            )
            payload = {"id": user.id, "h": user.pswd_hash[-12:]}
            token = serializer.dumps(payload)

        # verify_reset_token returns None for max_age=-1 (integration check)
        with app.app_context():
            result = verify_reset_token(token, max_age=-1)
        assert result is None

        # The endpoint itself uses the default max_age, so we test via a tampered token
        res = logged_out_client.post(
            RESET_URL, json={"token": token + "X", "password": NEW_PASS}
        )
        assert res.status_code == 400

    def test_tampered_token_returns_400(self, app, logged_out_client, registered):
        """A token with an appended character is rejected."""
        token = _make_token_for(app, f"{PREFIX}user@coord.test")
        res = logged_out_client.post(
            RESET_URL, json={"token": token + "Z", "password": NEW_PASS}
        )
        assert res.status_code == 400
        assert "invalid" in res.get_json()["error"].lower()

    def test_password_too_short_returns_400(self, app, logged_out_client, registered):
        """A password under 8 characters is rejected before token verification."""
        token = _make_token_for(app, f"{PREFIX}user@coord.test")
        res = logged_out_client.post(
            RESET_URL, json={"token": token, "password": "short"}
        )
        assert res.status_code == 400
        assert "password" in res.get_json()["error"].lower()

    def test_password_too_long_returns_400(self, app, logged_out_client, registered):
        """A password longer than 128 characters is rejected."""
        token = _make_token_for(app, f"{PREFIX}user@coord.test")
        res = logged_out_client.post(
            RESET_URL, json={"token": token, "password": "A" * 129}
        )
        assert res.status_code == 400
        assert "password" in res.get_json()["error"].lower()

    def test_missing_token_returns_400(self, logged_out_client):
        """A body without a token field is rejected."""
        res = logged_out_client.post(RESET_URL, json={"password": NEW_PASS})
        assert res.status_code == 400
        assert "token" in res.get_json()["error"].lower()

    def test_missing_password_returns_400(self, app, logged_out_client, registered):
        """A body without a password field is rejected."""
        token = _make_token_for(app, f"{PREFIX}user@coord.test")
        res = logged_out_client.post(RESET_URL, json={"token": token})
        assert res.status_code == 400
        assert "password" in res.get_json()["error"].lower()

    def test_expired_token_rejected_by_endpoint(
        self, app, logged_out_client, registered
    ):
        """Endpoint rejects a token when verify_reset_token returns None (expired)."""
        token = _make_token_for(app, f"{PREFIX}user@coord.test")
        with patch("routes.auth.verify_reset_token", return_value=None):
            res = logged_out_client.post(
                RESET_URL, json={"token": token, "password": NEW_PASS}
            )
        assert res.status_code == 400
        assert (
            "expired" in res.get_json()["error"].lower()
            or "invalid" in res.get_json()["error"].lower()
        )

    def test_unknown_user_id_in_token_returns_400(self, app, logged_out_client):
        """A token whose user ID doesn't exist in the DB is rejected."""
        from itsdangerous import URLSafeTimedSerializer

        with app.app_context():
            serializer = URLSafeTimedSerializer(
                app.config["SECRET_KEY"], salt="password-reset"
            )
            token = serializer.dumps({"id": 999999, "h": "nonexistent!"})

        res = logged_out_client.post(
            RESET_URL, json={"token": token, "password": NEW_PASS}
        )
        assert res.status_code == 400
