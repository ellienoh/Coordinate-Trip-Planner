"""Trip, invitation, and participant routes."""

from datetime import datetime, timezone

from flask import Blueprint, g, jsonify, request
from sqlalchemy import select

from auth_utils import login_required
from extensions import db
from models import Trip, TripInvitation, TripParticipant, TripSuggestion, User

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
        "created_at": trip.created_at.isoformat(),
    }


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
            created_at=trip.created_at.isoformat(),
            owner_id=trip.owner_id,
            is_archived=trip.is_archived,
        ),
        201,
    )


@trips_bp.get("")
@login_required
def list_my_trips():
    """Return the current user's trips, split into current and archived."""
    user_id = g.current_user.id

    def serialize(t):
        return dict(
            id=t.id,
            title=t.title,
            start_date=t.start_date.isoformat(),
            end_date=t.end_date.isoformat(),
            is_archived=t.is_archived,
        )

    def fetch(archived):
        rows = db.session.execute(
            select(Trip)
            .where(Trip.owner_id == user_id, Trip.is_archived.is_(archived))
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

    if g.current_user.id != trip.owner_id:
        is_participant = (
            db.session.execute(
                select(TripParticipant).where(
                    TripParticipant.trip_id == trip_id,
                    TripParticipant.username == g.current_user.username,
                )
            ).scalar()
            is not None
        )
        if not is_participant:
            has_pending_invitation = (
                db.session.execute(
                    select(TripInvitation).where(
                        TripInvitation.trip_id == trip_id,
                        TripInvitation.invitee_username == g.current_user.username,
                        TripInvitation.status == "pending",
                    )
                ).scalar()
                is not None
            )
            if not has_pending_invitation:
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
    ), 200


