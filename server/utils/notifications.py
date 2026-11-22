"""Notification helpers for in-app alerts."""

from datetime import datetime, timezone

from extensions import db
from models import Notification, Organization, Trip


def _notif(user_id: int, message: str) -> Notification:
    return Notification(
        user_id=user_id,
        message=message,
        is_read=False,
        created_at=datetime.now(timezone.utc),
    )


def notify_friend_request(sender_display_name: str, requestee_id: int) -> None:
    """Stage a notification for a new friend request. Caller commits."""
    msg = f"{sender_display_name} sent you a friend request"
    db.session.add(_notif(requestee_id, msg))


def notify_trip_invitation(trip_id: int, invitee_id: int) -> None:
    """Stage a notification for a new trip invitation. Caller commits."""
    trip = db.session.get(Trip, trip_id)
    if trip is None:
        return
    msg = f'You were invited to join the trip "{trip.title}"'
    db.session.add(_notif(invitee_id, msg))


def notify_trip_participant_added(trip_id: int, participant_id: int) -> None:
    """Stage a notification when a user is directly added to a trip. Caller commits."""
    trip = db.session.get(Trip, trip_id)
    if trip is None:
        return
    msg = f'You were added to the trip "{trip.title}"'
    db.session.add(_notif(participant_id, msg))


def notify_org_invitation(org_id: int, invitee_id: int) -> None:
    """Stage a notification for a new organization invitation. Caller commits."""
    org = db.session.get(Organization, org_id)
    if org is None:
        return
    msg = f'You were invited to join the organization "{org.title}"'
    db.session.add(_notif(invitee_id, msg))
