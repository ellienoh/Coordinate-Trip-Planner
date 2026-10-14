"""Tests for activity overlap detection"""

from datetime import date, time
from types import SimpleNamespace

from utils.conflicts import find_conflicts, times_overlap

DAY = date(2026, 10, 15)


def act(id, start, end, day=DAY):
    """A stand-in for an Activity with just the fields the check uses."""
    return SimpleNamespace(
        id=id, date=day, start_time=time(*start), end_time=time(*end)
    )


class TestTimesOverlap:
    def test_partial_overlap(self):
        assert times_overlap(time(9), time(11), time(10), time(12))

    def test_one_range_inside_another(self):
        assert times_overlap(time(9), time(17), time(12), time(13))

    def test_identical_ranges(self):
        assert times_overlap(time(9), time(10), time(9), time(10))

    def test_touching_ends_do_not_overlap(self):
        assert not times_overlap(time(9), time(10), time(10), time(11))

    def test_separate_ranges(self):
        assert not times_overlap(time(9), time(10), time(11), time(12))


class TestFindConflicts:
    def test_only_same_day(self):
        acts = [act(1, (9,), (11,)), act(2, (10,), (12,), day=date(2026, 10, 16))]
        assert [a.id for a in find_conflicts(DAY, time(10), time(11), acts)] == [1]

    def test_returns_all_conflicts(self):
        acts = [act(1, (9,), (11,)), act(2, (10, 30), (12,)), act(3, (13,), (14,))]
        assert [a.id for a in find_conflicts(DAY, time(10), time(11), acts)] == [1, 2]

    def test_edited_activity_does_not_conflict_with_itself(self):
        acts = [act(1, (9,), (11,))]
        assert find_conflicts(DAY, time(9), time(11), acts, exclude_id=1) == []

    def test_no_activities(self):
        assert find_conflicts(DAY, time(9), time(10), []) == []
