"""Tests for DELETE /api/profile (story 3: delete account)."""

from datetime import date, time

import pytest
from sqlalchemy import delete, select

from extensions import db
from models import (
    Activity,
    FriendRequest,
    Organization,
    Trip,
    TripInvitation,
    TripParticipant,
    User,
    WishlistItem,
)

PASSWORD = "TestPass123!"


@pytest.fixture(autouse=True)
def clean_friend_requests(app):
    """Friend requests have no FK to users, so remove leftovers by hand."""
    yield
    with app.app_context():
        db.session.execute(
            delete(FriendRequest).where(
                FriendRequest.requester_username.like("s7_%")
                | FriendRequest.requestee_username.like("s7_%")
            )
        )
        db.session.commit()


def _user_id(app, username):
    with app.app_context():
        return db.session.execute(
            select(User.id).where(User.username == username)
        ).scalar()


def _delete(client, password=PASSWORD):
    return client.delete("/api/profile", json={"password": password})


def test_delete_requires_login(logged_out_client):
    res = logged_out_client.delete("/api/profile", json={"password": PASSWORD})
    assert res.status_code == 401


def test_delete_wrong_password_keeps_account(app, client, owner):
    res = _delete(client, "WrongPass999!")
    assert res.status_code == 403
    assert _user_id(app, owner["username"]) is not None
    assert client.get("/api/auth/me").status_code == 200


def test_delete_missing_password_is_rejected(app, client, owner):
    res = client.delete("/api/profile", json={})
    assert res.status_code == 403
    assert _user_id(app, owner["username"]) is not None


def test_delete_removes_user_and_logs_out(app, client, owner):
    res = _delete(client)
    assert res.status_code == 200
    assert "deleted" in res.get_json()["message"].lower()
    assert _user_id(app, owner["username"]) is None
    assert client.get("/api/auth/me").status_code == 401


def test_cannot_log_in_after_delete(app, client, owner):
    assert _delete(client).status_code == 200
    fresh = app.test_client()
    for identifier in (owner["username"], owner["email"]):
        res = fresh.post(
            "/api/auth/login", json={"identifier": identifier, "password": PASSWORD}
        )
        assert res.status_code != 200


def test_delete_removes_owned_data(app, client, owner, test_trip, test_invitee_user):
    uid = _user_id(app, owner["username"])
    other_id = test_invitee_user["id"]

    with app.app_context():
        db.session.add(
            Activity(
                trip_id=test_trip,
                title="Hike",
                date=date(2027, 1, 2),
                start_time=time(9, 0),
                end_time=time(11, 0),
                location="Trail",
            )
        )
        db.session.add(WishlistItem(user_id=uid, destination="Kyoto"))
        db.session.add(Organization(title="Club", about="About", owner_id=uid))
        db.session.add(TripInvitation(trip_id=test_trip, invitee_id=other_id))
        db.session.add(TripParticipant(trip_id=test_trip, user_id=other_id))
        db.session.commit()

    assert _delete(client).status_code == 200

    with app.app_context():
        assert not db.session.execute(select(Trip).where(Trip.owner_id == uid)).first()
        assert not db.session.execute(
            select(Activity).where(Activity.trip_id == test_trip)
        ).first()
        assert not db.session.execute(
            select(WishlistItem).where(WishlistItem.user_id == uid)
        ).first()
        assert not db.session.execute(
            select(Organization).where(Organization.owner_id == uid)
        ).first()
        assert not db.session.execute(
            select(TripInvitation).where(TripInvitation.trip_id == test_trip)
        ).first()
        assert not db.session.execute(
            select(TripParticipant).where(TripParticipant.trip_id == test_trip)
        ).first()


def test_delete_removes_username_links_on_other_trips(app, client, diff_client, owner):
    res = diff_client.post(
        "/api/trips",
        json={"title": "Other", "start_date": "2027-02-01", "end_date": "2027-02-05"},
    )
    other_trip = res.get_json()["id"]
    uid = _user_id(app, owner["username"])
    name = owner["username"]
    with app.app_context():
        db.session.add(TripParticipant(trip_id=other_trip, user_id=uid))
        db.session.add(TripInvitation(trip_id=other_trip, invitee_id=uid))
        db.session.add(
            FriendRequest(requester_username=name, requestee_username="s7_diff")
        )
        db.session.add(
            FriendRequest(requester_username="s7_diff", requestee_username=name)
        )
        db.session.commit()

    assert _delete(client).status_code == 200

    with app.app_context():
        assert not db.session.execute(
            select(TripParticipant).where(TripParticipant.user_id == uid)
        ).first()
        assert not db.session.execute(
            select(TripInvitation).where(TripInvitation.invitee_id == uid)
        ).first()
        assert not db.session.execute(
            select(FriendRequest).where(
                (FriendRequest.requester_username == name)
                | (FriendRequest.requestee_username == name)
            )
        ).first()
        # The other user's trip must be untouched
        assert db.session.get(Trip, other_trip) is not None


def test_delete_lowers_org_member_count(client, member_client, open_organization):
    """When a member deletes their account, the org member count goes down."""
    assert member_client.post(f"/api/orgs/{open_organization}/join").status_code == 200
    res = client.get(f"/api/orgs/{open_organization}")
    assert res.get_json()["member_count"] == 2

    assert _delete(member_client).status_code == 200
    data = client.get(f"/api/orgs/{open_organization}").get_json()
    assert data["members"] == []
    assert data["member_count"] == 1


def test_delete_owner_account_with_org(client, open_organization):
    """Deleting an account that owns an organization still works."""
    assert _delete(client).status_code == 200
