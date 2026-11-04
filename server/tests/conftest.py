"""Shared pytest fixtures."""

import pytest
from sqlalchemy import delete, select

from app import create_app
from extensions import db as _db
from models import (
    Activity,
    Trip,
    TripAvailability,
    TripInvitation,
    TripParticipant,
    User,
)

_PARTICIPANT_USERNAME = "s7_participant"

OWNER = {
    "username": "s7_owner",
    "display_name": "S7 Owner",
    "email": "s7owner@coord.test",
    "password": "TestPass123!",
}

MEMBER = {
    "username": "s7_member",
    "display_name": "S7 Member",
    "email": "s7_member@coord.test",
    "password": "TestPass123!",
}

ORGANIZER = {
    "username": "s7_organizer",
    "display_name": "S7 Organizer",
    "email": "s7_organizer@coord.test",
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

        # Also remove invitations where this user is the invitee
        _db.session.execute(
            delete(TripInvitation).where(TripInvitation.invitee_id == user.id)
        )
        _db.session.execute(
            delete(TripAvailability).where(TripAvailability.user_id == user.id)
        )
        _db.session.execute(
            delete(TripParticipant).where(TripParticipant.user_id == user.id)
        )
        _db.session.execute(delete(Activity).where(Activity.trip_id.in_(trip_ids)))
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
def member_client(app):
    """Member account, created with its own client so the owner stays logged in."""
    username = "s7_member"
    _delete_test_user(app, username)
    c = app.test_client()
    _signup_test_user(c, username, "s7member@coord.test", "S7 Member")
    yield c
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
            "budget": 1000.00,
            "participants_can_edit": True,
        },
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()["id"]


@pytest.fixture()
def test_user(client):
    """Return the authenticated test user's public data."""
    return client.get("/api/auth/me").get_json()


@pytest.fixture()
def test_organization(client):
    """Create an organization as the logged-in owner. Cleanup happens in `owner`."""
    res = client.post(
        "/api/orgs",
        json={
            "title": "Story7 Test Organization",
            "about": "This is a test organization for Story7.",
            "is_public": True,
            "member_limit": 2,
            "request_to_join": True,
            "members": [{"username": "s7_member", "role": "member"}],
            "organizers": [{"username": "s7_organizer", "role": "organizer"}],
        },
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()["id"]


@pytest.fixture()
def open_organization(client):
    """A public organization anyone can join at once (no approval needed)."""
    res = client.post(
        "/api/orgs",
        json={
            "title": "Story7 Test Organization",
            "about": "This is a test organization for Story7.",
            "is_public": True,
            "member_limit": 2,
            "request_to_join": False,
        },
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()["id"]


@pytest.fixture()
def private_organization(client):
    """A private organization that requires approval to join."""
    res = client.post(
        "/api/orgs",
        json={
            "title": "Story7 Test Organization",
            "about": "This is a test organization for Story7.",
            "is_public": False,
            "member_limit": 2,
            "request_to_join": True,
        },
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()["id"]


@pytest.fixture()
def invitee_client(app):
    """A logged-in client acting as the trip invitee."""
    username = "s7_invitee_c"
    _delete_test_user(app, username)
    c = app.test_client()
    data = _signup_test_user(c, username, "s7inviteec@coord.test", "S7 Invitee C")
    yield c, {"username": username, "id": data["id"]}
    _delete_test_user(app, username)


@pytest.fixture()
def invited_client(app, test_trip, client):
    """A logged-in client who has a pending invitation to test_trip."""
    username = "s8_invited"
    _delete_test_user(app, username)
    c = app.test_client()
    _signup_test_user(c, username, "s8invited@coord.test", "S8 Invited")
    res = client.post(
        f"/api/trips/{test_trip}/invitations",
        json={"username": username},
    )
    assert res.status_code == 201, res.get_json()
    yield c, username
    _delete_test_user(app, username)


@pytest.fixture()
def participant_client(app, test_trip, client):
    """A logged-in user who is a participant (not owner) on the test trip."""
    _delete_test_user(app, _PARTICIPANT_USERNAME)
    c = app.test_client()
    _signup_test_user(
        c,
        _PARTICIPANT_USERNAME,
        "s7participant@coord.test",
        "S7 Participant",
    )
    res = client.post(
        f"/api/trips/{test_trip}/participants",
        json={"username": _PARTICIPANT_USERNAME},
    )
    assert res.status_code == 201, res.get_json()
    yield c
    _delete_test_user(app, _PARTICIPANT_USERNAME)
