"""Tests for friend request endpoints."""

import pytest
from sqlalchemy import delete, select

from extensions import db as _db
from models import Notification, User
from models.friend_request import FriendRequest


def _delete_fr_user(username: str) -> None:
    """Delete a fr_ test user, clearing notifications first (no ondelete=CASCADE)."""
    user = _db.session.execute(select(User).where(User.username == username)).scalar()
    if user:
        _db.session.execute(delete(Notification).where(Notification.user_id == user.id))
    _db.session.execute(delete(User).where(User.username == username))
    _db.session.commit()


# ---------------------------------------------------------------------------
# Module-scoped users (created once for the whole module)
# ---------------------------------------------------------------------------


def _signup(client, username):
    res = client.post(
        "/api/auth/signup",
        json={
            "username": username,
            "display_name": username.title(),
            "email": f"{username}@friends.test",
            "password": "TestPass123!",
        },
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()


@pytest.fixture(scope="module")
def user_a(app):
    """User A — the primary actor for most tests."""
    with app.app_context():
        _delete_fr_user("fr_user_a")
    with app.test_client() as c:
        data = _signup(c, "fr_user_a")
    yield data
    with app.app_context():
        _delete_fr_user("fr_user_a")


@pytest.fixture(scope="module")
def user_b(app):
    """User B — the target for most tests."""
    with app.app_context():
        _delete_fr_user("fr_user_b")
    with app.test_client() as c:
        data = _signup(c, "fr_user_b")
    yield data
    with app.app_context():
        _delete_fr_user("fr_user_b")


@pytest.fixture(scope="module")
def user_c(app):
    """User C — used for multi-party tests."""
    with app.app_context():
        _delete_fr_user("fr_user_c")
    with app.test_client() as c:
        data = _signup(c, "fr_user_c")
    yield data
    with app.app_context():
        _delete_fr_user("fr_user_c")


# ---------------------------------------------------------------------------
# Per-test cleanup + helpers
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _clear_friend_requests(app):
    """Delete all FriendRequest and triggered Notification rows before each test."""
    with app.app_context():
        _db.session.execute(delete(FriendRequest))
        # Clear notifications for fr_ users so user teardown can delete them cleanly.
        user_ids = (
            _db.session.execute(select(User.id).where(User.username.like("fr_%")))
            .scalars()
            .all()
        )
        if user_ids:
            _db.session.execute(
                delete(Notification).where(Notification.user_id.in_(user_ids))
            )
        _db.session.commit()
    yield


def _login(client, username):
    res = client.post(
        "/api/auth/login",
        json={"identifier": username, "password": "TestPass123!"},
    )
    assert res.status_code == 200, res.get_json()


def _logout(client):
    client.post("/api/auth/logout")


# ---------------------------------------------------------------------------
# POST /api/friend-requests
# ---------------------------------------------------------------------------


class TestSendFriendRequest:
    def test_send_success(self, client, user_a, user_b):
        """Authenticated user can send a friend request; returns 201."""
        _login(client, user_a["username"])
        res = client.post(
            "/api/friend-requests",
            json={"requestee_username": user_b["username"]},
        )
        assert res.status_code == 201
        data = res.get_json()
        assert data["requester_username"] == user_a["username"]
        assert data["requestee_username"] == user_b["username"]
        assert data["status"] == "pending"

    def test_send_requires_login(self, client, user_b):
        """Unauthenticated request returns 401."""
        _logout(client)
        res = client.post(
            "/api/friend-requests",
            json={"requestee_username": user_b["username"]},
        )
        assert res.status_code == 401

    def test_send_to_self_rejected(self, client, user_a):
        """Cannot send a friend request to yourself."""
        _login(client, user_a["username"])
        res = client.post(
            "/api/friend-requests",
            json={"requestee_username": user_a["username"]},
        )
        assert res.status_code == 400

    def test_send_missing_username(self, client, user_a):
        """Empty body returns 400."""
        _login(client, user_a["username"])
        res = client.post("/api/friend-requests", json={})
        assert res.status_code == 400

    def test_send_nonexistent_user(self, client, user_a):
        """Requesting a username that doesn't exist returns 404."""
        _login(client, user_a["username"])
        res = client.post(
            "/api/friend-requests",
            json={"requestee_username": "nobody_xyz_123"},
        )
        assert res.status_code == 404

    def test_send_duplicate_pending(self, client, user_a, user_b):
        """Sending a second request while one is pending returns 409."""
        _login(client, user_a["username"])
        client.post(
            "/api/friend-requests",
            json={"requestee_username": user_b["username"]},
        )
        res = client.post(
            "/api/friend-requests",
            json={"requestee_username": user_b["username"]},
        )
        assert res.status_code == 409

    def test_send_after_own_decline_allowed(self, client, user_a, user_b, app):
        """Re-requesting after B declines A's request creates a new request."""
        _login(client, user_a["username"])
        r1 = client.post(
            "/api/friend-requests",
            json={"requestee_username": user_b["username"]},
        )
        req_id = r1.get_json()["id"]

        # B declines — row is deleted
        _login(client, user_b["username"])
        client.patch(
            f"/api/friend-requests/{req_id}",
            json={"action": "decline"},
        )

        # A re-requests — new row created with different ID
        _login(client, user_a["username"])
        res = client.post(
            "/api/friend-requests",
            json={"requestee_username": user_b["username"]},
        )
        assert res.status_code == 201
        data = res.get_json()
        assert data["status"] == "pending"
        assert data["id"] != req_id

    def test_send_reverse_pending_rejected(self, client, user_a, user_b):
        """If B already has a pending request to A, A cannot send one back."""
        _login(client, user_b["username"])
        client.post(
            "/api/friend-requests",
            json={"requestee_username": user_a["username"]},
        )
        _login(client, user_a["username"])
        res = client.post(
            "/api/friend-requests",
            json={"requestee_username": user_b["username"]},
        )
        assert res.status_code == 409

    def test_send_when_already_friends_rejected(self, client, user_a, user_b):
        """Cannot send a request when already friends."""
        _login(client, user_a["username"])
        r1 = client.post(
            "/api/friend-requests",
            json={"requestee_username": user_b["username"]},
        )
        req_id = r1.get_json()["id"]

        _login(client, user_b["username"])
        client.patch(f"/api/friend-requests/{req_id}", json={"action": "accept"})

        _login(client, user_a["username"])
        res = client.post(
            "/api/friend-requests",
            json={"requestee_username": user_b["username"]},
        )
        assert res.status_code == 409

    def test_send_non_string_username(self, client, user_a):
        """Non-string requestee_username returns 400."""
        _login(client, user_a["username"])
        res = client.post("/api/friend-requests", json={"requestee_username": 42})
        assert res.status_code == 400


# ---------------------------------------------------------------------------
# GET /api/friend-requests/incoming
# ---------------------------------------------------------------------------


class TestIncomingRequests:
    def test_incoming_empty(self, client, user_a):
        """No pending requests returns empty list."""
        _login(client, user_a["username"])
        res = client.get("/api/friend-requests/incoming")
        assert res.status_code == 200
        assert res.get_json()["requests"] == []

    def test_incoming_shows_pending(self, client, user_a, user_b):
        """Pending requests from B appear in A's incoming list."""
        _login(client, user_b["username"])
        client.post(
            "/api/friend-requests",
            json={"requestee_username": user_a["username"]},
        )
        _login(client, user_a["username"])
        res = client.get("/api/friend-requests/incoming")
        data = res.get_json()["requests"]
        assert len(data) == 1
        assert data[0]["requester_username"] == user_b["username"]
        assert data[0]["status"] == "pending"

    def test_incoming_requires_login(self, client):
        """Unauthenticated request returns 401."""
        _logout(client)
        res = client.get("/api/friend-requests/incoming")
        assert res.status_code == 401

    def test_incoming_accepted_not_shown(self, client, user_a, user_b):
        """Accepted requests do not appear in the incoming list."""
        _login(client, user_b["username"])
        r1 = client.post(
            "/api/friend-requests",
            json={"requestee_username": user_a["username"]},
        )
        req_id = r1.get_json()["id"]
        _login(client, user_a["username"])
        client.patch(f"/api/friend-requests/{req_id}", json={"action": "accept"})

        res = client.get("/api/friend-requests/incoming")
        assert res.get_json()["requests"] == []


# ---------------------------------------------------------------------------
# GET /api/friend-requests/outgoing
# ---------------------------------------------------------------------------


class TestOutgoingRequests:
    def test_outgoing_empty(self, client, user_a):
        """No pending outgoing requests returns empty list."""
        _login(client, user_a["username"])
        res = client.get("/api/friend-requests/outgoing")
        assert res.status_code == 200
        assert res.get_json()["requests"] == []

    def test_outgoing_shows_pending(self, client, user_a, user_b):
        """Sent pending requests appear in A's outgoing list."""
        _login(client, user_a["username"])
        client.post(
            "/api/friend-requests",
            json={"requestee_username": user_b["username"]},
        )
        res = client.get("/api/friend-requests/outgoing")
        data = res.get_json()["requests"]
        assert len(data) == 1
        assert data[0]["requestee_username"] == user_b["username"]

    def test_outgoing_requires_login(self, client):
        """Unauthenticated request returns 401."""
        _logout(client)
        res = client.get("/api/friend-requests/outgoing")
        assert res.status_code == 401


# ---------------------------------------------------------------------------
# PATCH /api/friend-requests/<id>
# ---------------------------------------------------------------------------


class TestRespondToFriendRequest:
    def _send(self, client, sender, receiver):
        _login(client, sender)
        res = client.post(
            "/api/friend-requests",
            json={"requestee_username": receiver},
        )
        return res.get_json()["id"]

    def test_accept_success(self, client, user_a, user_b):
        """Requestee can accept a pending request."""
        req_id = self._send(client, user_a["username"], user_b["username"])
        _login(client, user_b["username"])
        res = client.patch(f"/api/friend-requests/{req_id}", json={"action": "accept"})
        assert res.status_code == 200
        assert res.get_json()["status"] == "accepted"

    def test_decline_success(self, client, user_a, user_b):
        """Requestee declining a pending request removes the row."""
        req_id = self._send(client, user_a["username"], user_b["username"])
        _login(client, user_b["username"])
        res = client.patch(f"/api/friend-requests/{req_id}", json={"action": "decline"})
        assert res.status_code == 200
        res2 = client.patch(
            f"/api/friend-requests/{req_id}", json={"action": "decline"}
        )
        assert res2.status_code == 404

    def test_respond_requires_login(self, client, user_a, user_b):
        """Unauthenticated PATCH returns 401."""
        req_id = self._send(client, user_a["username"], user_b["username"])
        _logout(client)
        res = client.patch(f"/api/friend-requests/{req_id}", json={"action": "accept"})
        assert res.status_code == 401

    def test_respond_wrong_user_forbidden(self, client, user_a, user_b, user_c):
        """A third party cannot respond to someone else's request."""
        req_id = self._send(client, user_a["username"], user_b["username"])
        _login(client, user_c["username"])
        res = client.patch(f"/api/friend-requests/{req_id}", json={"action": "accept"})
        assert res.status_code == 403

    def test_requester_cannot_respond(self, client, user_a, user_b):
        """The requester cannot accept or decline their own request."""
        req_id = self._send(client, user_a["username"], user_b["username"])
        _login(client, user_a["username"])
        res = client.patch(f"/api/friend-requests/{req_id}", json={"action": "accept"})
        assert res.status_code == 403

    def test_respond_invalid_action(self, client, user_a, user_b):
        """Invalid action value returns 400."""
        req_id = self._send(client, user_a["username"], user_b["username"])
        _login(client, user_b["username"])
        res = client.patch(f"/api/friend-requests/{req_id}", json={"action": "ignore"})
        assert res.status_code == 400

    def test_respond_already_resolved(self, client, user_a, user_b):
        """Acting on an already-resolved request returns 409."""
        req_id = self._send(client, user_a["username"], user_b["username"])
        _login(client, user_b["username"])
        client.patch(f"/api/friend-requests/{req_id}", json={"action": "accept"})
        res = client.patch(f"/api/friend-requests/{req_id}", json={"action": "decline"})
        assert res.status_code == 409

    def test_respond_not_found(self, client, user_b):
        """PATCH to a nonexistent request returns 404."""
        _login(client, user_b["username"])
        res = client.patch("/api/friend-requests/999999", json={"action": "accept"})
        assert res.status_code == 404


# ---------------------------------------------------------------------------
# DELETE /api/friend-requests/<id>
# ---------------------------------------------------------------------------


class TestCancelFriendRequest:
    def _send(self, client, sender, receiver):
        _login(client, sender)
        res = client.post(
            "/api/friend-requests",
            json={"requestee_username": receiver},
        )
        return res.get_json()["id"]

    def _make_friends(self, client, sender, receiver):
        req_id = self._send(client, sender, receiver)
        _login(client, receiver)
        client.patch(f"/api/friend-requests/{req_id}", json={"action": "accept"})
        return req_id

    def test_cancel_pending_by_requester(self, client, user_a, user_b):
        """Requester can cancel a pending request."""
        req_id = self._send(client, user_a["username"], user_b["username"])
        _login(client, user_a["username"])
        res = client.delete(f"/api/friend-requests/{req_id}")
        assert res.status_code == 200

    def test_cancel_requires_login(self, client, user_a, user_b):
        """Unauthenticated DELETE returns 401."""
        req_id = self._send(client, user_a["username"], user_b["username"])
        _logout(client)
        res = client.delete(f"/api/friend-requests/{req_id}")
        assert res.status_code == 401

    def test_cancel_pending_wrong_user_forbidden(self, client, user_a, user_b, user_c):
        """A third party cannot cancel a pending request."""
        req_id = self._send(client, user_a["username"], user_b["username"])
        _login(client, user_c["username"])
        res = client.delete(f"/api/friend-requests/{req_id}")
        assert res.status_code == 403

    def test_requestee_cannot_cancel_pending(self, client, user_a, user_b):
        """The requestee cannot cancel a pending request (should decline instead)."""
        req_id = self._send(client, user_a["username"], user_b["username"])
        _login(client, user_b["username"])
        res = client.delete(f"/api/friend-requests/{req_id}")
        assert res.status_code == 403

    def test_unfriend_by_requester(self, client, user_a, user_b):
        """The original requester can remove an accepted friendship."""
        req_id = self._make_friends(client, user_a["username"], user_b["username"])
        _login(client, user_a["username"])
        res = client.delete(f"/api/friend-requests/{req_id}")
        assert res.status_code == 200

    def test_unfriend_by_requestee(self, client, user_a, user_b):
        """The original requestee can also remove an accepted friendship."""
        req_id = self._make_friends(client, user_a["username"], user_b["username"])
        _login(client, user_b["username"])
        res = client.delete(f"/api/friend-requests/{req_id}")
        assert res.status_code == 200

    def test_unfriend_by_unrelated_user_forbidden(self, client, user_a, user_b, user_c):
        """An unrelated user cannot remove someone else's friendship."""
        req_id = self._make_friends(client, user_a["username"], user_b["username"])
        _login(client, user_c["username"])
        res = client.delete(f"/api/friend-requests/{req_id}")
        assert res.status_code == 403

    def test_unfriend_removes_from_friends_list(self, client, user_a, user_b):
        """After unfriending, neither user sees the other in their friends list."""
        req_id = self._make_friends(client, user_a["username"], user_b["username"])
        _login(client, user_a["username"])
        client.delete(f"/api/friend-requests/{req_id}")

        res_a = client.get("/api/friends")
        names_a = [f["username"] for f in res_a.get_json()["friends"]]
        assert user_b["username"] not in names_a

        _login(client, user_b["username"])
        res_b = client.get("/api/friends")
        names_b = [f["username"] for f in res_b.get_json()["friends"]]
        assert user_a["username"] not in names_b

    def test_cancel_not_found(self, client, user_a):
        """DELETE on a nonexistent request returns 404."""
        _login(client, user_a["username"])
        res = client.delete("/api/friend-requests/999999")
        assert res.status_code == 404


# ---------------------------------------------------------------------------
# GET /api/friends
# ---------------------------------------------------------------------------


class TestListFriends:
    def _make_friends(self, client, sender, receiver):
        _login(client, sender)
        r1 = client.post(
            "/api/friend-requests",
            json={"requestee_username": receiver},
        )
        req_id = r1.get_json()["id"]
        _login(client, receiver)
        client.patch(f"/api/friend-requests/{req_id}", json={"action": "accept"})

    def test_friends_empty(self, client, user_a):
        """No friends returns an empty list."""
        _login(client, user_a["username"])
        res = client.get("/api/friends")
        assert res.status_code == 200
        assert res.get_json()["friends"] == []

    def test_friends_shows_accepted(self, client, user_a, user_b):
        """Accepted friends appear in the list for both users."""
        self._make_friends(client, user_a["username"], user_b["username"])

        _login(client, user_a["username"])
        res_a = client.get("/api/friends")
        names_a = [f["username"] for f in res_a.get_json()["friends"]]
        assert user_b["username"] in names_a

        _login(client, user_b["username"])
        res_b = client.get("/api/friends")
        names_b = [f["username"] for f in res_b.get_json()["friends"]]
        assert user_a["username"] in names_b

    def test_friends_requires_login(self, client):
        """Unauthenticated request returns 401."""
        _logout(client)
        res = client.get("/api/friends")
        assert res.status_code == 401

    def test_friends_pending_not_shown(self, client, user_a, user_b):
        """Pending requests do not appear in the friends list."""
        _login(client, user_a["username"])
        client.post(
            "/api/friend-requests",
            json={"requestee_username": user_b["username"]},
        )
        res = client.get("/api/friends")
        assert res.get_json()["friends"] == []

    def test_friends_declined_not_shown(self, client, user_a, user_b):
        """Declined requests do not appear in the friends list."""
        _login(client, user_a["username"])
        r1 = client.post(
            "/api/friend-requests",
            json={"requestee_username": user_b["username"]},
        )
        req_id = r1.get_json()["id"]
        _login(client, user_b["username"])
        client.patch(f"/api/friend-requests/{req_id}", json={"action": "decline"})
        _login(client, user_a["username"])
        res = client.get("/api/friends")
        assert res.get_json()["friends"] == []

    def test_friends_multiple(self, client, user_a, user_b, user_c):
        """A user with two friends sees both."""
        self._make_friends(client, user_a["username"], user_b["username"])
        self._make_friends(client, user_a["username"], user_c["username"])

        _login(client, user_a["username"])
        res = client.get("/api/friends")
        names = [f["username"] for f in res.get_json()["friends"]]
        assert user_b["username"] in names
        assert user_c["username"] in names

    def test_friends_response_shape(self, client, user_a, user_b):
        """Each friend entry includes id, display_name, profile_picture_url, and
        friend_request_id."""
        self._make_friends(client, user_a["username"], user_b["username"])

        _login(client, user_a["username"])
        res = client.get("/api/friends")
        assert res.status_code == 200
        friends = res.get_json()["friends"]
        assert len(friends) == 1
        f = friends[0]
        assert "id" in f
        assert isinstance(f["id"], int)
        assert "username" in f
        assert "display_name" in f
        assert "profile_picture_url" in f
        assert "friend_request_id" in f
        assert isinstance(f["friend_request_id"], int)

    def test_friends_friend_request_id_valid(self, client, user_a, user_b):
        """friend_request_id returned by GET /api/friends can be used directly
        with DELETE /api/friend-requests/<id> to remove the friendship."""
        self._make_friends(client, user_a["username"], user_b["username"])

        _login(client, user_a["username"])
        fr_id = client.get("/api/friends").get_json()["friends"][0]["friend_request_id"]
        res = client.delete(f"/api/friend-requests/{fr_id}")
        assert res.status_code == 200
        assert client.get("/api/friends").get_json()["friends"] == []


# ---------------------------------------------------------------------------
# DELETE /api/friend-requests — DM freeze sync on friendship removal
# ---------------------------------------------------------------------------


class TestRemoveFriendshipDMFreeze:
    def _make_friends(self, client, sender, receiver):
        _login(client, sender)
        r1 = client.post(
            "/api/friend-requests",
            json={"requestee_username": receiver},
        )
        req_id = r1.get_json()["id"]
        _login(client, receiver)
        client.patch(f"/api/friend-requests/{req_id}", json={"action": "accept"})

    def test_remove_friendship_calls_refresh_dm_frozen(self, client, user_a, user_b):
        """Removing an accepted friendship triggers refresh_dm_frozen."""
        from unittest.mock import patch

        self._make_friends(client, user_a["username"], user_b["username"])
        _login(client, user_a["username"])
        fr_id = client.get("/api/friends").get_json()["friends"][0]["friend_request_id"]

        with patch("routes.friends.refresh_dm_frozen") as mock_refresh:
            res = client.delete(f"/api/friend-requests/{fr_id}")

        assert res.status_code == 200
        mock_refresh.assert_called_once()

    def test_cancel_pending_does_not_call_refresh_dm_frozen(
        self, client, user_a, user_b
    ):
        """Cancelling a pending request does NOT trigger refresh_dm_frozen."""
        from unittest.mock import patch

        _login(client, user_a["username"])
        r1 = client.post(
            "/api/friend-requests",
            json={"requestee_username": user_b["username"]},
        )
        req_id = r1.get_json()["id"]

        with patch("routes.friends.refresh_dm_frozen") as mock_refresh:
            res = client.delete(f"/api/friend-requests/{req_id}")

        assert res.status_code == 200
        mock_refresh.assert_not_called()

    def test_accept_calls_refresh_dm_frozen(self, client, user_a, user_b):
        """Accepting a friend request triggers refresh_dm_frozen so an existing
        frozen DM is unfrozen when the friendship is re-established."""
        from unittest.mock import patch

        _login(client, user_a["username"])
        r1 = client.post(
            "/api/friend-requests",
            json={"requestee_username": user_b["username"]},
        )
        req_id = r1.get_json()["id"]

        with patch("routes.friends.refresh_dm_frozen") as mock_refresh:
            _login(client, user_b["username"])
            res = client.patch(
                f"/api/friend-requests/{req_id}", json={"action": "accept"}
            )

        assert res.status_code == 200
        mock_refresh.assert_called_once()
