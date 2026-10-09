"""Shared pytest fixtures."""

import pytest
from sqlalchemy import delete, select

from app import create_app
from extensions import db as _db
from models import Activity, Trip, TripInvitation, TripParticipant, User

OWNER = {
    "username": "s7_owner",
    "display_name": "S7 Owner",
    "email": "s7owner@coord.test",
    "password": "TestPass123!",
}


def _delete_test_user(app, username):
    """Delete a user and everything that hangs off their trips."""
    with app.app_context():
        user = _db.session.execute(
            select(User).where(User.username == username)
        ).scalar()
        if user is None:
            return
        trip_ids = select(Trip.id).where(Trip.owner_id == user.id)
        _db.session.execute(
            delete(TripParticipant).where(TripParticipant.trip_id.in_(trip_ids))
        )
        _db.session.execute(
            delete(TripInvitation).where(TripInvitation.trip_id.in_(trip_ids))
        )
        _db.session.execute(delete(Trip).where(Trip.owner_id == user.id))
        _db.session.execute(delete(User).where(User.id == user.id))
        _db.session.commit()


def _signup_test_user(client, username, email, display_name="Test User"):
    """Temporarily create a user account for testing. Returns the user dict."""
    res = client.post(
        "/api/auth/signup",
        json={
            "username": username,
            "display_name": display_name,
            "email": email,
            "password": "TestPass123!",
        },
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()
from models import Activity, Trip, TripInvitation, User


@pytest.fixture(scope="module")
def app():
    """Single application instance shared across a test module."""
    return create_app()


@pytest.fixture()
def logged_out_client(app):
    """A client with no session, user not authenticated."""
    return app.test_client()


@pytest.fixture()
def owner(app):
    """Owner account; its trips and the user are removed afterward."""
    _delete_test_user(app, OWNER["username"])
    yield OWNER
    _delete_test_user(app, OWNER["username"])


@pytest.fixture()
def client(app, owner):
    """Test client already logged in as the owner (signup sets the session)."""
    c = app.test_client()
    _signup_test_user(c, owner["username"], owner["email"], owner["display_name"])
    return c


@pytest.fixture()
def diff_client(app):
    """A second logged-in user who does NOT own the test trip."""
    username = "s7_diff"
    _delete_test_user(app, username)
    c = app.test_client()
    _signup_test_user(c, username, "s7diff@coord.test", "S7 Diff User")
    yield c
    _delete_test_user(app, username)


@pytest.fixture()
def test_invitee_user(app):
    """Invitee account, created with its own client so the owner stays logged in."""
    username = "s7_invitee"
    _delete_test_user(app, username)
    data = _signup_test_user(
        app.test_client(), username, "s7invitee@coord.test", "S7 Invitee"
    )
    yield {"username": username, "id": data["id"]}
    _delete_test_user(app, username)


@pytest.fixture()
def test_trip(client):
    """Create a trip as the logged-in owner. Cleanup happens in `owner`."""
    res = client.post(
        "/api/trips",
        json={
            "title": "Story7 Test Trip",
            "start_date": "2027-01-01",
            "end_date": "2027-01-10",
        },
    )
    assert res.status_code == 201, res.get_json()
    trip_id = res.get_json()["id"]
    yield trip_id

    with app.app_context():
        _db.session.execute(delete(Activity).where(Activity.trip_id == trip_id))
        _db.session.execute(
            delete(TripParticipant).where(TripParticipant.trip_id == trip_id)
        )
        _db.session.execute(
            delete(TripInvitation).where(TripInvitation.trip_id == trip_id)
        )
        _db.session.execute(delete(Trip).where(Trip.id == trip_id))
        _db.session.commit()
