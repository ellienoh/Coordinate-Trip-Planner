"""Trip, invitation, and participant routes."""

from datetime import datetime, timezone
from decimal import Decimal

from flask import Blueprint, g, jsonify, request
from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.orm import selectinload

from auth_utils import login_required
from extensions import db
from models import (
    Activity,
    Trip,
    TripAvailability,
    TripExpense,
    TripInvitation,
    TripParticipant,
    TripSuggestion,
    User,
    UserBlock,
)
from utils.notifications import (
    notify_over_budget,
    notify_trip_invitation,
    notify_trip_participant_added,
)
from utils.permissions import (
    can_edit_trip,
    can_manage_trip,
    can_view_trip,
    has_pending_invitation,
    is_trip_participant,
)
from utils.privacy import get_block_message

trips_bp = Blueprint("trips", __name__, url_prefix="/api/trips")

_MAX_SUGGESTION_NOTE = 2000


def trip_to_dict(trip: Trip) -> dict:
    """Return a trip as a JSON-friendly dictionary."""
    return {
        "id": trip.id,
        "title": trip.title,
        "start_date": trip.start_date.isoformat(),
        "end_date": trip.end_date.isoformat(),
        "budget": str(trip.budget) if trip.budget is not None else None,
        "participants_can_edit": trip.participants_can_edit,
        "is_public": trip.is_public,
        "owner_id": trip.owner_id,
        "created_at": trip.created_at.isoformat(),
        "is_archived": trip.is_archived,
    }


def get_user_by_username(username: str) -> User | None:
    return db.session.execute(
        select(User).where(User.username == username)
    ).scalar_one_or_none()


@trips_bp.post("")
@login_required
def create_trip():
    """Create and store a new trip."""
    user_id = g.current_user.id

    data = request.get_json(silent=True) or {}
    title = data.get("title", "").strip()
    start_date_str = data.get("start_date", "").strip()
    end_date_str = data.get("end_date", "").strip()
    budget = data.get("budget")
    participants_can_edit = bool(data.get("participants_can_edit", False))
    is_public = bool(data.get("is_public", False))

    if not title:
        return jsonify(error="title cannot be empty"), 400
    if not start_date_str:
        return jsonify(error="start_date cannot be empty"), 400
    if not end_date_str:
        return jsonify(error="end_date cannot be empty"), 400

    try:
        start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
        end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
    except ValueError:
        return jsonify(error="Invalid date format. Use YYYY-MM-DD."), 400

    if start_date > end_date:
        return jsonify(error="start_date cannot be after end_date"), 400

    trip = Trip(
        title=title,
        start_date=start_date,
        end_date=end_date,
        budget=budget,
        is_public=is_public,
        participants_can_edit=participants_can_edit,
        created_at=datetime.now(timezone.utc),
        owner_id=user_id,
    )
    db.session.add(trip)
    db.session.commit()

    return (
        jsonify(
            id=trip.id,
            title=trip.title,
            start_date=trip.start_date.isoformat(),
            end_date=trip.end_date.isoformat(),
            budget=str(trip.budget) if trip.budget is not None else None,
            participants_can_edit=trip.participants_can_edit,
            owner_id=trip.owner_id,
            created_at=trip.created_at,
            is_archived=trip.is_archived,
            is_public=trip.is_public,
        ),
        201,
    )


@trips_bp.get("")
@login_required
def list_my_trips():
    """Return the current user's trips, split into current and archived."""
    user_id = g.current_user.id

    is_member = (
        select(TripParticipant.id)
        .where(
            TripParticipant.trip_id == Trip.id,
            TripParticipant.user_id == user_id,
        )
        .exists()
    )

    def serialize(t):
        return dict(
            id=t.id,
            title=t.title,
            start_date=t.start_date.isoformat(),
            end_date=t.end_date.isoformat(),
            is_archived=t.is_archived,
            is_owner=t.owner_id == user_id,
            owner_username=t.owner.username,
            organization_id=t.organization_id,
            is_public=t.is_public,
        )

    def fetch(archived):
        rows = db.session.execute(
            select(Trip)
            .where(
                or_(Trip.owner_id == user_id, is_member),
                Trip.is_archived.is_(archived),
            )
            .options(selectinload(Trip.owner))
            .order_by(Trip.start_date)
        ).scalars()
        return [serialize(t) for t in rows]

    return jsonify(current=fetch(False), archived=fetch(True)), 200


