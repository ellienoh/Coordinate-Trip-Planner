"""Notification helpers for in-app alerts."""

import logging
import os
from datetime import datetime, timezone

from sqlalchemy import event, select

from extensions import db
from models import Notification, Organization, Trip, TripParticipant, User
from utils.email_sender import send_email

logger = logging.getLogger(__name__)

NOTIF_PREFERENCE_OPTIONS = ("site", "email", "both")


# ---------------------------------------------------------------------------
# Post-commit email dispatch
# ---------------------------------------------------------------------------


@event.listens_for(db.session, "after_commit")
def _fire_pending_emails(session) -> None:
    """Send queued notification emails after a successful DB commit."""
    emails = session.info.pop("pending_emails", [])
    for to_address, subject, body in emails:
        try:
            send_email(to_address, subject, body)
        except Exception:
            logger.exception("Notification email could not be delivered")


@event.listens_for(db.session, "after_rollback")
def _clear_pending_emails(session) -> None:
    """Discard queued emails when a transaction is explicitly rolled back."""
    session.info.pop("pending_emails", None)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _notif(
    user_id: int,
    message: str,
    link: str | None = None,
    is_silent: bool = False,
) -> Notification:
    return Notification(
        user_id=user_id,
        message=message,
        link=link,
        is_read=False,
        is_silent=is_silent,
        created_at=datetime.now(timezone.utc),
    )


def _queue_email(to_address: str, subject: str, body: str) -> None:
    """Append an email to the session's pending dispatch list."""
    db.session.info.setdefault("pending_emails", []).append((to_address, subject, body))


def _dispatch(
    user_id: int,
    message: str,
    pref: str,
    to_email: str,
    link: str | None = None,
) -> None:
    """Stage an in-app notification and/or queue an email per the user's preference.

    pref must be one of NOTIF_PREFERENCE_OPTIONS.
    Caller is responsible for committing the session.
    """
    if pref in ("site", "both"):
        db.session.add(_notif(user_id, message, link=link))
    if pref in ("email", "both"):
        frontend_base = os.environ.get("FRONTEND_BASE_URL", "http://localhost:5173")
        body = f"{message}\n\nVisit Coordinate: {frontend_base}"
        _queue_email(to_email, f"Coordinate: {message}", body)


# ---------------------------------------------------------------------------
# Public notification helpers — caller commits
# ---------------------------------------------------------------------------


def notify_friend_request(sender_display_name: str, requestee_id: int) -> None:
    """Stage a notification for a new friend request. Caller commits."""
    recipient = db.session.get(User, requestee_id)
    if recipient is None:
        return
    msg = f"{sender_display_name} sent you a friend request"
    _dispatch(
        requestee_id, msg, recipient.notif_preference, recipient.email, link="/friends"
    )


def notify_trip_invitation(trip_id: int, invitee_id: int) -> None:
    """Stage a notification for a new trip invitation. Caller commits."""
    trip = db.session.get(Trip, trip_id)
    if trip is None:
        return
    invitee = db.session.get(User, invitee_id)
    if invitee is None:
        return
    msg = f'You were invited to join the trip "{trip.title}"'
    _dispatch(
        invitee_id,
        msg,
        invitee.notif_preference,
        invitee.email,
        link=f"/trips/{trip_id}",
    )


def notify_trip_participant_added(trip_id: int, participant_id: int) -> None:
    """Stage a notification when a user is directly added to a trip. Caller commits."""
    trip = db.session.get(Trip, trip_id)
    if trip is None:
        return
    participant = db.session.get(User, participant_id)
    if participant is None:
        return
    msg = f'You were added to the trip "{trip.title}"'
    _dispatch(
        participant_id,
        msg,
        participant.notif_preference,
        participant.email,
        link=f"/trips/{trip_id}",
    )


def notify_org_invitation(org_id: int, invitee_id: int) -> None:
    """Stage a notification for a new organization invitation. Caller commits."""
    org = db.session.get(Organization, org_id)
    if org is None:
        return
    invitee = db.session.get(User, invitee_id)
    if invitee is None:
        return
    msg = f'You were invited to join the organization "{org.title}"'
    _dispatch(invitee_id, msg, invitee.notif_preference, invitee.email, link="/my-orgs")


def notify_shared_itinerary(
    trip_id: int,
    sharer_name: str,
    recipient_ids: list[int],
) -> None:
    """Stage notifications when a trip itinerary is shared in a chat. Caller commits.

    recipient_ids must already exclude the sharer and be deduplicated.
    """
    if not recipient_ids:
        return
    trip = db.session.get(Trip, trip_id)
    if trip is None:
        return
    msg = f'{sharer_name} shared the itinerary for "{trip.title}" with you'
    recipient_users = (
        db.session.execute(select(User).where(User.id.in_(recipient_ids)))
        .scalars()
        .all()
    )
    for user in recipient_users:
        _dispatch(
            user.id,
            msg,
            user.notif_preference,
            user.email,
            link=f"/trips/{trip_id}/itinerary",
        )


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
    recipient_ids = ({trip.owner_id} | set(participant_ids)) - {actor_id}
    if not recipient_ids:
        return
    if action == "create":
        msg = f'{actor_name} added "{activity_title}" to "{trip.title}"'
    elif action == "update":
        msg = f'{actor_name} updated "{activity_title}" in "{trip.title}"'
    else:
        msg = f'{actor_name} removed "{activity_title}" from "{trip.title}"'
    recipient_users = (
        db.session.execute(select(User).where(User.id.in_(recipient_ids)))
        .scalars()
        .all()
    )
    for user in recipient_users:
        _dispatch(
            user.id,
            msg,
            user.notif_preference,
            user.email,
            link=f"/trips/{trip.id}/itinerary",
        )


def notify_mention(user_id: int, message: str, link: str) -> None:
    """Stage a mention notification, always creating a Notification row for dedup.

    For email-only recipients the row is marked is_silent=True so it does not
    appear in the notification center or unread count — it exists solely as a
    dedup anchor that makes repeated calls for the same message_id idempotent.
    For site/both recipients _dispatch handles the row normally.
    Caller commits.
    """
    recipient = db.session.get(User, user_id)
    if recipient is None:
        return
    pref = recipient.notif_preference
    if pref == "email":
        db.session.add(_notif(user_id, message, link=link, is_silent=True))
        frontend_base = os.environ.get("FRONTEND_BASE_URL", "http://localhost:5173")
        body = f"{message}\n\nVisit Coordinate: {frontend_base}"
        _queue_email(recipient.email, f"Coordinate: {message}", body)
    else:
        _dispatch(user_id, message, pref, recipient.email, link=link)


def notify_over_budget(trip_id: int, triggered_by_user_id: int) -> None:
    """Notify trip members when cumulative expenses first exceed the trip budget.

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

    recipient_ids = ({trip.owner_id} | set(participant_ids)) - {triggered_by_user_id}
    if not recipient_ids:
        return

    recipient_users = (
        db.session.execute(select(User).where(User.id.in_(recipient_ids)))
        .scalars()
        .all()
    )
    for user in recipient_users:
        _dispatch(
            user.id,
            message,
            user.notif_preference,
            user.email,
            link=f"/trips/{trip.id}/expenses",
        )
