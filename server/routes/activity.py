"""Itinerary activity routes."""

from datetime import datetime

from flask import Blueprint, g, jsonify, request
from sqlalchemy import select

from auth_utils import login_required
from extensions import db
from models import Activity, Trip, TripInvitation, TripParticipant
from utils.conflicts import find_conflicts, find_trip_conflicts

activity_bp = Blueprint("activity", __name__, url_prefix="/api/trips/<int:trip_id>")
MAX_TITLE_LENGTH = 200
MAX_LOCATION_LENGTH = 500
MAX_NOTE_LENGTH = 500


def load_owned_trip(trip_id: int):
    """Return (trip, None) if the current user owns the trip, else (None, error)."""
    trip = db.session.get(Trip, trip_id)
    if trip is None:
        return None, (jsonify(error="Trip not found"), 404)
    if trip.owner_id != g.current_user.id:
        return None, (jsonify(error="Permission denied"), 403)
    return trip, None


def load_accessible_trip(trip_id: int):
    """Return (trip, None) for the owner, any participant, or a pending invitee."""
    trip = db.session.get(Trip, trip_id)
    if trip is None:
        return None, (jsonify(error="Trip not found"), 404)
    if trip.owner_id == g.current_user.id:
        return trip, None
    is_participant = (
        db.session.execute(
            select(TripParticipant).where(
                TripParticipant.trip_id == trip_id,
                TripParticipant.username == g.current_user.username,
            )
        ).scalar()
        is not None
    )
    if is_participant:
        return trip, None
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
        return None, (jsonify(error="Permission denied"), 403)
    return trip, None


def activity_to_dict(activity: Activity) -> dict:
    """Return a dictionary representation of an activity."""
    return {
        "id": activity.id,
        "trip_id": activity.trip_id,
        "title": activity.title,
        "date": activity.date.isoformat(),
        "start_time": activity.start_time.strftime("%H:%M"),
        "end_time": activity.end_time.strftime("%H:%M"),
        "location": activity.location,
        "created_at": activity.created_at.isoformat(),
        "note": activity.note,
    }


@activity_bp.post("/activities")
@login_required
def create_activity(trip_id):
    """Create and persist an activity for a trip."""

    trip, error = load_owned_trip(trip_id)
    if error:
        return error

    data = request.get_json(silent=True) or {}
    _v = data.get("title")
    title = (_v if isinstance(_v, str) else "").strip()
    _v = data.get("date")
    date_str = (_v if isinstance(_v, str) else "").strip()
    _v = data.get("start_time")
    start_time_str = (_v if isinstance(_v, str) else "").strip()
    _v = data.get("end_time")
    end_time_str = (_v if isinstance(_v, str) else "").strip()
    _v = data.get("location")
    location = (_v if isinstance(_v, str) else "").strip()
    _v = data.get("note")
    note = (_v if isinstance(_v, str) else "").strip()

    if not title:
        return jsonify(error="title is required"), 400
    if not date_str:
        return jsonify(error="date is required"), 400
    if not start_time_str:
        return jsonify(error="start_time is required"), 400
    if not end_time_str:
        return jsonify(error="end_time is required"), 400
    if not location:
        return jsonify(error="location is required"), 400
    if len(title) > MAX_TITLE_LENGTH:
        return (
            jsonify(error=f"title must be at most {MAX_TITLE_LENGTH} characters"),
            400,
        )
    if len(location) > MAX_LOCATION_LENGTH:
        return (
            jsonify(error=f"location must be at most {MAX_LOCATION_LENGTH} characters"),
            400,
        )
    if len(note) > MAX_NOTE_LENGTH:
        return (
            jsonify(error=f"note must be at most {MAX_NOTE_LENGTH} characters"),
            400,
        )

    try:
        date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        return jsonify(error="Invalid date format. Use YYYY-MM-DD."), 400

    try:
        start_time = datetime.strptime(start_time_str, "%H:%M").time()
    except ValueError:
        return jsonify(error="Invalid start_time format. Use HH:MM."), 400

    try:
        end_time = datetime.strptime(end_time_str, "%H:%M").time()
    except ValueError:
        return jsonify(error="Invalid end_time format. Use HH:MM."), 400

    if start_time >= end_time:
        return jsonify(error="start_time must be before end_time"), 400

    conflicts = find_trip_conflicts(trip_id, date, start_time, end_time)
    if conflicts and not data.get("allow_conflicts"):
        return (
            jsonify(
                error="Activity conflicts with existing activities",
                conflicts=[activity_to_dict(a) for a in conflicts],
            ),
            409,
        )

    activity = Activity(
        trip_id=trip_id,
        title=title,
        date=date,
        start_time=start_time,
        end_time=end_time,
        location=location,
        note=note or None,
    )
    db.session.add(activity)
    db.session.commit()

    return jsonify(activity_to_dict(activity)), 201