@trips_bp.get("/<int:trip_id>")
@login_required
def get_trip(trip_id):
    """Return a trip by its ID. Owner, participants, and pending invitees may read."""
    trip = db.session.get(Trip, trip_id)
    if not trip:
        return jsonify(error="Trip not found"), 404

    if not can_view_trip(g.current_user.id, trip):
        return jsonify(error="Permission denied"), 403

    return jsonify(
        id=trip.id,
        title=trip.title,
        start_date=trip.start_date.isoformat(),
        end_date=trip.end_date.isoformat(),
        budget=str(trip.budget) if trip.budget is not None else None,
        participants_can_edit=trip.participants_can_edit,
        created_at=trip.created_at.isoformat(),
        owner_id=trip.owner_id,
        owner_username=trip.owner.username,
        is_archived=trip.is_archived,
        is_owner=g.current_user.id == trip.owner_id,
        can_edit=can_edit_trip(g.current_user.id, trip),
        is_public=trip.is_public,
        organization_id=trip.organization_id,
    ), 200


@trips_bp.post("/<int:trip_id>")
@login_required
def update_trip(trip_id):
    """Update a trip by its ID."""
    trip = db.session.get(Trip, trip_id)
    if not trip:
        return jsonify(error="Trip not found"), 404

    if not can_edit_trip(g.current_user.id, trip):
        return jsonify(error="Permission denied"), 403

    data = request.get_json(silent=True) or {}
    title = data.get("title", "").strip()
    destination = data.get("destination")
    if isinstance(destination, str):
        destination = destination.strip() or None
    start_date_str = data.get("start_date", "").strip()
    end_date_str = data.get("end_date", "").strip()

    if not title:
        return jsonify(error="title cannot be empty"), 400
    if not start_date_str:
        return jsonify(error="start_date cannot be empty"), 400
    if not end_date_str:
        return jsonify(error="end_date cannot be empty"), 400

    trip.title = title
    if "destination" in data:
        trip.destination = destination

    if start_date_str:
        try:
            trip.start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
        except ValueError:
            return jsonify(error="Invalid start_date format. Use YYYY-MM-DD."), 400
    if end_date_str:
        try:
            trip.end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
        except ValueError:
            return jsonify(error="Invalid end_date format. Use YYYY-MM-DD."), 400

    if trip.start_date > trip.end_date:
        return jsonify(error="start_date cannot be after end_date"), 400

    _notify_over_budget = False
    if "budget" in data:
        if g.current_user.id != trip.owner_id:
            return jsonify(error="Only the trip owner can update the budget"), 403
        new_budget = data.get("budget") or None
        if new_budget is not None:
            exp_sum = db.session.execute(
                select(func.sum(TripExpense.amount)).where(
                    TripExpense.trip_id == trip_id
                )
            ).scalar()
            total = Decimal(str(exp_sum)) if exp_sum else Decimal("0")
            old_b = Decimal(str(trip.budget)) if trip.budget is not None else None
            was_over = old_b is not None and total > old_b
            _notify_over_budget = not was_over and total > Decimal(str(new_budget))
        trip.budget = new_budget

    if "participants_can_edit" in data:
        if g.current_user.id != trip.owner_id:
            return jsonify(
                error="Only the trip owner can change participant permissions"
            ), 403
        trip.participants_can_edit = bool(data["participants_can_edit"])

    if _notify_over_budget:
        notify_over_budget(trip.id, g.current_user.id)
    if "is_public" in data:
        if g.current_user.id != trip.owner_id:
            return jsonify(error="Only the trip owner can change public settings"), 403
        trip.is_public = bool(data["is_public"])

    db.session.commit()

    return (
        jsonify(
            id=trip.id,
            title=trip.title,
            start_date=trip.start_date.isoformat(),
            end_date=trip.end_date.isoformat(),
            budget=str(trip.budget) if trip.budget is not None else None,
            participants_can_edit=trip.participants_can_edit,
            is_public=trip.is_public,
            created_at=trip.created_at.isoformat(),
        ),
        200,
    )


@trips_bp.delete("/<int:trip_id>")
@login_required
def delete_trip(trip_id):
    """Delete a trip by its ID."""
    trip = db.session.get(Trip, trip_id)
    if not trip:
        return jsonify(error="Trip not found"), 404

    if not can_manage_trip(g.current_user.id, trip):
        return jsonify(error="Permission denied"), 403

    db.session.delete(trip)
    db.session.commit()

    return jsonify(success=True), 200


