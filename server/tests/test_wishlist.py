"""Tests for the wish-list endpoints."""

import pytest
from sqlalchemy import delete, func, select

from extensions import db as _db
from models import User, WishlistItem

USERNAMES = ["wish_tester_a", "wish_tester_b"]


def _remove_users(app):
    """Delete the throwaway test users (their wish-lists cascade)."""
    with app.app_context():
        _db.session.execute(delete(User).where(User.username.in_(USERNAMES)))
        _db.session.commit()


def _signup(app, username):
    """Create a user through the API and return their logged-in client."""
    client = app.test_client()
    res = client.post(
        "/api/auth/signup",
        json={
            "username": username,
            "display_name": username,
            "email": f"{username}@coord.test",
            "password": "TestPass123!",
        },
    )
    assert res.status_code == 201, res.get_json()
    return client


def _add(client, destination):
    """POST a destination to the wish-list and return the response."""
    return client.post("/api/wishlist", json={"destination": destination})


@pytest.fixture()
def clients(app):
    """Two logged-in clients for two different users."""
    _remove_users(app)
    yield _signup(app, USERNAMES[0]), _signup(app, USERNAMES[1])
    _remove_users(app)


@pytest.fixture()
def client_a(clients):
    """Logged-in client for the first test user."""
    return clients[0]


def test_wishlist_requires_login(logged_out_client):
    """Every wish-list route returns 401 when nobody is logged in."""
    assert logged_out_client.get("/api/wishlist").status_code == 401
    assert _add(logged_out_client, "Paris").status_code == 401
    assert logged_out_client.delete("/api/wishlist/1").status_code == 401


def test_new_wishlist_is_empty(client_a):
    """A new user starts with an empty wish-list."""
    res = client_a.get("/api/wishlist")
    assert res.status_code == 200
    assert res.get_json() == {"items": []}


def test_add_and_list_destinations(client_a):
    """Added destinations are returned in the order they were added."""
    first = _add(client_a, "Paris")
    assert first.status_code == 201
    assert first.get_json()["destination"] == "Paris"
    _add(client_a, "Tokyo")

    items = client_a.get("/api/wishlist").get_json()["items"]
    assert [item["destination"] for item in items] == ["Paris", "Tokyo"]


def test_destination_is_trimmed_and_spaces_collapsed(client_a):
    """Extra spaces around and inside a destination are removed."""
    res = _add(client_a, "  New   York  ")
    assert res.status_code == 201
    assert res.get_json()["destination"] == "New York"


def test_duplicate_destination_ignores_case(client_a):
    """The same destination cannot be added twice, whatever the case."""
    assert _add(client_a, "Rome").status_code == 201
    assert _add(client_a, "rome ").status_code == 409


def test_destination_validation(client_a):
    """Empty, overlong and non-text destinations are rejected."""
    for bad in ["", "   ", "x" * 501, 123, None]:
        assert _add(client_a, bad).status_code == 400, bad
    assert client_a.post("/api/wishlist", json={}).status_code == 400
    assert _add(client_a, "x" * 500).status_code == 201


def test_wishlist_size_limit(client_a):
    """A user cannot have more than 50 destinations."""
    for number in range(50):
        assert _add(client_a, f"Place {number}").status_code == 201
    assert _add(client_a, "One too many").status_code == 400


def test_remove_destination(client_a):
    """A destination can be removed, and then it is gone."""
    item_id = _add(client_a, "Oslo").get_json()["id"]
    assert client_a.delete(f"/api/wishlist/{item_id}").status_code == 200
    assert client_a.get("/api/wishlist").get_json() == {"items": []}
    assert client_a.delete(f"/api/wishlist/{item_id}").status_code == 404


def test_users_have_separate_wishlists(clients):
    """Users only see and remove their own destinations."""
    client_a, client_b = clients
    item_id = _add(client_a, "Lima").get_json()["id"]

    assert client_b.get("/api/wishlist").get_json() == {"items": []}
    assert client_b.delete(f"/api/wishlist/{item_id}").status_code == 404
    assert len(client_a.get("/api/wishlist").get_json()["items"]) == 1
    # The same destination is allowed on a different user's list.
    assert _add(client_b, "Lima").status_code == 201


def test_deleting_a_user_deletes_their_wishlist(app, client_a):
    """Wish-list rows are removed by the database when the user is deleted."""
    _add(client_a, "Cairo")
    _remove_users(app)
    with app.app_context():
        remaining = _db.session.execute(
            select(func.count())
            .select_from(WishlistItem)
            .where(WishlistItem.destination == "Cairo")
        ).scalar_one()
    assert remaining == 0
