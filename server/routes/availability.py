"""Trip availability endpoints."""

from datetime import date, datetime

from flask import Blueprint, g, jsonify, request
from sqlalchemy import delete, select

from auth_utils import login_required
from extensions import db
from models import Trip, TripAvailability, TripParticipant, User
from utils.permissions import is_org_member, is_organization_trip

availability_bp = Blueprint(
    "availability", __name__, url_prefix="/api/trips/<int:trip_id>"
)

_MAX_RANGES = 50


def _require_member(trip_id: int):
    """Return (trip, None) if current user is the owner or an accepted participant,
    else (None, error_response)."""
    trip = db.session.get(Trip, trip_id)
    if trip is None:
        return None, (jsonify(error="Trip not found"), 404)
    if g.current_user.id == trip.owner_id:
        return trip, None
    if is_organization_trip(trip):
        organization_id = trip.organization_id
        if organization_id and is_org_member(organization_id, g.current_user.id):
            return trip, None
    is_participant = (
        db.session.execute(
            select(TripParticipant).where(
                TripParticipant.trip_id == trip_id,
                TripParticipant.user_id == g.current_user.id,
            )
        ).scalar()
        is not None
    )
    if not is_participant:
        return None, (jsonify(error="Permission denied"), 403)
    return trip, None


def _parse_date(value: str):
    return datetime.strptime(value, "%Y-%m-%d").date()


@availability_bp.get("/availability")
@login_required
def get_availability(trip_id):
    """Return all participants' availability ranges for a trip.

    Only the trip owner and accepted participants may read.
    """
    _, err = _require_member(trip_id)
    if err:
        return err

    rows = db.session.execute(
        select(TripAvailability, User.username)
        .join(User, User.id == TripAvailability.user_id)
        .where(TripAvailability.trip_id == trip_id)
        .order_by(User.username, TripAvailability.start_date)
    ).all()

    by_user: dict[str, list] = {}
    for r, username in rows:
        by_user.setdefault(username, []).append(
            {
                "id": r.id,
                "start_date": r.start_date.isoformat(),
                "end_date": r.end_date.isoformat(),
                "preferred": r.preferred,
            }
        )

    return jsonify(
        availability=[
            {"username": u, "ranges": ranges} for u, ranges in by_user.items()
        ]
    )


@availability_bp.put("/availability")
@login_required
def set_availability(trip_id):
    """Replace the current user's availability ranges for a trip.

    Accepts a list of date ranges. An empty list clears the user's availability.
    Does not modify the trip's scheduled start/end dates.
    """
    _, err = _require_member(trip_id)
    if err:
        return err

    data = request.get_json(silent=True) or {}
    raw_ranges = data.get("ranges")
    if raw_ranges is None:
        return jsonify(error="ranges is required"), 400
    if not isinstance(raw_ranges, list):
        return jsonify(error="ranges must be a list"), 400
    if len(raw_ranges) > _MAX_RANGES:
        return jsonify(error=f"Cannot submit more than {_MAX_RANGES} ranges"), 400

    parsed = []
    for i, item in enumerate(raw_ranges):
        if not isinstance(item, dict):
            return jsonify(error=f"ranges[{i}] must be an object"), 400
        start_str = str(item.get("start_date", "")).strip()
        end_str = str(item.get("end_date", "")).strip()
        if not start_str:
            return jsonify(error=f"ranges[{i}].start_date is required"), 400
        if not end_str:
            return jsonify(error=f"ranges[{i}].end_date is required"), 400
        try:
            start = _parse_date(start_str)
        except ValueError:
            return (
                jsonify(error=f"ranges[{i}].start_date: use YYYY-MM-DD format"),
                400,
            )
        try:
            end = _parse_date(end_str)
        except ValueError:
            return (
                jsonify(error=f"ranges[{i}].end_date: use YYYY-MM-DD format"),
                400,
            )
        if start > end:
            return (
                jsonify(error=f"ranges[{i}].start_date cannot be after end_date"),
                400,
            )
        if start < date.today():
            return (
                jsonify(error=f"ranges[{i}].start_date cannot be in the past"),
                422,
            )
        parsed.append((start, end, bool(item.get("preferred", False))))

    db.session.execute(
        delete(TripAvailability).where(
            TripAvailability.trip_id == trip_id,
            TripAvailability.user_id == g.current_user.id,
        )
    )
    new_rows = [
        TripAvailability(
            trip_id=trip_id,
            user_id=g.current_user.id,
            start_date=s,
            end_date=e,
            preferred=p,
        )
        for s, e, p in parsed
    ]
    db.session.add_all(new_rows)
    db.session.commit()

    return jsonify(
        ranges=[
            {
                "id": r.id,
                "start_date": r.start_date.isoformat(),
                "end_date": r.end_date.isoformat(),
                "preferred": r.preferred,
            }
            for r in new_rows
        ]
    ), 200


@availability_bp.delete("/availability")
@login_required
def clear_availability(trip_id):
    """Remove all of the current user's availability ranges for a trip."""
    _, err = _require_member(trip_id)
    if err:
        return err

    db.session.execute(
        delete(TripAvailability).where(
            TripAvailability.trip_id == trip_id,
            TripAvailability.user_id == g.current_user.id,
        )
    )
    db.session.commit()
    return jsonify(success=True), 200