@trips_bp.get("/search_public_trips")
@login_required
def get_public_trips():
    """Return public trips with an activity at the requested location."""
    location = request.args.get("location", "").strip()
    if not location:
        return jsonify(error="location is required"), 400

    date_filters = {}
    for parameter in ("start_date", "end_date"):
        value = request.args.get(parameter, "").strip()
        if not value:
            continue
        try:
            date_filters[parameter] = datetime.strptime(value, "%Y-%m-%d").date()
        except ValueError:
            return jsonify(error=f"Invalid {parameter} format. Use YYYY-MM-DD."), 400

    start_date = date_filters.get("start_date")
    end_date = date_filters.get("end_date")
    if start_date and end_date and start_date > end_date:
        return jsonify(error="start_date cannot be after end_date"), 400

    escaped_location = (
        location.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    )
    matching_activity = (
        select(Activity.id)
        .where(
            Activity.trip_id == Trip.id,
            Activity.location.ilike(f"%{escaped_location}%", escape="\\"),
        )
        .exists()
    )
    me_id = g.current_user.id
    not_blocked = (
        ~select(UserBlock.id)
        .where(
            or_(
                and_(
                    UserBlock.blocker_id == Trip.owner_id, UserBlock.blocked_id == me_id
                ),
                and_(
                    UserBlock.blocker_id == me_id, UserBlock.blocked_id == Trip.owner_id
                ),
            )
        )
        .exists()
    )

    filters = [Trip.is_public.is_(True), matching_activity, not_blocked]
    if start_date:
        filters.append(Trip.start_date >= start_date)
    if end_date:
        filters.append(Trip.end_date <= end_date)

    trips = (
        db.session.execute(
            select(Trip).where(*filters).order_by(Trip.start_date, Trip.id)
        )
        .scalars()
        .all()
    )
    return jsonify(
        trips=[
            {
                "id": trip.id,
                "title": trip.title,
                "owner_display_name": trip.owner.display_name,
                "owner_id": trip.owner_id,
                "owner_username": trip.owner.username,
                "start_date": trip.start_date.isoformat(),
                "end_date": trip.end_date.isoformat(),
            }
            for trip in trips
        ]
    ), 200


@trips_bp.post("/<int:trip_id>/archive")
@login_required
def toggle_archive_trip(trip_id):
    """Toggle the archive status of a trip by its ID."""
    trip = db.session.get(Trip, trip_id)
    if not trip:
        return jsonify(error="Trip not found"), 404

    if not can_manage_trip(g.current_user.id, trip):
        return jsonify(error="Permission denied"), 403

    trip.is_archived = not trip.is_archived
    db.session.commit()

    return jsonify(success=True), 200


@trips_bp.post("/<int:trip_id>/invitations")
@login_required
def create_trip_invitation(trip_id):
    """Create and store a new trip invitation. Only the trip owner may invite."""
    trip = db.session.get(Trip, trip_id)
    if trip is None:
        return jsonify(error="Trip not found"), 404

    if g.current_user.id != trip.owner_id:
        return jsonify(error="Permission denied"), 403

    data = request.get_json(silent=True) or {}
    invitee_username = data.get("username", "").strip()

    if not invitee_username:
        return jsonify(error="username is required"), 400

    invitee = get_user_by_username(invitee_username)
    if invitee is None:
        return (
            jsonify(error="No user with that name exists"),
            404,
        )

    if invitee.id == g.current_user.id:
        return jsonify(error="You cannot invite yourself to a trip."), 400

    if is_trip_participant(trip_id, invitee.id):
        return jsonify(error="This user is already a participant in this trip."), 409

    block_message = get_block_message(g.current_user.id, invitee.id)
    if block_message:
        return jsonify(error=block_message), 403
    if has_pending_invitation(trip_id, invitee.id):
        return (
            jsonify(error="A pending invitation for this user already exists"),
            409,
        )

    invitation = TripInvitation(trip_id=trip_id, invitee_id=invitee.id)
    db.session.add(invitation)
    notify_trip_invitation(trip_id, invitee.id)
    db.session.commit()

    return (
        jsonify(
            id=invitation.id,
            trip_id=invitation.trip_id,
            invitee_username=invitee.username,
            status=invitation.status,
        ),
        201,
    )


@trips_bp.post("/<int:trip_id>/participants")
@login_required
def add_trip_participant(trip_id):
    """Add a participant to a trip. Only the trip owner may do this directly."""
    trip = db.session.get(Trip, trip_id)
    if trip is None:
        return jsonify(error="Trip not found"), 404

    if g.current_user.id != trip.owner_id:
        return jsonify(error="Permission denied"), 403

    data = request.get_json(silent=True) or {}
    username = data.get("username", "").strip()

    if not username:
        return jsonify(error="username is required"), 400

    user = get_user_by_username(username)
    if user is None:
        return jsonify(error="No user with that name exists"), 404

    if user.id == trip.owner_id:
        return jsonify(error="Trip owner is already part of this trip."), 409

    existing = db.session.execute(
        select(TripParticipant).where(
            TripParticipant.trip_id == trip_id,
            TripParticipant.user_id == user.id,
        )
    ).scalar()
    if existing:
        return (
            jsonify(error="This user is already a participant on this trip"),
            409,
        )

    participant = TripParticipant(trip_id=trip_id, user_id=user.id)
    db.session.add(participant)
    notify_trip_participant_added(trip_id, user.id)
    db.session.commit()

    return (
        jsonify(
            id=participant.id,
            trip_id=participant.trip_id,
            username=user.username,
        ),
        201,
    )


