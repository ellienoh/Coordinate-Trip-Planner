"""Tests for signup, login, logout, and the current-user endpoint."""

import pytest
from sqlalchemy import delete, func, select
from werkzeug.security import check_password_hash

from extensions import db as _db
from models import User

PREFIX = "auth_test_"
PASSWORD = "TestPass123!"


def _remove_test_users(app):
    """Delete every throwaway user created by this module."""
    with app.app_context():
        _db.session.execute(
            delete(User).where(User.username.startswith(PREFIX, autoescape=True))
        )
        _db.session.commit()


def _count_test_users(app):
    """Return how many throwaway users currently exist."""
    with app.app_context():
        return _db.session.execute(
            select(func.count())
            .select_from(User)
            .where(User.username.startswith(PREFIX, autoescape=True))
        ).scalar_one()


def _payload(**overrides):
    """Return a valid signup body, with any fields replaced by overrides."""
    body = {
        "username": f"{PREFIX}user",
        "display_name": "Auth Tester",
        "email": f"{PREFIX}user@coord.test",
        "password": PASSWORD,
    }
    body.update(overrides)
    return body


def _signup(client, **overrides):
    """POST a signup request and return the response."""
    return client.post("/api/auth/signup", json=_payload(**overrides))


def _login(client, identifier, password=PASSWORD):
    """POST a login request and return the response."""
    return client.post(
        "/api/auth/login", json={"identifier": identifier, "password": password}
    )


@pytest.fixture(autouse=True)
def clean_users(app):
    """Remove throwaway users before and after every test."""
    _remove_test_users(app)
    yield
    _remove_test_users(app)


@pytest.fixture()
def registered(app):
    """Create an account with a separate client, so test clients start logged out."""
    res = _signup(app.test_client())
    assert res.status_code == 201, res.get_json()
    return res.get_json()


