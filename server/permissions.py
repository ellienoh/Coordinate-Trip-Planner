# permissions.py
"""Trip access checks shared across route modules."""

from sqlalchemy import select

from extensions import db
from models import Trip, TripInvitation, TripParticipant


def is_trip_participant(trip_id: int, user_id: int) -> bool:
    return (
        db.session.execute(
            select(TripParticipant.id).where(
                TripParticipant.trip_id == trip_id,
                TripParticipant.user_id == user_id,
            )
        ).first()
        is not None
    )


def has_pending_invitation(trip_id: int, user_id: int) -> bool:
    return (
        db.session.execute(
            select(TripInvitation.id).where(
                TripInvitation.trip_id == trip_id,
                TripInvitation.invitee_id == user_id,
                TripInvitation.status == "pending",
            )
        ).first()
        is not None
    )


def can_view_trip(user_id: int, trip: Trip) -> bool:
    """Owner, participants, and pending invitees can view a trip."""
    return (
        user_id == trip.owner_id
        or is_trip_participant(trip.id, user_id)
        or has_pending_invitation(trip.id, user_id)
    )


def can_edit_trip(user_id: int, trip: Trip) -> bool:
    if user_id == trip.owner_id:
        return True
    participant = db.session.execute(
        select(TripParticipant).where(
            TripParticipant.trip_id == trip.id,
            TripParticipant.user_id == user_id,
        )
    ).scalar_one_or_none()
    return participant is not None and participant.can_edit