@trips_bp.get("/<int:trip_id>/participants")
@login_required
def get_trip_participants(trip_id):
    """Return participants for a trip. Owner, participants, and invitees may read."""
    trip = db.session.get(Trip, trip_id)
    if trip is None:
        return jsonify(error="Trip not found"), 404

    if not can_view_trip(g.current_user.id, trip):
        return jsonify(error="Permission denied"), 403

    rows = (
        db.session.execute(
            select(TripParticipant).where(TripParticipant.trip_id == trip_id)
        )
        .scalars()
        .all()
    )

    return jsonify(
        participants=[
            {"username": r.user.username, "can_edit": r.can_edit} for r in rows
        ]
    )


@trips_bp.delete("/<int:trip_id>/participants/<username>")
@login_required
def remove_trip_participant(trip_id, username):
    """Remove a participant from a trip. Only the trip owner may do this."""
    trip = db.session.get(Trip, trip_id)
    if trip is None:
        return jsonify(error="Trip not found"), 404

    if g.current_user.id != trip.owner_id:
        return jsonify(error="Permission denied"), 403

    user = get_user_by_username(username)
    if user is None:
        return jsonify(error="Participant not found"), 404

    participant = db.session.execute(
        select(TripParticipant).where(
            TripParticipant.trip_id == trip_id,
            TripParticipant.user_id == user.id,
        )
    ).scalar()
    if participant is None:
        return jsonify(error="Participant not found"), 404

    db.session.execute(
        delete(TripAvailability).where(
            TripAvailability.trip_id == trip_id,
            TripAvailability.user_id == user.id,
        )
    )
    db.session.execute(
        delete(TripSuggestion).where(
            TripSuggestion.trip_id == trip_id,
            TripSuggestion.user_id == user.id,
        )
    )
    db.session.delete(participant)
    db.session.commit()

    return jsonify(success=True), 200


@trips_bp.get("/invitations/pending")
@login_required
def list_pending_invitations():
    """Return pending trip invitations addressed to the current user."""
    rows = db.session.execute(
        select(TripInvitation, Trip)
        .join(Trip, Trip.id == TripInvitation.trip_id)
        .where(
            TripInvitation.invitee_id == g.current_user.id,
            TripInvitation.status == "pending",
        )
    ).all()

    invitations = []
    for inv, trip in rows:
        owner = db.session.get(User, trip.owner_id)
        invitations.append(
            {
                "id": inv.id,
                "trip_id": inv.trip_id,
                "trip_title": trip.title,
                "inviter_username": owner.username if owner else "",
            }
        )

    return jsonify(invitations=invitations)


@trips_bp.patch("/invitations/<int:invitation_id>")
@login_required
def respond_to_invitation(invitation_id):
    """Accept or decline a pending trip invitation addressed to the current user."""
    inv = db.session.get(TripInvitation, invitation_id)
    if inv is None:
        return jsonify(error="Invitation not found"), 404

    if inv.invitee_id != g.current_user.id:
        return jsonify(error="Permission denied"), 403

    if inv.status != "pending":
        return jsonify(error="Invitation is no longer pending"), 409

    data = request.get_json(silent=True) or {}
    new_status = data.get("status", "").strip()

    if new_status not in ("accepted", "declined"):
        return jsonify(error="status must be 'accepted' or 'declined'"), 400

    if new_status == "accepted":
        trip = db.session.get(Trip, inv.trip_id)
        if trip and g.current_user.id == trip.owner_id:
            return (
                jsonify(
                    error="Trip owner cannot accept an invitation to their own trip."
                ),
                409,
            )

    inv.status = new_status

    if new_status == "accepted":
        if not is_trip_participant(inv.trip_id, g.current_user.id):
            db.session.add(
                TripParticipant(trip_id=inv.trip_id, user_id=g.current_user.id)
            )

    db.session.commit()
    return jsonify(status=inv.status)


