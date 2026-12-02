# permissions.py
"""Trip access checks shared across route modules."""

from sqlalchemy import select

from extensions import db
from models import Trip, TripAccess, TripInvitation, TripParticipant
from models.organization import member_association_table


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


def has_org_trip_access(user_id: int, trip: Trip) -> bool:
    """Return whether an organization member may open an organization trip.

    Owners and organizers always can. Other members can unless the trip is
    restricted and they have not been granted access.
    """
    organization_id = trip.organization_id
    if organization_id is None or not is_org_member(organization_id, user_id):
        return False
    if not trip.is_restricted:
        return True
    if is_org_organizer_owner(organization_id, user_id):
        return True
    return (
        db.session.execute(
            select(TripAccess.id).where(
                TripAccess.trip_id == trip.id, TripAccess.user_id == user_id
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
    return (
        user_id == trip.owner_id
        or is_trip_participant(trip.id, user_id)
        or has_pending_invitation(trip.id, user_id)
        or (is_organization_trip(trip) and has_org_trip_access(user_id, trip))
    )


def is_organization_trip(trip: Trip) -> bool:
    """Return whether a trip is shared with at least one organization."""
    return trip.organization_id is not None


def can_manage_trip(user_id: int, trip: Trip) -> bool:
    """Return whether a user can edit, archive, or delete a trip."""
    organization_id = trip.organization_id
    if organization_id is None:
        return user_id == trip.owner_id
    if trip.is_archived:
        return False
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
