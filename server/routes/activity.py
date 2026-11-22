"""Itinerary activity routes."""

from datetime import datetime

from flask import Blueprint, g, jsonify, request
from sqlalchemy import select

from auth_utils import login_required
from extensions import db
from models import Activity, Trip
from utils.activity_order import insertion_position
from utils.conflicts import find_conflicts, find_trip_conflicts
from utils.geocoding import parse_coordinates
from utils.notifications import notify_itinerary_modified
from utils.permissions import can_edit_trip, can_view_trip
from utils.time_utils import parse_optional_time, validate_times

activity_bp = Blueprint("activity", __name__, url_prefix="/api/trips/<int:trip_id>")
MAX_TITLE_LENGTH = 200
MAX_LOCATION_LENGTH = 500
MAX_NOTE_LENGTH = 500


def load_trip(trip_id: int, *, require_edit: bool = False):
    """Return (trip, None) if the current user may view (or edit) the trip,
    else (None, error).
    """
    trip = db.session.get(Trip, trip_id)
    if trip is None:
        return None, (jsonify(error="Trip not found"), 404)
    allowed = (
        can_edit_trip(g.current_user.id, trip)
        if require_edit
        else can_view_trip(g.current_user.id, trip)
    )
    if not allowed:
        return None, (jsonify(error="Permission denied"), 403)
    return trip, None


def activity_to_dict(activity: Activity) -> dict:
    """Return a dictionary representation of an activity."""
    return {
        "id": activity.id,
        "trip_id": activity.trip_id,
        "title": activity.title,
        "date": activity.date.isoformat(),
        "start_time": activity.start_time.strftime("%H:%M")
        if activity.start_time
        else None,
        "end_time": activity.end_time.strftime("%H:%M") if activity.end_time else None,
        "location": activity.location,
        "position": activity.position,
        "created_at": activity.created_at.isoformat(),
        "note": activity.note,
        "latitude": activity.latitude,
        "longitude": activity.longitude,
    }


@activity_bp.post("/activities")
@login_required
def create_activity(trip_id):
    """Create and persist an activity for a trip."""

    trip, error = load_trip(trip_id, require_edit=True)
    if error:
        return error

    data = request.get_json(silent=True) or {}
    _v = data.get("title")
    title = (_v if isinstance(_v, str) else "").strip()
    _v = data.get("date")
    date_str = (_v if isinstance(_v, str) else "").strip()
    _v = data.get("note")
    note = (_v if isinstance(_v, str) else "").strip()
    _v = data.get("location")
    location = (
        _v if isinstance(_v, str) else ""
    ).strip() or None  # "" counts as no location
    if location and len(location) > MAX_LOCATION_LENGTH:
        return jsonify(
            error=f"location must be at most {MAX_LOCATION_LENGTH} characters"
        ), 400

    try:
        latitude, longitude = parse_coordinates(data)
    except ValueError as e:
        return jsonify(error=str(e)), 400

    if (location is None) != (latitude is None):
        return jsonify(error="location must be picked from search results"), 400

    if not title:
        return jsonify(error="title is required"), 400
    if not date_str:
        return jsonify(error="date is required"), 400
    if len(title) > MAX_TITLE_LENGTH:
        return (
            jsonify(error=f"title must be at most {MAX_TITLE_LENGTH} characters"),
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
        start_time = parse_optional_time(data.get("start_time"), "start_time")
        end_time = parse_optional_time(data.get("end_time"), "end_time")
        validate_times(start_time, end_time)
    except ValueError as e:
        return jsonify(error=str(e)), 400

    if start_time is not None and end_time is not None:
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
        position=insertion_position(trip_id, date, start_time, end_time),
        location=location,
        note=note or None,
        latitude=latitude,
        longitude=longitude,
    )
    db.session.add(activity)
    notify_itinerary_modified(
        trip,
        title,
        g.current_user.id,
        g.current_user.display_name or g.current_user.username,
        "create",
    )
    db.session.commit()

    return jsonify(activity_to_dict(activity)), 201