@trips_bp.post("/<int:trip_id>/suggestions")
@login_required
def submit_suggestion(trip_id):
    """Submit a suggested change for a trip.

    Allowed for non-owner participants and users with a pending invitation.
    Never modifies the trip or its activities directly.
    """
    trip = db.session.get(Trip, trip_id)
    if trip is None:
        return jsonify(error="Trip not found"), 404

    if g.current_user.id == trip.owner_id:
        return jsonify(error="Trip owner cannot submit suggestions"), 403

    if not is_trip_participant(
        trip_id, g.current_user.id
    ) and not has_pending_invitation(trip_id, g.current_user.id):
        return jsonify(error="Permission denied"), 403

    data = request.get_json(silent=True) or {}
    note = data.get("note", "").strip()

    if not note:
        return jsonify(error="note cannot be empty"), 400
    if len(note) > _MAX_SUGGESTION_NOTE:
        return (
            jsonify(error=f"note cannot exceed {_MAX_SUGGESTION_NOTE} characters"),
            400,
        )

    suggestion = TripSuggestion(
        trip_id=trip_id,
        user_id=g.current_user.id,
        note=note,
    )
    db.session.add(suggestion)
    db.session.commit()

    return (
        jsonify(
            id=suggestion.id,
            trip_id=suggestion.trip_id,
            submitter_username=suggestion.user.username,
            note=suggestion.note,
            status=suggestion.status,
            created_at=suggestion.created_at.isoformat(),
        ),
        201,
    )


@trips_bp.get("/<int:trip_id>/suggestions")
@login_required
def get_suggestions(trip_id):
    """Return pending suggestions for a trip. Only the trip owner may call this."""
    trip = db.session.get(Trip, trip_id)
    if trip is None:
        return jsonify(error="Trip not found"), 404

    if g.current_user.id != trip.owner_id:
        return jsonify(error="Permission denied"), 403

    rows = (
        db.session.execute(
            select(TripSuggestion)
            .where(
                TripSuggestion.trip_id == trip_id,
                TripSuggestion.status == "pending",
            )
            .order_by(TripSuggestion.created_at)
        )
        .scalars()
        .all()
    )

    return jsonify(
        suggestions=[
            {
                "id": s.id,
                "submitter_username": s.user.username,
                "note": s.note,
                "created_at": s.created_at.isoformat(),
            }
            for s in rows
        ]
    )


@trips_bp.patch("/<int:trip_id>/participants/<username>")
@login_required
def update_participant_permissions(trip_id, username):
    """Grant or revoke a participant's editing permission. Owner only."""
    trip = db.session.get(Trip, trip_id)
    if trip is None:
        return jsonify(error="Trip not found"), 404
    if g.current_user.id != trip.owner_id:
        return jsonify(error="Permission denied"), 403

    data = request.get_json(silent=True) or {}
    can_edit = data.get("can_edit")
    if not isinstance(can_edit, bool):
        return jsonify(error="can_edit must be true or false"), 400

    user = get_user_by_username(username)
    if user is None:
        return jsonify(error="Participant not found"), 404

    participant = db.session.execute(
        select(TripParticipant).where(
            TripParticipant.trip_id == trip_id,
            TripParticipant.user_id == user.id,
        )
    ).scalar_one_or_none()
    if participant is None:
        return jsonify(error="Participant not found"), 404

    participant.can_edit = can_edit
    db.session.commit()
    return jsonify(
        id=user.id, username=user.username, can_edit=participant.can_edit
    ), 200


@trips_bp.delete("/<int:trip_id>/leave")
@login_required
def leave_trip(trip_id):
    """Remove the current user from a trip they participate in.

    Owners cannot leave their own trips. Also clears the departing
    participant's availability entries and suggestions for this trip.
    """
    trip = db.session.get(Trip, trip_id)
    if trip is None:
        return jsonify(error="Trip not found"), 404

    if g.current_user.id == trip.owner_id:
        return jsonify(error="Trip owner cannot leave their own trip"), 403

    participant = db.session.execute(
        select(TripParticipant).where(
            TripParticipant.trip_id == trip_id,
            TripParticipant.user_id == g.current_user.id,
        )
    ).scalar_one_or_none()
    if participant is None:
        return jsonify(error="You are not a participant on this trip"), 403

    db.session.execute(
        delete(TripAvailability).where(
            TripAvailability.trip_id == trip_id,
            TripAvailability.user_id == g.current_user.id,
        )
    )
    db.session.execute(
        delete(TripSuggestion).where(
            TripSuggestion.trip_id == trip_id,
            TripSuggestion.user_id == g.current_user.id,
        )
    )
    db.session.delete(participant)
    db.session.commit()

    return jsonify(success=True), 200
