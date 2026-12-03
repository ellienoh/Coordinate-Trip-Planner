"""Tests for itinerary modification notification triggers (Story #41, Gantt Task 4).

Covers activity create, update, delete, recipient scoping, and negative cases.
"""

import pytest
from sqlalchemy import delete, select

from extensions import db
from models import (
    Notification,
    User,
)

_OWNER_UN = "nt41_owner"
_PART_UN = "nt41_part"
_PENDING_UN = "nt41_pending"

_ACT_TITLE = "NT41 Hike"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _signup(client, username, email, display=None):
    res = client.post(
        "/api/auth/signup",
        json={
            "username": username,
            "display_name": display or f"NT41 {username}",
            "email": email,
            "password": "TestPass123!",
        },
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()


def _get_notifs(client):
    res = client.get("/api/notifs")
    assert res.status_code == 200
    data = res.get_json()
    return data["read"] + data["not_read"]


def _notif_messages(client):
    return {n["message"] for n in _get_notifs(client)}


def _delete_nt41_user(app, username):
    """Remove a test user, cleaning up notification rows that have no DB CASCADE."""
    with app.app_context():
        user = db.session.execute(
            select(User).where(User.username == username)
        ).scalar()
        if user is None:
            return
        db.session.execute(delete(Notification).where(Notification.user_id == user.id))
        db.session.execute(delete(User).where(User.id == user.id))
        db.session.commit()


def _create_activity(client, trip_id, title=_ACT_TITLE):
    res = client.post(
        f"/api/trips/{trip_id}/activities",
        json={"title": title, "date": "2027-07-03"},
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()["id"]


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def owner(app):
    _delete_nt41_user(app, _OWNER_UN)
    c = app.test_client()
    _signup(c, _OWNER_UN, "nt41owner@coord.test", "NT41 Owner")
    yield c
    _delete_nt41_user(app, _OWNER_UN)


@pytest.fixture()
def shared_trip(owner):
    res = owner.post(
        "/api/trips",
        json={
            "title": "NT41 Test Trip",
            "start_date": "2027-07-01",
            "end_date": "2027-07-10",
        },
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()["id"]


@pytest.fixture()
def participant(app, owner, shared_trip):
    _delete_nt41_user(app, _PART_UN)
    c = app.test_client()
    _signup(c, _PART_UN, "nt41part@coord.test", "NT41 Participant")
    res = owner.post(
        f"/api/trips/{shared_trip}/participants",
        json={"username": _PART_UN},
    )
    assert res.status_code == 201, res.get_json()
    res = owner.patch(
        f"/api/trips/{shared_trip}/participants/{_PART_UN}",
        json={"can_edit": True},
    )
    assert res.status_code == 200, res.get_json()
    yield c
    _delete_nt41_user(app, _PART_UN)


@pytest.fixture()
def pending_invitee(app, owner, shared_trip):
    _delete_nt41_user(app, _PENDING_UN)
    c = app.test_client()
    _signup(c, _PENDING_UN, "nt41pending@coord.test", "NT41 Pending")
    res = owner.post(
        f"/api/trips/{shared_trip}/invitations",
        json={"username": _PENDING_UN},
    )
    assert res.status_code == 201, res.get_json()
    yield c
    _delete_nt41_user(app, _PENDING_UN)


# ---------------------------------------------------------------------------
# Create-activity notifications
# ---------------------------------------------------------------------------


class TestCreateActivityNotification:
    def test_participant_create_notifies_owner(self, owner, shared_trip, participant):
        """Owner receives a notification when a participant creates an activity."""
        before = _notif_messages(owner)
        _create_activity(participant, shared_trip)
        after = _notif_messages(owner)
        assert any(_ACT_TITLE in msg for msg in after - before)

    def test_owner_create_notifies_participant(self, owner, shared_trip, participant):
        """Participant receives a notification when the owner creates an activity."""
        before = _notif_messages(participant)
        _create_activity(owner, shared_trip)
        after = _notif_messages(participant)
        assert any(_ACT_TITLE in msg for msg in after - before)

    def test_actor_not_self_notified_on_create(self, owner, shared_trip, participant):
        """The user who creates the activity is NOT notified."""
        before = _notif_messages(participant)
        _create_activity(participant, shared_trip)
        after = _notif_messages(participant)
        assert not any(_ACT_TITLE in msg for msg in after - before)

    def test_solo_trip_no_notification_on_create(self, owner, app):
        """Creating an activity on a trip with no participants fires no notification."""
        trip_res = owner.post(
            "/api/trips",
            json={
                "title": "NT41 Solo Trip",
                "start_date": "2027-08-01",
                "end_date": "2027-08-05",
            },
        )
        assert trip_res.status_code == 201
        solo_id = trip_res.get_json()["id"]
        before = _notif_messages(owner)
        _create_activity(owner, solo_id)
        after = _notif_messages(owner)
        assert after == before

    def test_pending_invitee_not_notified_on_create(
        self, owner, shared_trip, participant, pending_invitee
    ):
        """A user with only a pending invitation is NOT notified."""
        before = _notif_messages(pending_invitee)
        _create_activity(participant, shared_trip)
        after = _notif_messages(pending_invitee)
        assert not any(_ACT_TITLE in msg for msg in after - before)


# ---------------------------------------------------------------------------
# Update-activity notifications
# ---------------------------------------------------------------------------


class TestUpdateActivityNotification:
    def test_participant_update_notifies_owner(self, owner, shared_trip, participant):
        """Owner receives a notification when a participant updates an activity."""
        act_id = _create_activity(owner, shared_trip)
        before = _notif_messages(owner)
        res = participant.patch(
            f"/api/trips/{shared_trip}/activities/{act_id}",
            json={"title": "NT41 Hike Updated"},
        )
        assert res.status_code == 200
        after = _notif_messages(owner)
        assert any("updated" in msg.lower() for msg in after - before)

    def test_actor_not_self_notified_on_update(self, owner, shared_trip, participant):
        """The user who updates the activity is NOT notified."""
        act_id = _create_activity(owner, shared_trip)
        before = _notif_messages(participant)
        participant.patch(
            f"/api/trips/{shared_trip}/activities/{act_id}",
            json={"title": "NT41 Hike Updated"},
        )
        after = _notif_messages(participant)
        assert not any("updated" in msg.lower() for msg in after - before)

    def test_no_notification_on_no_change_update(self, owner, shared_trip, participant):
        """An empty PATCH body that changes nothing does not create notifications."""
        act_id = _create_activity(owner, shared_trip)
        before = _notif_messages(owner)
        res = participant.patch(
            f"/api/trips/{shared_trip}/activities/{act_id}",
            json={},
        )
        assert res.status_code == 200
        assert _notif_messages(owner) == before

    def test_note_update_notifies_other_members(self, owner, shared_trip, participant):
        """Setting a note via the note endpoint notifies other trip members."""
        act_id = _create_activity(owner, shared_trip)
        before = _notif_messages(owner)
        res = participant.patch(
            f"/api/trips/{shared_trip}/activities/{act_id}/note",
            json={"note": "Bring sunscreen"},
        )
        assert res.status_code == 200
        after = _notif_messages(owner)
        assert any("updated" in msg.lower() for msg in after - before)


# ---------------------------------------------------------------------------
# Delete-activity notifications
# ---------------------------------------------------------------------------


class TestDeleteActivityNotification:
    def test_participant_delete_notifies_owner(self, owner, shared_trip, participant):
        """Owner receives a notification when a participant deletes an activity."""
        act_id = _create_activity(owner, shared_trip)
        before = _notif_messages(owner)
        res = participant.delete(f"/api/trips/{shared_trip}/activities/{act_id}")
        assert res.status_code == 200
        after = _notif_messages(owner)
        assert any(_ACT_TITLE in msg for msg in after - before)

    def test_actor_not_self_notified_on_delete(self, owner, shared_trip, participant):
        """The user who deletes the activity is NOT notified."""
        act_id = _create_activity(owner, shared_trip)
        before = _notif_messages(participant)
        participant.delete(f"/api/trips/{shared_trip}/activities/{act_id}")
        after = _notif_messages(participant)
        assert not any(_ACT_TITLE in msg for msg in after - before)

    def test_no_notification_on_failed_delete(self, owner, shared_trip, participant):
        """A 404 delete does not create any notifications."""
        before = _notif_messages(owner)
        res = participant.delete(f"/api/trips/{shared_trip}/activities/999999")
        assert res.status_code == 404
        assert _notif_messages(owner) == before
