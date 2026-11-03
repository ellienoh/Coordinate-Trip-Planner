# permissions.py
"""Trip access checks shared across route modules."""

from sqlalchemy import select

from extensions import db
from models import Trip, TripInvitation, TripParticipant
from models.organization import (
    member_association_table,
    organization_trips_shared_table,
)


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


def is_org_member(organization_id: int, user_id: int) -> bool:
    return (
        db.session.execute(
            select(member_association_table.c.user_id).where(
                member_association_table.c.organization_id == organization_id,
                member_association_table.c.user_id == user_id,
            )
        ).first()
        is not None
    )


def is_org_organizer_owner(organization_id: int, user_id: int) -> bool:
    return (
        db.session.execute(
            select(member_association_table.c.user_id).where(
                member_association_table.c.organization_id == organization_id,
                member_association_table.c.user_id == user_id,
                member_association_table.c.role.in_(("owner", "organizer")),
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
    """Owner, participants, pending invitees, and organization members can view."""
    organization_id = db.session.execute(
        select(organization_trips_shared_table.c.organization_id).where(
            organization_trips_shared_table.c.trip_id == trip.id
        )
    ).scalar_one_or_none()
    return (
        user_id == trip.owner_id
        or is_trip_participant(trip.id, user_id)
        or has_pending_invitation(trip.id, user_id)
        or (is_organization_trip(trip) and is_org_member(organization_id, user_id))
    )


def is_organization_trip(trip: Trip) -> bool:
    """Return whether a trip is shared with at least one organization."""
    return (
        db.session.execute(
            select(organization_trips_shared_table.c.organization_id).where(
                organization_trips_shared_table.c.trip_id == trip.id
            )
        ).first()
        is not None
    )


def can_manage_trip(user_id: int, trip: Trip) -> bool:
    """Return whether a user can edit, archive, or delete a trip."""
    if trip.is_archived:
        return False
    organization_id = db.session.execute(
        select(organization_trips_shared_table.c.organization_id).where(
            organization_trips_shared_table.c.trip_id == trip.id
        )
    ).scalar_one_or_none()
    if organization_id is None:
        return user_id == trip.owner_id
    return is_org_organizer_owner(organization_id, user_id)


def can_edit_trip(user_id: int, trip: Trip) -> bool:
    if trip.is_archived:
        return False
    if is_organization_trip(trip):
        return can_manage_trip(user_id, trip)
    if user_id == trip.owner_id:
        return True
    participant = db.session.execute(
        select(TripParticipant).where(
            TripParticipant.trip_id == trip.id,
            TripParticipant.user_id == user_id,
        )
    ).scalar_one_or_none()
    return participant is not None and participant.can_edit
