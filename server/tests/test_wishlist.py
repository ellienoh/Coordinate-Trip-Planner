"""Tests for the wish-list endpoints."""

import pytest
from sqlalchemy import delete, func, select

from extensions import db as _db
from models import User, WishlistItem
from utils.countries import COUNTRIES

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
    assert _add(logged_out_client, "France").status_code == 401
    assert logged_out_client.get("/api/wishlist/countries").status_code == 401
    assert logged_out_client.delete("/api/wishlist/1").status_code == 401


def test_new_wishlist_is_empty(client_a):
    """A new user starts with an empty wish-list."""
    res = client_a.get("/api/wishlist")
    assert res.status_code == 200
    assert res.get_json() == {"items": []}


def test_add_and_list_destinations(client_a):
    """Added destinations are returned in the order they were added."""
    first = _add(client_a, "France")
    assert first.status_code == 201
    assert first.get_json()["destination"] == "France"
    _add(client_a, "Japan")

    items = client_a.get("/api/wishlist").get_json()["items"]
    assert [item["destination"] for item in items] == ["France", "Japan"]


def test_country_is_saved_with_its_official_spelling(client_a):
    """Case and extra spaces do not matter; the saved name is the official one."""
    res = _add(client_a, "  new   ZEALAND  ")
    assert res.status_code == 201
    assert res.get_json()["destination"] == "New Zealand"


def test_common_short_names_are_accepted(client_a):
    """Short names such as USA are saved as the full country name."""
    res = _add(client_a, "usa")
    assert res.status_code == 201
    assert res.get_json()["destination"] == "United States"


def test_duplicate_destination_ignores_case(client_a):
    """The same destination cannot be added twice, whatever the case."""
    assert _add(client_a, "Italy").status_code == 201
    assert _add(client_a, "italy ").status_code == 409
    # A short name for the same country counts as a duplicate too
    assert _add(client_a, "USA").status_code == 201
    assert _add(client_a, "United States").status_code == 409


def test_destination_validation(client_a):
    """Empty, non-text and non-country destinations are rejected."""
    for bad in ["", "   ", "Paris", "Narnia", "Franc", 123, None]:
        assert _add(client_a, bad).status_code == 400, bad
    assert client_a.post("/api/wishlist", json={}).status_code == 400
    assert client_a.get("/api/wishlist").get_json() == {"items": []}


def test_country_list_is_available(client_a):
    """The country list is sorted and includes well-known countries."""
    res = client_a.get("/api/wishlist/countries")
    assert res.status_code == 200
    countries = res.get_json()["countries"]
    assert countries == sorted(countries)
    assert "Canada" in countries
    assert "Paris" not in countries


def test_wishlist_size_limit(client_a):
    """A user cannot have more than 50 destinations."""
    for country in COUNTRIES[:50]:
        assert _add(client_a, country).status_code == 201
    assert _add(client_a, COUNTRIES[50]).status_code == 400


def test_remove_destination(client_a):
    """A destination can be removed, and then it is gone."""
    item_id = _add(client_a, "Norway").get_json()["id"]
    assert client_a.delete(f"/api/wishlist/{item_id}").status_code == 200
    assert client_a.get("/api/wishlist").get_json() == {"items": []}
    assert client_a.delete(f"/api/wishlist/{item_id}").status_code == 404


def test_users_have_separate_wishlists(clients):
    """Users only see and remove their own destinations."""
    client_a, client_b = clients
    item_id = _add(client_a, "Peru").get_json()["id"]

    assert client_b.get("/api/wishlist").get_json() == {"items": []}
    assert client_b.delete(f"/api/wishlist/{item_id}").status_code == 404
    assert len(client_a.get("/api/wishlist").get_json()["items"]) == 1
    # The same destination is allowed on a different user's list.
    assert _add(client_b, "Peru").status_code == 201


def test_deleting_a_user_deletes_their_wishlist(app, client_a):
    """Wish-list rows are removed by the database when the user is deleted."""
    _add(client_a, "Egypt")
    _remove_users(app)
    with app.app_context():
        remaining = _db.session.execute(
            select(func.count())
            .select_from(WishlistItem)
            .where(WishlistItem.destination == "Egypt")
        ).scalar_one()
    assert remaining == 0