@activity_bp.get("/activities")
@login_required
def get_activities(trip_id):
    """Return a trip's activities ordered by date and position"""
    trip, error = load_trip(trip_id)
    if error:
        return error
    activities = (
        db.session.execute(
            select(Activity)
            .where(Activity.trip_id == trip_id)
            .order_by(Activity.date, Activity.position)
        )
        .scalars()
        .all()
    )
    timed = [
        a for a in activities if a.start_time is not None and a.end_time is not None
    ]

    result = []
    for a in activities:
        item = activity_to_dict(a)
        item["has_conflict"] = a in timed and bool(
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

    trip, error = load_trip(trip_id, require_edit=True)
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

    _snap = {
        k: getattr(activity, k)
        for k in (
            "title",
            "date",
            "start_time",
            "end_time",
            "location",
            "note",
            "latitude",
            "longitude",
        )
    }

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

    original_date = activity.date

    if "date" in data:
        _v = data["date"]
        try:
            activity.date = datetime.strptime(
                _v.strip() if isinstance(_v, str) else "", "%Y-%m-%d"
            ).date()
        except ValueError:
            return jsonify(error="Invalid date format. Use YYYY-MM-DD."), 400

    try:
        if "start_time" in data:
            activity.start_time = parse_optional_time(data["start_time"], "start_time")
        if "end_time" in data:
            activity.end_time = parse_optional_time(data["end_time"], "end_time")
        validate_times(activity.start_time, activity.end_time)
    except ValueError as e:
        return jsonify(error=str(e)), 400

    location_changed = False
    if "location" in data:
        _v = data["location"]
        location = (_v if isinstance(_v, str) else "").strip() or None
        if location and len(location) > MAX_LOCATION_LENGTH:
            return jsonify(
                error=f"location must be at most {MAX_LOCATION_LENGTH} characters"
            ), 400
        location_changed = location != activity.location
        activity.location = location

    coordinates_changed = "latitude" in data or "longitude" in data
    try:
        if coordinates_changed:
            activity.latitude, activity.longitude = parse_coordinates(data)
        elif location_changed:
            # New text without a picked place: old pin no longer matches
            activity.latitude, activity.longitude = None, None
    except ValueError as e:
        db.session.rollback()
        return jsonify(error=str(e)), 400

    # Only enforce XOR when this request touched location or coordinates.
    # Pre-existing activities may have location without coordinates (created
    # before coordinates were required), so an unconditional check would break
    # unrelated PATCHes (e.g. title-only) on those legacy rows.
    if location_changed or coordinates_changed:
        if (activity.location is None) != (activity.latitude is None):
            db.session.rollback()
            return jsonify(error="location must be picked from search results"), 400

    if activity.start_time is not None and activity.end_time is not None:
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

    if activity.date != original_date:
        activity.position = insertion_position(
            trip_id,
            activity.date,
            activity.start_time,
            activity.end_time,
            exclude_id=activity.id,
        )

    if any(getattr(activity, k) != v for k, v in _snap.items()):
        notify_itinerary_modified(
            trip,
            activity.title,
            g.current_user.id,
            g.current_user.display_name or g.current_user.username,
            "update",
        )
    db.session.commit()

    return jsonify(activity_to_dict(activity)), 200


@activity_bp.put("/activities/order")
@login_required
def reorder_activities(trip_id):
    """Replace the custom order of one day's activities."""
    trip, error = load_trip(trip_id, require_edit=True)
    if error:
        return error

    data = request.get_json(silent=True) or {}

    _v = data.get("date")
    try:
        date = datetime.strptime(
            _v.strip() if isinstance(_v, str) else "", "%Y-%m-%d"
        ).date()
    except ValueError:
        return jsonify(error="Invalid date format. Use YYYY-MM-DD."), 400

    ids = data.get("activity_ids")
    if not isinstance(ids, list) or not all(
        isinstance(i, int) and not isinstance(i, bool) for i in ids
    ):
        return jsonify(error="activity_ids must be a list of integers"), 400
    if len(ids) != len(set(ids)):
        return jsonify(error="activity_ids must not contain duplicates"), 400

    day = (
        db.session.execute(
            select(Activity).where(
                Activity.trip_id == trip_id,
                Activity.date == date,
            )
        )
        .scalars()
        .all()
    )
    by_id = {a.id: a for a in day}

    if set(ids) != set(by_id):
        return (
            jsonify(error="Activity list is out of date. Reload and try again."),
            409,
        )

    for index, activity_id in enumerate(ids):
        by_id[activity_id].position = index
    db.session.commit()

    return jsonify(activities=[activity_to_dict(by_id[i]) for i in ids]), 200


@activity_bp.delete("/activities/<int:activity_id>")
@login_required
def delete_activity(trip_id, activity_id):
    """Delete an activity from a trip's itinerary. Requires edit permissions."""
    trip, error = load_trip(trip_id, require_edit=True)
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

    activity_title = activity.title
    db.session.delete(activity)
    notify_itinerary_modified(
        trip,
        activity_title,
        g.current_user.id,
        g.current_user.display_name or g.current_user.username,
        "delete",
    )
    db.session.commit()

    return jsonify(success=True), 200


@activity_bp.patch("/activities/<int:activity_id>/note")
@login_required
def set_activity_note(trip_id, activity_id):
    """Set or replace an activity's note. An empty note clears it."""
    trip, error = load_trip(trip_id, require_edit=True)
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

    old_note = activity.note
    activity.note = note or None
    if activity.note != old_note:
        notify_itinerary_modified(
            trip,
            activity.title,
            g.current_user.id,
            g.current_user.display_name or g.current_user.username,
            "update",
        )
    db.session.commit()

    return jsonify(activity_to_dict(activity)), 200