class TestSignup:
    """Creating accounts."""

    def test_signup_creates_user(self, app, logged_out_client):
        """Signup returns the new user and stores a hashed password."""
        res = _signup(logged_out_client)
        assert res.status_code == 201
        data = res.get_json()
        assert data["username"] == f"{PREFIX}user"
        assert data["display_name"] == "Auth Tester"
        assert data["email"] == f"{PREFIX}user@coord.test"
        assert data["is_public"] is True
        assert data["biography"] is None
        assert "password" not in data
        assert "pswd_hash" not in data

        with app.app_context():
            user = _db.session.execute(
                select(User).where(User.username == f"{PREFIX}user")
            ).scalar_one()
            assert user.pswd_hash != PASSWORD
            assert check_password_hash(user.pswd_hash, PASSWORD)

    def test_signup_normalizes_username_and_email(self, logged_out_client):
        """Spaces are trimmed and the username and email are lowercased."""
        res = _signup(
            logged_out_client,
            username=f"  {PREFIX.upper()}Mixed ",
            email=f" {PREFIX.upper()}Mixed@COORD.test ",
            display_name="  Mixed Case  ",
        )
        assert res.status_code == 201
        data = res.get_json()
        assert data["username"] == f"{PREFIX}mixed"
        assert data["email"] == f"{PREFIX}mixed@coord.test"
        assert data["display_name"] == "Mixed Case"

    def test_signup_logs_the_user_in(self, logged_out_client):
        """After signup the same client is logged in."""
        _signup(logged_out_client)
        res = logged_out_client.get("/api/auth/me")
        assert res.status_code == 200
        assert res.get_json()["username"] == f"{PREFIX}user"

    def test_duplicate_username_is_rejected(self, app, registered):
        """A second account can't reuse a username, whatever its case."""
        res = _signup(
            app.test_client(),
            username=f"{PREFIX.upper()}USER",
            email=f"{PREFIX}other@coord.test",
        )
        assert res.status_code == 409
        assert "username" in res.get_json()["error"].lower()

    def test_duplicate_email_is_rejected(self, app, registered):
        """A second account can't reuse an email, whatever its case."""
        res = _signup(
            app.test_client(),
            username=f"{PREFIX}other",
            email=f"{PREFIX.upper()}USER@COORD.TEST",
        )
        assert res.status_code == 409
        assert "email" in res.get_json()["error"].lower()

    @pytest.mark.parametrize(
        "username",
        ["", "ab", "has space", "bad-name", "bad@name", "x" * 51],
    )
    def test_invalid_username(self, app, logged_out_client, username):
        """Usernames must be 3-50 letters, numbers, or underscores."""
        res = _signup(logged_out_client, username=username)
        assert res.status_code == 400
        assert _count_test_users(app) == 0

    @pytest.mark.parametrize("display_name", ["", "   ", "x" * 51, None, 123])
    def test_invalid_display_name(self, logged_out_client, display_name):
        """Display names must be 1-50 characters of text."""
        res = _signup(logged_out_client, display_name=display_name)
        assert res.status_code == 400

    @pytest.mark.parametrize(
        "email", ["", "no-at-sign", "a@b", "a b@c.com", "@c.com", None, 123]
    )
    def test_invalid_email(self, logged_out_client, email):
        """Emails must look like name@domain.tld."""
        res = _signup(logged_out_client, email=email)
        assert res.status_code == 400

    @pytest.mark.parametrize("password", ["", "short1", "x" * 129, None, 12345678])
    def test_invalid_password(self, logged_out_client, password):
        """Passwords must be 8-128 characters of text."""
        res = _signup(logged_out_client, password=password)
        assert res.status_code == 400

    def test_non_json_body_is_rejected(self, app, logged_out_client):
        """A request that isn't JSON creates nothing."""
        res = logged_out_client.post("/api/auth/signup", data="not json")
        assert res.status_code == 400
        assert _count_test_users(app) == 0

    def test_maximum_lengths_are_accepted(self, logged_out_client):
        """The longest allowed username, display name, and password are accepted."""
        res = _signup(
            logged_out_client,
            username=PREFIX + "x" * (50 - len(PREFIX)),
            display_name="d" * 50,
            password="p" * 128,
        )
        assert res.status_code == 201

    def test_minimum_password_length_is_accepted(self, logged_out_client):
        """An 8-character password is accepted."""
        assert _signup(logged_out_client, password="12345678").status_code == 201


