"""Notification helpers for in-app alerts."""

from datetime import datetime, timezone

from sqlalchemy import select

from extensions import db
from models import Notification, Organization, Trip, TripParticipant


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


def notify_itinerary_modified(
    trip: Trip,
    activity_title: str,
    actor_id: int,
    actor_name: str,
    action: str,
) -> None:
    """Stage notifications for all trip members except the actor. Caller commits.

    action must be one of "create", "update", or "delete".
    """
    participant_ids = (
        db.session.execute(
            select(TripParticipant.user_id).where(TripParticipant.trip_id == trip.id)
        )
        .scalars()
        .all()
    )
    recipients = {trip.owner_id} | set(participant_ids)
    recipients.discard(actor_id)
    if not recipients:
        return
    if action == "create":
        msg = f'{actor_name} added "{activity_title}" to "{trip.title}"'
    elif action == "update":
        msg = f'{actor_name} updated "{activity_title}" in "{trip.title}"'
    else:
        msg = f'{actor_name} removed "{activity_title}" from "{trip.title}"'
    for uid in recipients:
        db.session.add(_notif(uid, msg))


def notify_over_budget(trip_id: int, triggered_by_user_id: int) -> None:
    """Create Notification rows when cumulative expenses first exceed the trip budget.

    Notifies the trip owner and all accepted TripParticipants, excluding the
    user whose action caused the transition. Participates in the caller's open
    transaction — the caller commits; this function does not.
    """
    trip = db.session.get(Trip, trip_id)
    if trip is None:
        return

    message = f'"{trip.title}" has exceeded its budget'

    participant_ids = (
        db.session.execute(
            select(TripParticipant.user_id).where(TripParticipant.trip_id == trip_id)
        )
        .scalars()
        .all()
    )

    recipient_ids = {trip.owner_id} | set(participant_ids)
    recipient_ids.discard(triggered_by_user_id)

    now = datetime.now(timezone.utc)
    db.session.add_all(
        [
            Notification(
                user_id=uid,
                message=message,
                is_read=False,
                created_at=now,
            )
            for uid in recipient_ids
        ]
    )
