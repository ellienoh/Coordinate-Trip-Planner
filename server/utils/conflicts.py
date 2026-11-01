"""Overlap detection for itinerary activities (Story #13)."""

from collections.abc import Iterable
from datetime import date, time

from models.activity import Activity


def times_overlap(start_a: time, end_a: time, start_b: time, end_b: time) -> bool:
    """Return True if two time ranges overlap.

    Ranges that only touch (9:00-10:00 and 10:00-11:00) do not overlap.
    """
    return start_a < end_b and start_b < end_a


def find_conflicts(
    activity_date: date,
    start_time: time,
    end_time: time,
    activities: Iterable[Activity],
    exclude_id: int | None = None,
) -> list[Activity]:
    """Return activities that overlap the given time range.

    Untimed or partially timed activities never conflict.
    """
    if start_time is None or end_time is None:
        return []
    return [
        a
        for a in activities
        if a.id != exclude_id
        and a.date == activity_date
        and a.start_time is not None
        and a.end_time is not None
        and times_overlap(start_time, end_time, a.start_time, a.end_time)
    ]


def find_trip_conflicts(
    trip_id: int,
    activity_date: date,
    start_time: time,
    end_time: time,
    exclude_id: int | None = None,
) -> list[Activity]:
    """Load the trip's activities on that date and return the ones that overlap."""
    same_day = Activity.query.filter_by(trip_id=trip_id, date=activity_date).all()
    return find_conflicts(activity_date, start_time, end_time, same_day, exclude_id)