class TestLogin:
    """Logging in with a username or email."""

    def test_login_with_username(self, logged_out_client, registered):
        """Logging in by username returns the user and starts a session."""
        res = _login(logged_out_client, f"{PREFIX}user")
        assert res.status_code == 200
        assert res.get_json()["id"] == registered["id"]
        assert "pswd_hash" not in res.get_json()
        assert logged_out_client.get("/api/auth/me").status_code == 200

    def test_login_with_email(self, logged_out_client, registered):
        """Logging in by email works too."""
        res = _login(logged_out_client, f"{PREFIX}user@coord.test")
        assert res.status_code == 200
        assert res.get_json()["id"] == registered["id"]

    @pytest.mark.parametrize(
        "identifier",
        [
            f"{PREFIX.upper()}USER",
            f"{PREFIX.upper()}USER@COORD.TEST",
            f"  {PREFIX}user  ",
        ],
    )
    def test_identifier_ignores_case_and_spaces(
        self, logged_out_client, registered, identifier
    ):
        """The username or email can be typed in any case, with extra spaces."""
        assert _login(logged_out_client, identifier).status_code == 200

    def test_wrong_password(self, logged_out_client, registered):
        """A wrong password returns 401 and doesn't log the client in."""
        res = _login(logged_out_client, f"{PREFIX}user", "WrongPass123!")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Invalid login or password."
        assert logged_out_client.get("/api/auth/me").status_code == 401

    def test_password_is_case_sensitive(self, logged_out_client, registered):
        """Passwords must match exactly, including case."""
        res = _login(logged_out_client, f"{PREFIX}user", PASSWORD.lower())
        assert res.status_code == 401

    def test_unknown_user_gets_the_same_error(self, logged_out_client, registered):
        """Unknown accounts and wrong passwords give identical errors."""
        wrong_password = _login(logged_out_client, f"{PREFIX}user", "WrongPass123!")
        unknown_username = _login(logged_out_client, f"{PREFIX}nobody")
        unknown_email = _login(logged_out_client, f"{PREFIX}nobody@coord.test")
        assert unknown_username.status_code == 401
        assert unknown_email.status_code == 401
        assert (
            unknown_username.get_json()
            == unknown_email.get_json()
            == wrong_password.get_json()
        )

    @pytest.mark.parametrize(
        "body",
        [
            {},
            {"identifier": f"{PREFIX}user"},
            {"password": PASSWORD},
            {"identifier": "", "password": ""},
            {"identifier": f"{PREFIX}user", "password": 12345678},
            {"identifier": 123, "password": PASSWORD},
        ],
    )
    def test_missing_or_invalid_fields(self, logged_out_client, registered, body):
        """Missing or non-text fields return 400."""
        res = logged_out_client.post("/api/auth/login", json=body)
        assert res.status_code == 400

    def test_login_switches_accounts(self, app, logged_out_client, registered):
        """Logging in as someone else replaces the current session."""
        other = _signup(
            app.test_client(),
            username=f"{PREFIX}second",
            email=f"{PREFIX}second@coord.test",
        )
        assert other.status_code == 201

        _login(logged_out_client, f"{PREFIX}user")
        _login(logged_out_client, f"{PREFIX}second")
        me = logged_out_client.get("/api/auth/me").get_json()
        assert me["username"] == f"{PREFIX}second"


class TestLogout:
    """Ending a session."""

    def test_logout_ends_the_session(self, logged_out_client, registered):
        """After logout, /me and protected routes return 401."""
        _login(logged_out_client, f"{PREFIX}user")
        assert logged_out_client.get("/api/auth/me").status_code == 200

        res = logged_out_client.post("/api/auth/logout")
        assert res.status_code == 200
        assert res.get_json() == {"message": "Logged out."}
        assert logged_out_client.get("/api/auth/me").status_code == 401
        assert logged_out_client.get("/api/profile").status_code == 401

    def test_logout_when_logged_out(self, logged_out_client):
        """Logging out without a session is harmless."""
        assert logged_out_client.post("/api/auth/logout").status_code == 200


class TestMe:
    """The current-user endpoint."""

    def test_me_requires_login(self, logged_out_client):
        """Nobody logged in returns 401."""
        res = logged_out_client.get("/api/auth/me")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Not logged in."

    def test_me_returns_the_current_user(self, logged_out_client, registered):
        """A logged-in client gets its own profile, without the password hash."""
        _login(logged_out_client, f"{PREFIX}user")
        data = logged_out_client.get("/api/auth/me").get_json()
        assert data == registered
        assert "pswd_hash" not in data

    def test_me_after_account_is_removed(self, app, logged_out_client, registered):
        """A session for a deleted account stops working."""
        _login(logged_out_client, f"{PREFIX}user")
        _remove_test_users(app)
        assert logged_out_client.get("/api/auth/me").status_code == 401
        assert logged_out_client.get("/api/auth/me").status_code == 401


def test_signup_integrity_error_rolls_back(app, logged_out_client, monkeypatch):
    """A database uniqueness race returns the documented conflict response."""
    from sqlalchemy.exc import IntegrityError

    def fail_commit():
        raise IntegrityError("insert", {}, Exception("duplicate"))

    with monkeypatch.context() as patch:
        patch.setattr("extensions.db.session.commit", fail_commit)
        response = logged_out_client.post(
            "/api/auth/signup",
            json={
                "username": "race_user",
                "display_name": "Race User",
                "email": "race@example.com",
                "password": "TestPass123!",
            },
        )

    assert response.status_code == 409
