"""Tests for in-app notification triggers (Stories #40+41, Gantt Task 3).

Covers friend requests, trip invitations, direct participant adds, and
organization invitations. Itinerary-modification triggers belong to Task 4.
"""

import pytest
from sqlalchemy import delete, or_, select

from extensions import db
from models import (
    Notification,
    Trip,
    TripAvailability,
    TripInvitation,
    TripParticipant,
    User,
)
from models.friend_request import FriendRequest

_SENDER = "nt40_sender"
_RECIPIENT = "nt40_recipient"


# ---------------------------------------------------------------------------
# Module-level helpers
# ---------------------------------------------------------------------------


def _signup(client, username, email, display_name=None):
    res = client.post(
        "/api/auth/signup",
        json={
            "username": username,
            "display_name": display_name or f"NT40 {username}",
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


def _create_trip(owner_client, title="NT40 Test Trip"):
    res = owner_client.post(
        "/api/trips",
        json={"title": title, "start_date": "2027-06-01", "end_date": "2027-06-10"},
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()["id"]


def _create_org(owner_client, title="NT40 Test Org"):
    res = owner_client.post(
        "/api/orgs",
        json={
            "title": title,
            "about": "Notification trigger test org",
            "is_public": True,
            "member_limit": 10,
            "request_to_join": True,
        },
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()["id"]


def _delete_user(app, username):
    """Remove a test user and all data hanging off them."""
    with app.app_context():
        user = db.session.execute(
            select(User).where(User.username == username)
        ).scalar()
        if user is None:
            return

        db.session.execute(delete(Notification).where(Notification.user_id == user.id))
        db.session.execute(
            delete(FriendRequest).where(
                or_(
                    FriendRequest.requester_username == username,
                    FriendRequest.requestee_username == username,
                )
            )
        )
        db.session.execute(
            delete(TripInvitation).where(TripInvitation.invitee_id == user.id)
        )
        db.session.execute(
            delete(TripParticipant).where(TripParticipant.user_id == user.id)
        )
        db.session.execute(
            delete(TripAvailability).where(TripAvailability.user_id == user.id)
        )

        trip_ids = (
            db.session.execute(select(Trip.id).where(Trip.owner_id == user.id))
            .scalars()
            .all()
        )
        if trip_ids:
            db.session.execute(
                delete(TripParticipant).where(TripParticipant.trip_id.in_(trip_ids))
            )
            db.session.execute(
                delete(TripInvitation).where(TripInvitation.trip_id.in_(trip_ids))
            )
            db.session.execute(
                delete(TripAvailability).where(TripAvailability.trip_id.in_(trip_ids))
            )
            db.session.execute(delete(Trip).where(Trip.id.in_(trip_ids)))

        # Org deletion cascades to org_members, org_invitations, join_requests
        # via organization_id ON DELETE CASCADE FKs.
        db.session.execute(delete(User).where(User.id == user.id))
        db.session.commit()


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def sender(app):
    _delete_user(app, _SENDER)
    c = app.test_client()
    data = _signup(c, _SENDER, "nt40sender@coord.test", "NT40 Sender")
    yield c, data
    _delete_user(app, _SENDER)


@pytest.fixture()
def recipient(app):
    _delete_user(app, _RECIPIENT)
    c = app.test_client()
    data = _signup(c, _RECIPIENT, "nt40recipient@coord.test", "NT40 Recipient")
    yield c, data
    _delete_user(app, _RECIPIENT)


# ---------------------------------------------------------------------------
# Friend request notifications
# ---------------------------------------------------------------------------


class TestFriendRequestNotification:
    def test_requestee_notified_on_send(self, sender, recipient):
        """Requestee receives a notification when a friend request is sent."""
        sender_c, _ = sender
        recipient_c, recipient_data = recipient

        res = sender_c.post(
            "/api/friend-requests",
            json={"requestee_username": recipient_data["username"]},
        )
        assert res.status_code == 201

        notifs = _get_notifs(recipient_c)
        assert any("friend request" in n["message"].lower() for n in notifs)

    def test_sender_not_notified(self, sender, recipient):
        """Sender does not receive a notification for their own friend request."""
        sender_c, _ = sender
        _, recipient_data = recipient

        sender_c.post(
            "/api/friend-requests",
            json={"requestee_username": recipient_data["username"]},
        )

        notifs = _get_notifs(sender_c)
        assert not any("friend request" in n["message"].lower() for n in notifs)

    def test_no_notification_when_request_fails(self, sender, recipient):
        """A rejected (404) friend request does not create a notification."""
        sender_c, _ = sender
        recipient_c, _ = recipient

        res = sender_c.post(
            "/api/friend-requests",
            json={"requestee_username": "nt40_does_not_exist"},
        )
        assert res.status_code == 404

        assert _get_notifs(recipient_c) == []

    def test_no_duplicate_notification_on_repeated_request(self, sender, recipient):
        """A duplicate friend request (409) does not create a second notification."""
        sender_c, _ = sender
        recipient_c, recipient_data = recipient

        sender_c.post(
            "/api/friend-requests",
            json={"requestee_username": recipient_data["username"]},
        )
        res = sender_c.post(
            "/api/friend-requests",
            json={"requestee_username": recipient_data["username"]},
        )
        assert res.status_code == 409

        fr_notifs = [
            n
            for n in _get_notifs(recipient_c)
            if "friend request" in n["message"].lower()
        ]
        assert len(fr_notifs) == 1


# ---------------------------------------------------------------------------
# Trip invitation notifications
# ---------------------------------------------------------------------------


class TestTripInvitationNotification:
    def test_invitee_notified_on_invitation(self, sender, recipient):
        """Invitee receives a notification containing the trip title."""
        sender_c, _ = sender
        recipient_c, recipient_data = recipient
        trip_id = _create_trip(sender_c)

        res = sender_c.post(
            f"/api/trips/{trip_id}/invitations",
            json={"username": recipient_data["username"]},
        )
        assert res.status_code == 201

        notifs = _get_notifs(recipient_c)
        assert any(
            "invited" in n["message"].lower() and "NT40 Test Trip" in n["message"]
            for n in notifs
        )

    def test_owner_not_notified(self, sender, recipient):
        """Trip owner does not receive a notification when they send an invitation."""
        sender_c, _ = sender
        _, recipient_data = recipient
        trip_id = _create_trip(sender_c)

        sender_c.post(
            f"/api/trips/{trip_id}/invitations",
            json={"username": recipient_data["username"]},
        )

        notifs = _get_notifs(sender_c)
        assert not any("invited" in n["message"].lower() for n in notifs)

    def test_no_duplicate_notification_on_repeated_invite(self, sender, recipient):
        """A duplicate invitation (409) does not create a second notification."""
        sender_c, _ = sender
        recipient_c, recipient_data = recipient
        trip_id = _create_trip(sender_c)

        sender_c.post(
            f"/api/trips/{trip_id}/invitations",
            json={"username": recipient_data["username"]},
        )
        res = sender_c.post(
            f"/api/trips/{trip_id}/invitations",
            json={"username": recipient_data["username"]},
        )
        assert res.status_code == 409

        invite_notifs = [
            n for n in _get_notifs(recipient_c) if "invited" in n["message"].lower()
        ]
        assert len(invite_notifs) == 1


# ---------------------------------------------------------------------------
# Direct participant-added notifications (itinerary shared)
# ---------------------------------------------------------------------------


class TestTripParticipantAddedNotification:
    def test_participant_notified_on_add(self, sender, recipient):
        """Newly added participant receives a notification containing the trip title."""
        sender_c, _ = sender
        recipient_c, recipient_data = recipient
        trip_id = _create_trip(sender_c, title="NT40 Shared Trip")

        res = sender_c.post(
            f"/api/trips/{trip_id}/participants",
            json={"username": recipient_data["username"]},
        )
        assert res.status_code == 201

        notifs = _get_notifs(recipient_c)
        assert any(
            "added" in n["message"].lower() and "NT40 Shared Trip" in n["message"]
            for n in notifs
        )

    def test_owner_not_notified_on_add(self, sender, recipient):
        """Owner does not receive a notification when they add a participant."""
        sender_c, _ = sender
        _, recipient_data = recipient
        trip_id = _create_trip(sender_c, title="NT40 Shared Trip")

        sender_c.post(
            f"/api/trips/{trip_id}/participants",
            json={"username": recipient_data["username"]},
        )

        notifs = _get_notifs(sender_c)
        assert not any("added" in n["message"].lower() for n in notifs)

    def test_no_duplicate_notification_on_repeated_add(self, sender, recipient):
        """A duplicate participant add (409) does not create a second notification."""
        sender_c, _ = sender
        recipient_c, recipient_data = recipient
        trip_id = _create_trip(sender_c, title="NT40 Shared Trip")

        sender_c.post(
            f"/api/trips/{trip_id}/participants",
            json={"username": recipient_data["username"]},
        )
        res = sender_c.post(
            f"/api/trips/{trip_id}/participants",
            json={"username": recipient_data["username"]},
        )
        assert res.status_code == 409

        added_notifs = [
            n for n in _get_notifs(recipient_c) if "added" in n["message"].lower()
        ]
        assert len(added_notifs) == 1


# ---------------------------------------------------------------------------
# Organization invitation notifications
# ---------------------------------------------------------------------------


class TestOrgInvitationNotification:
    def test_invitee_notified_on_org_invite(self, sender, recipient):
        """Invitee receives a notification containing the organization title."""
        sender_c, _ = sender
        recipient_c, recipient_data = recipient
        org_id = _create_org(sender_c)

        res = sender_c.post(
            f"/api/orgs/{org_id}/invite",
            json={"username": recipient_data["username"]},
        )
        assert res.status_code == 201

        notifs = _get_notifs(recipient_c)
        assert any(
            "invited" in n["message"].lower() and "NT40 Test Org" in n["message"]
            for n in notifs
        )

    def test_inviter_not_notified(self, sender, recipient):
        """Org owner does not receive a notification when sending an invite."""
        sender_c, _ = sender
        _, recipient_data = recipient
        org_id = _create_org(sender_c)

        sender_c.post(
            f"/api/orgs/{org_id}/invite",
            json={"username": recipient_data["username"]},
        )

        notifs = _get_notifs(sender_c)
        assert not any("invited" in n["message"].lower() for n in notifs)

    def test_no_duplicate_notification_on_repeated_org_invite(self, sender, recipient):
        """A duplicate org invitation (400) does not create a second notification."""
        sender_c, _ = sender
        recipient_c, recipient_data = recipient
        org_id = _create_org(sender_c)

        sender_c.post(
            f"/api/orgs/{org_id}/invite",
            json={"username": recipient_data["username"]},
        )
        res = sender_c.post(
            f"/api/orgs/{org_id}/invite",
            json={"username": recipient_data["username"]},
        )
        assert res.status_code == 400

        org_invite_notifs = [
            n for n in _get_notifs(recipient_c) if "invited" in n["message"].lower()
        ]
        assert len(org_invite_notifs) == 1