@activity_bp.get("/activities")
@login_required
def get_activities(trip_id):
    """Return a trip's activities ordered by date and start time."""
    trip, error = load_accessible_trip(trip_id)
    if error:
        return error
    activities = (
        db.session.execute(
            select(Activity)
            .where(Activity.trip_id == trip_id)
            .order_by(Activity.date, Activity.start_time)
        )
        .scalars()
        .all()
    )
    result = []
    for a in activities:
        item = activity_to_dict(a)
        item["has_conflict"] = bool(
            find_conflicts(
                a.date, a.start_time, a.end_time, activities, exclude_id=a.id
            )
        )
        result.append(item)

    return jsonify(activities=result)


@activity_bp.patch("/activities/<int:activity_id>")
@login_required
def update_activity(trip_id, activity_id):
    """Update one or more fields of an existing activity."""

    trip, error = load_owned_trip(trip_id)
    if error:
        return error

    activity = db.session.execute(
        select(Activity).where(
            Activity.id == activity_id,
            Activity.trip_id == trip_id,
        )
    ).scalar()
    if activity is None:
        return jsonify(error="Activity not found"), 404

    data = request.get_json(silent=True) or {}

    if "title" in data:
        _v = data["title"]
        title = (_v if isinstance(_v, str) else "").strip()
        if not title:
            return jsonify(error="title must not be empty"), 400
        if len(title) > MAX_TITLE_LENGTH:
            return (
                jsonify(error=f"title must be at most {MAX_TITLE_LENGTH} characters"),
                400,
            )
        activity.title = title

    if "date" in data:
        _v = data["date"]
        try:
            activity.date = datetime.strptime(
                _v.strip() if isinstance(_v, str) else "", "%Y-%m-%d"
            ).date()
        except ValueError:
            return jsonify(error="Invalid date format. Use YYYY-MM-DD."), 400

    if "start_time" in data:
        _v = data["start_time"]
        try:
            activity.start_time = datetime.strptime(
                _v.strip() if isinstance(_v, str) else "", "%H:%M"
            ).time()
        except ValueError:
            return jsonify(error="Invalid start_time format. Use HH:MM."), 400

    if "end_time" in data:
        _v = data["end_time"]
        try:
            activity.end_time = datetime.strptime(
                _v.strip() if isinstance(_v, str) else "", "%H:%M"
            ).time()
        except ValueError:
            return jsonify(error="Invalid end_time format. Use HH:MM."), 400

    if "location" in data:
        _v = data["location"]
        location = (_v if isinstance(_v, str) else "").strip()
        if not location:
            return jsonify(error="location must not be empty"), 400
        if len(location) > MAX_LOCATION_LENGTH:
            return (
                jsonify(
                    error=f"location must be at most {MAX_LOCATION_LENGTH} characters"
                ),
                400,
            )
        activity.location = location

    if activity.start_time >= activity.end_time:
        return jsonify(error="start_time must be before end_time"), 400

    conflicts = find_trip_conflicts(
        trip_id,
        activity.date,
        activity.start_time,
        activity.end_time,
        exclude_id=activity.id,
    )
    if conflicts and not data.get("allow_conflicts"):
        return (
            jsonify(
                error="Activity conflicts with existing activities",
                conflicts=[activity_to_dict(a) for a in conflicts],
            ),
            409,
        )

    db.session.commit()

    return jsonify(activity_to_dict(activity)), 200


@activity_bp.delete("/activities/<int:activity_id>")
@login_required
def delete_activity(trip_id, activity_id):
    """Delete an activity from a trip's itinerary. Only the trip owner may do this."""
    trip, error = load_owned_trip(trip_id)
    if error:
        return error

    activity = db.session.execute(
        select(Activity).where(
            Activity.id == activity_id,
            Activity.trip_id == trip_id,
        )
    ).scalar()
    if activity is None:
        return jsonify(error="Activity not found"), 404

    db.session.delete(activity)
    db.session.commit()

    return jsonify(success=True), 200


@activity_bp.patch("/activities/<int:activity_id>/note")
@login_required
def set_activity_note(trip_id, activity_id):
    """Set or replace an activity's note. An empty note clears it."""
    trip, error = load_owned_trip(trip_id)
    if error:
        return error

    activity = db.session.execute(
        select(Activity).where(
            Activity.id == activity_id,
            Activity.trip_id == trip_id,
        )
    ).scalar()
    if activity is None:
        return jsonify(error="Activity not found"), 404

    data = request.get_json(silent=True) or {}
    _v = data.get("note")
    note = (_v if isinstance(_v, str) else "").strip()

    if len(note) > MAX_NOTE_LENGTH:
        return (
            jsonify(error=f"note must be at most {MAX_NOTE_LENGTH} characters"),
            400,
        )

    activity.note = note or None
    db.session.commit()

    return jsonify(activity_to_dict(activity)), 200
