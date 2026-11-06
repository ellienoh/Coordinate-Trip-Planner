"""Tests for the friends_list_visibility profile setting."""

import pytest
from sqlalchemy import delete

from extensions import db as _db
from models import User

USERNAME = "flv_tester"


def _remove_user(app):
    with app.app_context():
        _db.session.execute(delete(User).where(User.username == USERNAME))
        _db.session.commit()


@pytest.fixture()
def logged_in_client(app, logged_out_client):
    """Sign up a throwaway user and return their logged-in client."""
    _remove_user(app)
    res = logged_out_client.post(
        "/api/auth/signup",
        json={
            "username": USERNAME,
            "display_name": "FLV Tester",
            "email": "flv_tester@coord.test",
            "password": "TestPass123!",
        },
    )
    assert res.status_code == 201, res.get_json()
    yield logged_out_client
    _remove_user(app)


# ---------------------------------------------------------------------------
# Default value
# ---------------------------------------------------------------------------


def test_signup_response_includes_friends_list_visibility(app, logged_out_client):
    """The signup response includes friends_list_visibility defaulting to 'everyone'."""
    _remove_user(app)
    res = logged_out_client.post(
        "/api/auth/signup",
        json={
            "username": USERNAME,
            "display_name": "FLV Tester",
            "email": "flv_tester@coord.test",
            "password": "TestPass123!",
        },
    )
    assert res.status_code == 201
    data = res.get_json()
    assert data["friends_list_visibility"] == "everyone"
    _remove_user(app)


def test_get_profile_includes_friends_list_visibility(logged_in_client):
    """GET /api/profile returns friends_list_visibility."""
    data = logged_in_client.get("/api/profile").get_json()
    assert "friends_list_visibility" in data
    assert data["friends_list_visibility"] == "everyone"


# ---------------------------------------------------------------------------
# Valid updates
# ---------------------------------------------------------------------------


def test_update_to_friends(logged_in_client):
    """Updating friends_list_visibility to 'friends' is accepted and persisted."""
    res = logged_in_client.patch(
        "/api/profile", json={"friends_list_visibility": "friends"}
    )
    assert res.status_code == 200
    assert res.get_json()["friends_list_visibility"] == "friends"

    data = logged_in_client.get("/api/profile").get_json()
    assert data["friends_list_visibility"] == "friends"


def test_update_to_nobody(logged_in_client):
    """Updating friends_list_visibility to 'nobody' is accepted and persisted."""
    res = logged_in_client.patch(
        "/api/profile", json={"friends_list_visibility": "nobody"}
    )
    assert res.status_code == 200
    assert res.get_json()["friends_list_visibility"] == "nobody"

    data = logged_in_client.get("/api/profile").get_json()
    assert data["friends_list_visibility"] == "nobody"


def test_update_back_to_everyone(logged_in_client):
    """friends_list_visibility can be reset back to 'everyone'."""
    logged_in_client.patch("/api/profile", json={"friends_list_visibility": "nobody"})
    res = logged_in_client.patch(
        "/api/profile", json={"friends_list_visibility": "everyone"}
    )
    assert res.status_code == 200
    assert res.get_json()["friends_list_visibility"] == "everyone"


def test_update_friends_list_visibility_alone(logged_in_client):
    """A PATCH with only friends_list_visibility is a valid update."""
    res = logged_in_client.patch(
        "/api/profile", json={"friends_list_visibility": "friends"}
    )
    assert res.status_code == 200


# ---------------------------------------------------------------------------
# Invalid values
# ---------------------------------------------------------------------------


def test_invalid_value_rejected(logged_in_client):
    """An unrecognised friends_list_visibility value returns 400."""
    res = logged_in_client.patch(
        "/api/profile", json={"friends_list_visibility": "public"}
    )
    assert res.status_code == 400
    assert "friends_list_visibility" in res.get_json()["error"]


def test_non_string_value_rejected(logged_in_client):
    """A non-string friends_list_visibility value returns 400."""
    res = logged_in_client.patch("/api/profile", json={"friends_list_visibility": True})
    assert res.status_code == 400


def test_empty_string_rejected(logged_in_client):
    """An empty string is not a valid friends_list_visibility value."""
    res = logged_in_client.patch("/api/profile", json={"friends_list_visibility": ""})
    assert res.status_code == 400


# ---------------------------------------------------------------------------
# Independence from other settings
# ---------------------------------------------------------------------------


def test_friends_list_visibility_independent_of_is_public(logged_in_client):
    """friends_list_visibility and is_public are updated and stored independently."""
    logged_in_client.patch("/api/profile", json={"is_public": False})
    logged_in_client.patch("/api/profile", json={"friends_list_visibility": "friends"})

    data = logged_in_client.get("/api/profile").get_json()
    assert data["is_public"] is False
    assert data["friends_list_visibility"] == "friends"


def test_updating_other_fields_does_not_reset_friends_list_visibility(logged_in_client):
    """Patching display_name does not change friends_list_visibility."""
    logged_in_client.patch("/api/profile", json={"friends_list_visibility": "nobody"})
    logged_in_client.patch("/api/profile", json={"display_name": "New Name"})

    data = logged_in_client.get("/api/profile").get_json()
    assert data["friends_list_visibility"] == "nobody"
    assert data["display_name"] == "New Name"


# ---------------------------------------------------------------------------
# Private profile blocks friends list access
# ---------------------------------------------------------------------------


def test_private_profile_blocks_friends_list_for_other_user(
    logged_in_client, diff_client
):
    """GET /api/users/{username}/friends returns 403 when the profile is private."""
    logged_in_client.patch("/api/profile", json={"is_public": False})
    res = diff_client.get(f"/api/users/{USERNAME}/friends")
    assert res.status_code == 403
    assert "private" in res.get_json()["error"].lower()


def test_public_profile_allows_friends_list_access(logged_in_client, diff_client):
    """GET /api/users/{username}/friends returns 200 for a public profile."""
    logged_in_client.patch("/api/profile", json={"is_public": True})
    res = diff_client.get(f"/api/users/{USERNAME}/friends")
    assert res.status_code == 200
    assert "friends" in res.get_json()


def test_owner_can_view_own_friends_list_on_private_profile(logged_in_client):
    """Profile owner can always view their own friends list regardless of is_public."""
    logged_in_client.patch("/api/profile", json={"is_public": False})
    res = logged_in_client.get(f"/api/users/{USERNAME}/friends")
    assert res.status_code == 200
    assert "friends" in res.get_json()
