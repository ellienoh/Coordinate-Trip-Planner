"""Helpers for custom activity ordering within a trip day."""

from sqlalchemy import select

from extensions import db
from models import Activity


def sort_time(activity: Activity):
    """The time used to place an activity chronologically: start time, else end time."""
    return activity.start_time or activity.end_time


def insertion_position(
    trip_id, date, start_time, end_time=None, exclude_id=None
) -> int:
    """
    Pick a position for an activity being added to a day.

    Timed activities go before the first activity on that day with a later time,
    and everything from there down shifts by one. Untimed activities, or ones later
    than everything else, go at the end.
    """
    query = select(Activity).where(Activity.trip_id == trip_id, Activity.date == date)
    if exclude_id is not None:
        query = query.where(Activity.id != exclude_id)
    day = db.session.execute(query.order_by(Activity.position)).scalars().all()

    if not day:
        return 0

    new_time = start_time or end_time
    if new_time is not None:
        for a in day:
            t = sort_time(a)
            if t is not None and t > new_time:
                pos = a.position
                for b in day:
                    if b.position >= pos:
                        b.position += 1
                return pos
    return day[-1].position + 1
