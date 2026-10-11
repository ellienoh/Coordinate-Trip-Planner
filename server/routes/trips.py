"""Trip, invitation, and participant routes."""

from datetime import datetime, timezone

from flask import Blueprint, jsonify, request, session
from sqlalchemy import select

from extensions import db
from models import Trip, TripInvitation, TripParticipant, User

trips_bp = Blueprint("trips", __name__, url_prefix="/api/trips")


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
def create_trip():
    """Create and store a new trip."""
    user_id = session.get("user_id")
    if user_id is None:
        return jsonify(error="Authentication required"), 401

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
def list_my_trips():
    """Return the current user's trips, split into current and archived."""
    user_id = session.get("user_id")
    if user_id is None:
        return jsonify(error="Authentication required"), 401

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

    return jsonify(current=fetch(False), archived=fetch(True)), 201


@trips_bp.get("/<int:trip_id>")
def get_trip(trip_id):
    """Return a trip by its ID."""
    trip = db.session.get(Trip, trip_id)
    if not trip:
        return jsonify(error="Trip not found"), 404

    user_id = session.get("user_id")
    if not user_id:
        return jsonify(error="Authentication required"), 401
    if user_id != trip.owner_id:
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
        is_archived=trip.is_archived,
    ), 201


@trips_bp.post("/<int:trip_id>")
def update_trip(trip_id):
    """Update a trip by its ID."""
    trip = db.session.get(Trip, trip_id)
    if not trip:
        return jsonify(error="Trip not found"), 404

    user_id = session.get("user_id")
    if not user_id:
        return jsonify(error="Authentication required"), 401
    if user_id != trip.owner_id:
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

    if budget is not None:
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
        201,
    )


@trips_bp.post("/<int:trip_id>/archive")
def archive_trip(trip_id):
    """Archive a trip by its ID."""
    trip = db.session.get(Trip, trip_id)
    if not trip:
        return jsonify(error="Trip not found"), 404

    user_id = session.get("user_id")
    if not user_id:
        return jsonify(error="Authentication required"), 401
    if user_id != trip.owner_id:
        return jsonify(error="Permission denied"), 403

    trip.is_archived = not trip.is_archived
    db.session.commit()

    return jsonify(success=True), 201


@trips_bp.post("/<int:trip_id>/invitations")
def create_trip_invitation(trip_id):
    """Create and store a new trip invitation."""
    if db.session.get(Trip, trip_id) is None:
        return jsonify(error="Trip not found"), 404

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
def add_trip_participant(trip_id):
    """Add a participant to a trip."""
    if db.session.get(Trip, trip_id) is None:
        return jsonify(error="Trip not found"), 404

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
def get_trip_participants(trip_id):
    """Return all participants for a trip."""
    rows = (
        db.session.execute(
            select(TripParticipant).where(TripParticipant.trip_id == trip_id)
        )
        .scalars()
        .all()
    )

    return jsonify(participants=[{"username": r.username} for r in rows])


@trips_bp.delete("/<int:trip_id>/participants/<username>")
def remove_trip_participant(trip_id, username):
    """Remove a participant — disabled until trip ownership is implemented."""
    return jsonify(
        error="Not implemented: participant removal requires trip ownership"
    ), 501
