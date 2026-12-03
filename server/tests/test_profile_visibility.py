"""Tests for GET /api/users/<username>/{wishlist,trips,friends} visibility endpoints."""

import pytest
from sqlalchemy import delete, or_, select

from extensions import db as _db
from models import FriendRequest, Notification, Trip, User, UserBlock, WishlistItem

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

PREFIX = "vis_"
OWNER = "vis_owner"
FRIEND = "vis_friend"
STRANGER = "vis_stranger"
BLOCKED = "vis_blocked"  # owner blocks this user
PASSWORD = "TestPass123!"


# ---------------------------------------------------------------------------
# Module-scoped users — created once for the whole module
# ---------------------------------------------------------------------------


def _signup(client, username):
    res = client.post(
        "/api/auth/signup",
        json={
            "username": username,
            "display_name": username.replace("_", " ").title(),
            "email": f"{username}@vis.test",
            "password": PASSWORD,
        },
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()


def _delete_vis_user(username: str) -> None:
    """Delete a vis_ test user, clearing notifications first (no ondelete=CASCADE)."""
    user = _db.session.execute(select(User).where(User.username == username)).scalar()
    if user:
        _db.session.execute(delete(Notification).where(Notification.user_id == user.id))
    _db.session.execute(delete(User).where(User.username == username))
    _db.session.commit()


@pytest.fixture(scope="module")
def owner_user(app):
    with app.app_context():
        _delete_vis_user(OWNER)
    with app.test_client() as c:
        data = _signup(c, OWNER)
    yield data
    with app.app_context():
        _delete_vis_user(OWNER)


@pytest.fixture(scope="module")
def friend_user(app):
    with app.app_context():
        _delete_vis_user(FRIEND)
    with app.test_client() as c:
        data = _signup(c, FRIEND)
    yield data
    with app.app_context():
        _delete_vis_user(FRIEND)


@pytest.fixture(scope="module")
def stranger_user(app):
    with app.app_context():
        _delete_vis_user(STRANGER)
    with app.test_client() as c:
        data = _signup(c, STRANGER)
    yield data
    with app.app_context():
        _delete_vis_user(STRANGER)


@pytest.fixture(scope="module")
def blocked_user(app):
    with app.app_context():
        _delete_vis_user(BLOCKED)
    with app.test_client() as c:
        data = _signup(c, BLOCKED)
    yield data
    with app.app_context():
        _delete_vis_user(BLOCKED)


# ---------------------------------------------------------------------------
# Per-test state cleanup + helpers
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _reset_state(app, owner_user, friend_user, stranger_user, blocked_user):
    """Reset wishlists, trips, friend requests, and blocks before each test."""
    with app.app_context():
        user_ids = (
            _db.session.execute(select(User.id).where(User.username.like(f"{PREFIX}%")))
            .scalars()
            .all()
        )
        _db.session.execute(
            delete(Notification).where(Notification.user_id.in_(user_ids))
        )
        _db.session.execute(
            delete(WishlistItem).where(WishlistItem.user_id.in_(user_ids))
        )
        _db.session.execute(delete(Trip).where(Trip.owner_id.in_(user_ids)))
        _db.session.execute(
            delete(FriendRequest).where(
                or_(
                    FriendRequest.requester_username.like(f"{PREFIX}%"),
                    FriendRequest.requestee_username.like(f"{PREFIX}%"),
                )
            )
        )
        _db.session.execute(
            delete(UserBlock).where(
                or_(
                    UserBlock.blocker_id.in_(user_ids),
                    UserBlock.blocked_id.in_(user_ids),
                )
            )
        )
        # Reset owner settings to defaults
        owner = _db.session.execute(select(User).where(User.username == OWNER)).scalar()
        if owner:
            owner.is_public = True
            owner.friends_list_visibility = "everyone"
        _db.session.commit()
    yield
    # Post-test: clear notifications so module-teardown user deletions don't
    # hit the notifications_user_id_fkey constraint (no ON DELETE CASCADE).
    with app.app_context():
        user_ids = (
            _db.session.execute(select(User.id).where(User.username.like(f"{PREFIX}%")))
            .scalars()
            .all()
        )
        _db.session.execute(
            delete(Notification).where(Notification.user_id.in_(user_ids))
        )
        _db.session.commit()


def _login(client, username):
    res = client.post(
        "/api/auth/login",
        json={"identifier": username, "password": PASSWORD},
    )
    assert res.status_code == 200, res.get_json()


def _logout(client):
    client.post("/api/auth/logout")


def _make_friends(client, requester, requestee):
    """Create an accepted friendship between two users via the API."""
    _login(client, requester)
    res = client.post(
        "/api/friend-requests",
        json={"requestee_username": requestee},
    )
    req_id = res.get_json()["id"]
    _login(client, requestee)
    client.patch(f"/api/friend-requests/{req_id}", json={"action": "accept"})


def _add_wishlist_item(app, username, destination="France"):
    """Insert a wish-list item directly into the DB."""
    with app.app_context():
        user = _db.session.execute(
            select(User).where(User.username == username)
        ).scalar()
        _db.session.add(WishlistItem(user_id=user.id, destination=destination))
        _db.session.commit()


def _add_past_trip(app, username, title="Past Trip"):
    """Insert an ended trip owned by username directly into the DB."""
    with app.app_context():
        user = _db.session.execute(
            select(User).where(User.username == username)
        ).scalar()
        _db.session.add(
            Trip(
                title=title,
                start_date="2020-01-01",
                end_date="2020-01-10",
                participants_can_edit=False,
                owner_id=user.id,
            )
        )
        _db.session.commit()


def _add_future_trip(app, username, title="Future Trip"):
    """Insert a trip that has not yet ended owned by username."""
    with app.app_context():
        user = _db.session.execute(
            select(User).where(User.username == username)
        ).scalar()
        _db.session.add(
            Trip(
                title=title,
                start_date="2099-01-01",
                end_date="2099-01-10",
                participants_can_edit=False,
                owner_id=user.id,
            )
        )
        _db.session.commit()


def _set_owner(app, **kwargs):
    """Update owner's profile fields directly in the DB."""
    with app.app_context():
        owner = _db.session.execute(select(User).where(User.username == OWNER)).scalar()
        for key, val in kwargs.items():
            setattr(owner, key, val)
        _db.session.commit()


# ---------------------------------------------------------------------------
# GET /api/users/<username>/wishlist
# ---------------------------------------------------------------------------


class TestWishlistVisibility:
    def test_requires_login(self, logged_out_client, owner_user):
        res = logged_out_client.get(f"/api/users/{OWNER}/wishlist")
        assert res.status_code == 401

    def test_unknown_user_is_404(self, app, owner_user):
        c = app.test_client()
        _login(c, OWNER)
        assert c.get("/api/users/vis_nobody_xyz/wishlist").status_code == 404

    def test_owner_sees_own_public_wishlist(self, app, owner_user):
        _add_wishlist_item(app, OWNER, "France")
        c = app.test_client()
        _login(c, OWNER)
        res = c.get(f"/api/users/{OWNER}/wishlist")
        assert res.status_code == 200
        destinations = [i["destination"] for i in res.get_json()["items"]]
        assert "France" in destinations

    def test_stranger_can_see_public_wishlist(self, app, owner_user, stranger_user):
        _add_wishlist_item(app, OWNER, "Japan")
        c = app.test_client()
        _login(c, STRANGER)
        res = c.get(f"/api/users/{OWNER}/wishlist")
        assert res.status_code == 200
        assert any(i["destination"] == "Japan" for i in res.get_json()["items"])

    def test_stranger_cannot_see_private_wishlist(self, app, owner_user, stranger_user):
        _set_owner(app, is_public=False)
        _add_wishlist_item(app, OWNER, "Brazil")
        c = app.test_client()
        _login(c, STRANGER)
        res = c.get(f"/api/users/{OWNER}/wishlist")
        assert res.status_code == 403

    def test_friend_cannot_see_private_wishlist(self, app, owner_user, friend_user):
        _set_owner(app, is_public=False)
        _add_wishlist_item(app, OWNER, "Canada")
        c = app.test_client()
        _make_friends(c, OWNER, FRIEND)
        _login(c, FRIEND)
        res = c.get(f"/api/users/{OWNER}/wishlist")
        assert res.status_code == 403

    def test_owner_sees_own_even_when_private(self, app, owner_user):
        _set_owner(app, is_public=False)
        _add_wishlist_item(app, OWNER, "Italy")
        c = app.test_client()
        _login(c, OWNER)
        res = c.get(f"/api/users/{OWNER}/wishlist")
        assert res.status_code == 200
        assert any(i["destination"] == "Italy" for i in res.get_json()["items"])

    def test_blocked_user_follows_stranger_rules_public(
        self, app, owner_user, blocked_user
    ):
        """Blocking adds no extra read restrictions on a public wishlist."""
        _add_wishlist_item(app, OWNER, "Mexico")
        c = app.test_client()
        # Owner blocks the user (no friendship to lose here)
        _login(c, OWNER)
        c.post("/api/blocks", json={"username": BLOCKED})
        _login(c, BLOCKED)
        res = c.get(f"/api/users/{OWNER}/wishlist")
        assert res.status_code == 200

    def test_response_shape(self, app, owner_user, stranger_user):
        _add_wishlist_item(app, OWNER, "Spain")
        c = app.test_client()
        _login(c, STRANGER)
        items = c.get(f"/api/users/{OWNER}/wishlist").get_json()["items"]
        assert len(items) == 1
        assert set(items[0]) == {"destination", "created_at"}

    def test_empty_wishlist_returns_empty_list(self, app, owner_user, stranger_user):
        c = app.test_client()
        _login(c, STRANGER)
        res = c.get(f"/api/users/{OWNER}/wishlist")
        assert res.status_code == 200
        assert res.get_json()["items"] == []


# ---------------------------------------------------------------------------
# GET /api/users/<username>/trips
# ---------------------------------------------------------------------------


class TestPastTripsVisibility:
    def test_requires_login(self, logged_out_client, owner_user):
        assert logged_out_client.get(f"/api/users/{OWNER}/trips").status_code == 401

    def test_unknown_user_is_404(self, app, owner_user):
        c = app.test_client()
        _login(c, OWNER)
        assert c.get("/api/users/vis_nobody_xyz/trips").status_code == 404

    def test_owner_sees_own_past_trips(self, app, owner_user):
        _add_past_trip(app, OWNER, "My Euro Trip")
        c = app.test_client()
        _login(c, OWNER)
        res = c.get(f"/api/users/{OWNER}/trips")
        assert res.status_code == 200
        titles = [t["title"] for t in res.get_json()["trips"]]
        assert "My Euro Trip" in titles

    def test_stranger_can_see_public_past_trips(self, app, owner_user, stranger_user):
        _add_past_trip(app, OWNER, "Asia Trip")
        c = app.test_client()
        _login(c, STRANGER)
        res = c.get(f"/api/users/{OWNER}/trips")
        assert res.status_code == 200
        assert any(t["title"] == "Asia Trip" for t in res.get_json()["trips"])

    def test_stranger_cannot_see_private_past_trips(
        self, app, owner_user, stranger_user
    ):
        _set_owner(app, is_public=False)
        _add_past_trip(app, OWNER)
        c = app.test_client()
        _login(c, STRANGER)
        assert c.get(f"/api/users/{OWNER}/trips").status_code == 403

    def test_owner_sees_own_trips_when_private(self, app, owner_user):
        _set_owner(app, is_public=False)
        _add_past_trip(app, OWNER, "Secret Trip")
        c = app.test_client()
        _login(c, OWNER)
        res = c.get(f"/api/users/{OWNER}/trips")
        assert res.status_code == 200
        assert any(t["title"] == "Secret Trip" for t in res.get_json()["trips"])

    def test_only_past_trips_returned(self, app, owner_user, stranger_user):
        """Future trips must not appear in the response."""
        _add_past_trip(app, OWNER, "Done Trip")
        _add_future_trip(app, OWNER, "Upcoming Trip")
        c = app.test_client()
        _login(c, STRANGER)
        trips = c.get(f"/api/users/{OWNER}/trips").get_json()["trips"]
        titles = [t["title"] for t in trips]
        assert "Done Trip" in titles
        assert "Upcoming Trip" not in titles

    def test_response_shape(self, app, owner_user, stranger_user):
        _add_past_trip(app, OWNER, "Shape Trip")
        c = app.test_client()
        _login(c, STRANGER)
        trips = c.get(f"/api/users/{OWNER}/trips").get_json()["trips"]
        assert len(trips) == 1
        assert set(trips[0]) == {"id", "title", "start_date", "end_date"}

    def test_budget_not_exposed(self, app, owner_user, stranger_user):
        """Budget must not appear in the public past-trips response."""
        _add_past_trip(app, OWNER)
        c = app.test_client()
        _login(c, STRANGER)
        trips = c.get(f"/api/users/{OWNER}/trips").get_json()["trips"]
        assert all("budget" not in t for t in trips)

    def test_empty_returns_empty_list(self, app, owner_user, stranger_user):
        c = app.test_client()
        _login(c, STRANGER)
        res = c.get(f"/api/users/{OWNER}/trips")
        assert res.status_code == 200
        assert res.get_json()["trips"] == []


# ---------------------------------------------------------------------------
# GET /api/users/<username>/friends
# ---------------------------------------------------------------------------


class TestFriendsVisibility:
    def test_requires_login(self, logged_out_client, owner_user):
        assert logged_out_client.get(f"/api/users/{OWNER}/friends").status_code == 401

    def test_unknown_user_is_404(self, app, owner_user):
        c = app.test_client()
        _login(c, OWNER)
        assert c.get("/api/users/vis_nobody_xyz/friends").status_code == 404

    def test_everyone_visibility_allows_stranger(self, app, owner_user, stranger_user):
        c = app.test_client()
        _login(c, STRANGER)
        res = c.get(f"/api/users/{OWNER}/friends")
        assert res.status_code == 200

    def test_everyone_visibility_allows_friend(self, app, owner_user, friend_user):
        c = app.test_client()
        _make_friends(c, OWNER, FRIEND)
        _login(c, FRIEND)
        res = c.get(f"/api/users/{OWNER}/friends")
        assert res.status_code == 200

    def test_friends_visibility_allows_confirmed_friend(
        self, app, owner_user, friend_user
    ):
        _set_owner(app, friends_list_visibility="friends")
        c = app.test_client()
        _make_friends(c, OWNER, FRIEND)
        _login(c, FRIEND)
        res = c.get(f"/api/users/{OWNER}/friends")
        assert res.status_code == 200

    def test_friends_visibility_blocks_stranger(self, app, owner_user, stranger_user):
        _set_owner(app, friends_list_visibility="friends")
        c = app.test_client()
        _login(c, STRANGER)
        assert c.get(f"/api/users/{OWNER}/friends").status_code == 403

    def test_nobody_visibility_blocks_stranger(self, app, owner_user, stranger_user):
        _set_owner(app, friends_list_visibility="nobody")
        c = app.test_client()
        _login(c, STRANGER)
        assert c.get(f"/api/users/{OWNER}/friends").status_code == 403

    def test_nobody_visibility_blocks_friend(self, app, owner_user, friend_user):
        _set_owner(app, friends_list_visibility="nobody")
        c = app.test_client()
        _make_friends(c, OWNER, FRIEND)
        _login(c, FRIEND)
        assert c.get(f"/api/users/{OWNER}/friends").status_code == 403

    def test_owner_always_sees_own_with_nobody_visibility(self, app, owner_user):
        _set_owner(app, friends_list_visibility="nobody")
        c = app.test_client()
        _login(c, OWNER)
        assert c.get(f"/api/users/{OWNER}/friends").status_code == 200

    def test_private_profile_blocks_friends_regardless_of_visibility(
        self, app, owner_user, stranger_user
    ):
        """is_public=False blocks friends list access even when friends_list_visibility
        is 'everyone', consistent with wishlist and trips endpoints."""
        _set_owner(app, is_public=False, friends_list_visibility="everyone")
        c = app.test_client()
        _login(c, STRANGER)
        res = c.get(f"/api/users/{OWNER}/friends")
        assert res.status_code == 403

    def test_returns_confirmed_friend_in_list(self, app, owner_user, friend_user):
        c = app.test_client()
        _make_friends(c, OWNER, FRIEND)
        _login(c, OWNER)
        friends = c.get(f"/api/users/{OWNER}/friends").get_json()["friends"]
        usernames = [f["username"] for f in friends]
        assert FRIEND in usernames

    def test_response_shape(self, app, owner_user, friend_user):
        c = app.test_client()
        _make_friends(c, OWNER, FRIEND)
        _login(c, OWNER)
        friends = c.get(f"/api/users/{OWNER}/friends").get_json()["friends"]
        assert len(friends) == 1
        assert set(friends[0]) == {"username", "display_name"}

    def test_no_friendship_id_exposed(self, app, owner_user, friend_user):
        """The internal friendship row id must not appear in the public response."""
        c = app.test_client()
        _make_friends(c, OWNER, FRIEND)
        _login(c, STRANGER)
        friends = c.get(f"/api/users/{OWNER}/friends").get_json()["friends"]
        assert all("id" not in f for f in friends)

    def test_empty_friends_list(self, app, owner_user, stranger_user):
        c = app.test_client()
        _login(c, STRANGER)
        res = c.get(f"/api/users/{OWNER}/friends")
        assert res.status_code == 200
        assert res.get_json()["friends"] == []

    def test_blocked_then_unfriended_is_treated_as_stranger(
        self, app, owner_user, blocked_user
    ):
        """Blocking ends the friendship; the blocked user becomes a stranger."""
        _set_owner(app, friends_list_visibility="friends")
        c = app.test_client()
        # Establish friendship first
        _make_friends(c, OWNER, BLOCKED)
        # Owner blocks — this deletes the FriendRequest row
        _login(c, OWNER)
        c.post("/api/blocks", json={"username": BLOCKED})
        # Now blocked user is a stranger; friends visibility should deny them
        _login(c, BLOCKED)
        assert c.get(f"/api/users/{OWNER}/friends").status_code == 403