@trips_bp.post("/<int:trip_id>")
@login_required
def update_trip(trip_id):
    """Update a trip by its ID."""
    trip = db.session.get(Trip, trip_id)
    if not trip:
        return jsonify(error="Trip not found"), 404

    if g.current_user.id != trip.owner_id:
        return jsonify(error="Permission denied"), 403

    data = request.get_json(silent=True) or {}
    title = data.get("title", "").strip()
    start_date_str = data.get("start_date", "").strip()
    end_date_str = data.get("end_date", "").strip()
    budget = data.get("budget")
    participants_can_edit = bool(data.get("participants_can_edit", False))

    if not title:
        return jsonify(error="title cannot be empty"), 400
    if not start_date_str:
        return jsonify(error="start_date cannot be empty"), 400
    if not end_date_str:
        return jsonify(error="end_date cannot be empty"), 400
    if not budget:
        budget = None

    trip.title = title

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

    trip.budget = budget
    trip.participants_can_edit = participants_can_edit

    db.session.commit()

    return (
        jsonify(
            id=trip.id,
            title=trip.title,
            start_date=trip.start_date.isoformat(),
            end_date=trip.end_date.isoformat(),
            budget=str(trip.budget) if trip.budget is not None else None,
            participants_can_edit=trip.participants_can_edit,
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

    if g.current_user.id != trip.owner_id:
        return jsonify(error="Permission denied"), 403

    db.session.delete(trip)
    db.session.commit()

    return jsonify(success=True), 200


@trips_bp.post("/<int:trip_id>/archive")
@login_required
def toggle_archive_trip(trip_id):
    """Toggle the archive status of a trip by its ID."""
    trip = db.session.get(Trip, trip_id)
    if not trip:
        return jsonify(error="Trip not found"), 404

    if g.current_user.id != trip.owner_id:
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

    if (
        db.session.execute(
            select(User).where(User.username == invitee_username)
        ).scalar()
        is None
    ):
        return jsonify(error="No Coordinate user with that username exists"), 404

    existing = db.session.execute(
        select(TripInvitation).where(
            TripInvitation.trip_id == trip_id,
            TripInvitation.invitee_username == invitee_username,
            TripInvitation.status == "pending",
        )
    ).scalar()
    if existing:
        return (
            jsonify(error="A pending invitation for this user already exists"),
            409,
        )

    invitation = TripInvitation(trip_id=trip_id, invitee_username=invitee_username)
    db.session.add(invitation)
    db.session.commit()

    return (
        jsonify(
            id=invitation.id,
            trip_id=invitation.trip_id,
            invitee_username=invitation.invitee_username,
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

    existing = db.session.execute(
        select(TripParticipant).where(
            TripParticipant.trip_id == trip_id,
            TripParticipant.username == username,
        )
    ).scalar()
    if existing:
        return (
            jsonify(error="This user is already a participant on this trip"),
            409,
        )

    participant = TripParticipant(trip_id=trip_id, username=username)
    db.session.add(participant)
    db.session.commit()

    return (
        jsonify(
            id=participant.id,
            trip_id=participant.trip_id,
            username=participant.username,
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

    if g.current_user.id != trip.owner_id:
        is_participant = (
            db.session.execute(
                select(TripParticipant).where(
                    TripParticipant.trip_id == trip_id,
                    TripParticipant.username == g.current_user.username,
                )
            ).scalar()
            is not None
        )
        if not is_participant:
            has_pending_invitation = (
                db.session.execute(
                    select(TripInvitation).where(
                        TripInvitation.trip_id == trip_id,
                        TripInvitation.invitee_username == g.current_user.username,
                        TripInvitation.status == "pending",
                    )
                ).scalar()
                is not None
            )
            if not has_pending_invitation:
                return jsonify(error="Permission denied"), 403

    rows = (
        db.session.execute(
            select(TripParticipant).where(TripParticipant.trip_id == trip_id)
        )
        .scalars()
        .all()
    )

    return jsonify(participants=[{"username": r.username} for r in rows])


@trips_bp.delete("/<int:trip_id>/participants/<username>")
@login_required
def remove_trip_participant(trip_id, username):
    """Remove a participant from a trip. Only the trip owner may do this."""
    trip = db.session.get(Trip, trip_id)
    if trip is None:
        return jsonify(error="Trip not found"), 404

    if g.current_user.id != trip.owner_id:
        return jsonify(error="Permission denied"), 403

    participant = db.session.execute(
        select(TripParticipant).where(
            TripParticipant.trip_id == trip_id,
            TripParticipant.username == username,
        )
    ).scalar()
    if participant is None:
        return jsonify(error="Participant not found"), 404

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
            TripInvitation.invitee_username == g.current_user.username,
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

    if inv.invitee_username != g.current_user.username:
        return jsonify(error="Permission denied"), 403

    if inv.status != "pending":
        return jsonify(error="Invitation is no longer pending"), 409

    data = request.get_json(silent=True) or {}
    new_status = data.get("status", "").strip()

    if new_status not in ("accepted", "declined"):
        return jsonify(error="status must be 'accepted' or 'declined'"), 400

    inv.status = new_status

    if new_status == "accepted":
        already_participant = (
            db.session.execute(
                select(TripParticipant).where(
                    TripParticipant.trip_id == inv.trip_id,
                    TripParticipant.username == g.current_user.username,
                )
            ).scalar()
            is not None
        )
        if not already_participant:
            db.session.add(
                TripParticipant(trip_id=inv.trip_id, username=g.current_user.username)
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

    is_participant = (
        db.session.execute(
            select(TripParticipant).where(
                TripParticipant.trip_id == trip_id,
                TripParticipant.username == g.current_user.username,
            )
        ).scalar()
        is not None
    )
    has_pending_invitation = (
        db.session.execute(
            select(TripInvitation).where(
                TripInvitation.trip_id == trip_id,
                TripInvitation.invitee_username == g.current_user.username,
                TripInvitation.status == "pending",
            )
        ).scalar()
        is not None
    )

    if not is_participant and not has_pending_invitation:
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
        submitter_username=g.current_user.username,
        note=note,
    )
    db.session.add(suggestion)
    db.session.commit()

    return (
        jsonify(
            id=suggestion.id,
            trip_id=suggestion.trip_id,
            submitter_username=suggestion.submitter_username,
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
                "submitter_username": s.submitter_username,
                "note": s.note,
                "created_at": s.created_at.isoformat(),
            }
            for s in rows
        ]
    )
