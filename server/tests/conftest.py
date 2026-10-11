"""Shared pytest fixtures."""

import os

import pytest

# TODO: Remove this when auth is implemented
os.environ["DEV_FAKE_USER"] = "1"  # Enable temporary user

from sqlalchemy import delete

from app import create_app
from extensions import db as _db
from models import Trip, TripInvitation, TripParticipant, User


@pytest.fixture(scope="module")
def app():
    """Single application instance shared across a test module."""
    return create_app()


@pytest.fixture()
def client(app):
    """Fresh test client for each test."""
    return app.test_client()


@pytest.fixture()
def test_user(client, app):
    """Create a real user via the signup endpoint and clean up afterward."""
    username = "s7_invitee"
    with app.app_context():
        _db.session.execute(delete(User).where(User.username == username))
        _db.session.commit()

    res = client.post(
        "/api/auth/signup",
        json={
            "username": username,
            "display_name": "S7 Invitee",
            "email": "s7invitee@coord.test",
            "password": "TestPass123!",
        },
    )
    assert res.status_code == 201, res.get_json()
    yield {"username": username, "id": res.get_json()["id"]}

    with app.app_context():
        _db.session.execute(delete(User).where(User.username == username))
        _db.session.commit()


@pytest.fixture()
def test_trip(client, app):
    """Create a trip via the API and clean up all dependents afterward."""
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
        _db.session.execute(
            delete(TripParticipant).where(TripParticipant.trip_id == trip_id)
        )
        _db.session.execute(
            delete(TripInvitation).where(TripInvitation.trip_id == trip_id)
        )
        _db.session.execute(delete(Trip).where(Trip.id == trip_id))
        _db.session.commit()
