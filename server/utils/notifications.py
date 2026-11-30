"""Notification helpers for in-app alerts."""

from datetime import datetime, timezone

from sqlalchemy import select

from extensions import db
from models import Notification, Trip, TripParticipant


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
