"""Tests for the profile endpoints."""

import pytest
from sqlalchemy import delete

from extensions import db as _db
from models import User

USERNAME = "profile_tester"


def _remove_user(app):
    """Delete the throwaway test user if it exists."""
    with app.app_context():
        _db.session.execute(delete(User).where(User.username == USERNAME))
        _db.session.commit()


@pytest.fixture()
def logged_in_client(app, logged_out_client):
    """Sign up a throwaway user. Signup also logs the client in."""
    _remove_user(app)
    res = logged_out_client.post(
        "/api/auth/signup",
        json={
            "username": USERNAME,
            "display_name": "Profile Tester",
            "email": "profile_tester@coord.test",
            "password": "TestPass123!",
        },
    )
    assert res.status_code == 201, res.get_json()
    yield logged_out_client
    _remove_user(app)


def test_profile_requires_login(logged_out_client):
    """Both profile routes return 401 when nobody is logged in."""
    assert logged_out_client.get("/api/profile").status_code == 401
    assert (
        logged_out_client.patch("/api/profile", json={"biography": "hi"}).status_code
        == 401
    )


def test_get_profile(logged_in_client):
    """GET returns the logged-in user's profile without a password hash."""
    res = logged_in_client.get("/api/profile")
    assert res.status_code == 200
    data = res.get_json()
    assert data["username"] == USERNAME
    assert data["display_name"] == "Profile Tester"
    assert data["biography"] is None
    assert "pswd_hash" not in data


def test_update_display_name_and_biography(logged_in_client):
    """PATCH saves both fields, and a later GET returns them."""
    res = logged_in_client.patch(
        "/api/profile",
        json={"display_name": "  New Name  ", "biography": "I love trains."},
    )
    assert res.status_code == 200
    assert res.get_json()["display_name"] == "New Name"

    data = logged_in_client.get("/api/profile").get_json()
    assert data["display_name"] == "New Name"
    assert data["biography"] == "I love trains."


def test_blank_biography_clears_it(logged_in_client):
    """An empty biography is stored as no biography."""
    logged_in_client.patch("/api/profile", json={"biography": "hello"})
    res = logged_in_client.patch("/api/profile", json={"biography": "   "})
    assert res.status_code == 200
    assert res.get_json()["biography"] is None


def test_display_name_validation(logged_in_client):
    """Empty and overlong display names are rejected."""
    assert (
        logged_in_client.patch("/api/profile", json={"display_name": " "}).status_code
        == 400
    )
    assert (
        logged_in_client.patch(
            "/api/profile", json={"display_name": "x" * 51}
        ).status_code
        == 400
    )


def test_biography_validation(logged_in_client):
    """Overlong and non-text biographies are rejected, 1000 characters is fine."""
    assert (
        logged_in_client.patch(
            "/api/profile", json={"biography": "x" * 1001}
        ).status_code
        == 400
    )
    assert (
        logged_in_client.patch("/api/profile", json={"biography": 123}).status_code
        == 400
    )
    assert (
        logged_in_client.patch(
            "/api/profile", json={"biography": "x" * 1000}
        ).status_code
        == 200
    )


def test_empty_update_is_rejected(logged_in_client):
    """A PATCH with nothing to change returns 400."""
    assert logged_in_client.patch("/api/profile", json={}).status_code == 400


def test_other_fields_cannot_be_changed(logged_in_client):
    """Username and email in the body are ignored."""
    res = logged_in_client.patch(
        "/api/profile",
        json={"biography": "ok", "username": "hacker", "email": "x@y.com"},
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["username"] == USERNAME
    assert data["email"] == "profile_tester@coord.test"
