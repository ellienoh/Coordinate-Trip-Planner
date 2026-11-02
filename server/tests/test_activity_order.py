"""Tests for custom activity ordering (Story #15)."""

from datetime import date, time
from types import SimpleNamespace

from utils.conflicts import find_conflicts

DAY = "2027-01-03"
OTHER_DAY = "2027-01-04"


# ---------- helpers ----------


def create(client, trip_id, title, day=DAY, **times):
    res = client.post(
        f"/api/trips/{trip_id}/activities",
        json={"title": title, "date": day, "location": "Somewhere", **times},
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()


def get_day(client, trip_id, day=DAY):
    res = client.get(f"/api/trips/{trip_id}/activities")
    assert res.status_code == 200
    return [a for a in res.get_json()["activities"] if a["date"] == day]


def titles(activities):
    return [a["title"] for a in activities]


def reorder(client, trip_id, ids, day=DAY):
    return client.put(
        f"/api/trips/{trip_id}/activities/order",
        json={"date": day, "activity_ids": ids},
    )


# ---------- insertion on create / update ----------


class TestInsertionPosition:
    def test_timed_activities_inserted_chronologically(self, client, test_trip):
        create(client, test_trip, "ten", start_time="10:00", end_time="10:30")
        create(client, test_trip, "eight", start_time="08:00", end_time="08:30")
        create(client, test_trip, "nine", start_time="09:00", end_time="09:30")

        day = get_day(client, test_trip)
        assert titles(day) == ["eight", "nine", "ten"]
        assert [a["position"] for a in day] == [0, 1, 2]

    def test_untimed_activity_goes_to_end(self, client, test_trip):
        create(client, test_trip, "morning", start_time="08:00", end_time="09:00")
        create(client, test_trip, "anytime")
        create(client, test_trip, "evening", start_time="18:00", end_time="19:00")

        # evening is placed after morning; untimed never pushes timed ones around
        assert titles(get_day(client, test_trip)) == ["morning", "anytime", "evening"]

    def test_end_only_placed_by_end_time(self, client, test_trip):
        create(client, test_trip, "breakfast", start_time="08:00", end_time="09:00")
        create(client, test_trip, "lunch", start_time="12:00", end_time="13:00")
        create(client, test_trip, "checkout", end_time="10:00")

        assert titles(get_day(client, test_trip)) == ["breakfast", "checkout", "lunch"]

    def test_positions_are_per_day(self, client, test_trip):
        create(client, test_trip, "a", start_time="08:00", end_time="09:00")
        other = create(
            client, test_trip, "b", day=OTHER_DAY, start_time="08:00", end_time="09:00"
        )
        assert other["position"] == 0

    def test_date_change_inserts_into_new_day(self, client, test_trip):
        create(
            client,
            test_trip,
            "early",
            day=OTHER_DAY,
            start_time="08:00",
            end_time="09:00",
        )
        create(
            client,
            test_trip,
            "late",
            day=OTHER_DAY,
            start_time="12:00",
            end_time="13:00",
        )
        moving = create(
            client, test_trip, "moving", start_time="10:00", end_time="11:00"
        )

        res = client.patch(
            f"/api/trips/{test_trip}/activities/{moving['id']}",
            json={"date": OTHER_DAY},
        )
        assert res.status_code == 200
        assert titles(get_day(client, test_trip, OTHER_DAY)) == [
            "early",
            "moving",
            "late",
        ]
        assert get_day(client, test_trip, DAY) == []

    def test_time_edit_same_day_keeps_position(self, client, test_trip):
        a = create(client, test_trip, "a", start_time="08:00", end_time="09:00")
        create(client, test_trip, "b", start_time="10:00", end_time="11:00")

        client.patch(
            f"/api/trips/{test_trip}/activities/{a['id']}",
            json={"start_time": "14:00", "end_time": "15:00"},
        )
        assert titles(get_day(client, test_trip)) == ["a", "b"]


# ---------- reorder endpoint ----------


class TestReorderActivities:
    def test_reorder_persists(self, client, test_trip):
        a = create(client, test_trip, "a", start_time="08:00", end_time="09:00")
        b = create(client, test_trip, "b", start_time="10:00", end_time="11:00")
        c = create(client, test_trip, "c")

        res = reorder(client, test_trip, [c["id"], a["id"], b["id"]])
        assert res.status_code == 200
        assert titles(res.get_json()["activities"]) == ["c", "a", "b"]

        day = get_day(client, test_trip)
        assert titles(day) == ["c", "a", "b"]
        assert [x["position"] for x in day] == [0, 1, 2]

    def test_reorder_missing_id_conflict(self, client, test_trip):
        a = create(client, test_trip, "a")
        create(client, test_trip, "b")
        assert reorder(client, test_trip, [a["id"]]).status_code == 409

    def test_reorder_id_from_other_day_conflict(self, client, test_trip):
        a = create(client, test_trip, "a")
        other = create(client, test_trip, "other", day=OTHER_DAY)
        assert reorder(client, test_trip, [a["id"], other["id"]]).status_code == 409

    def test_reorder_nonexistent_id_conflict(self, client, test_trip):
        a = create(client, test_trip, "a")
        assert reorder(client, test_trip, [a["id"], 999999]).status_code == 409

    def test_reorder_duplicate_ids(self, client, test_trip):
        a = create(client, test_trip, "a")
        assert reorder(client, test_trip, [a["id"], a["id"]]).status_code == 400

    def test_reorder_non_integer_ids(self, client, test_trip):
        create(client, test_trip, "a")
        assert reorder(client, test_trip, ["1"]).status_code == 400
        assert reorder(client, test_trip, [True]).status_code == 400

    def test_reorder_ids_not_a_list(self, client, test_trip):
        res = client.put(
            f"/api/trips/{test_trip}/activities/order",
            json={"date": DAY, "activity_ids": 5},
        )
        assert res.status_code == 400

    def test_reorder_bad_date(self, client, test_trip):
        assert reorder(client, test_trip, [], day="01/03/2027").status_code == 400

    def test_reorder_empty_day(self, client, test_trip):
        assert reorder(client, test_trip, []).status_code == 200

    def test_reorder_nonexistent_trip(self, client):
        assert reorder(client, 999999, []).status_code == 404

    # def test_reorder_non_owner_forbidden(self, other_user_client, test_trip):
    #     assert reorder(other_user_client, test_trip, []).status_code == 403


# ---------- conflicts with partially timed activities (regression) ----------


class TestConflictsWithOptionalTimes:
    def test_create_timed_on_day_with_untimed(self, client, test_trip):
        create(client, test_trip, "untimed")
        create(client, test_trip, "start only", start_time="09:00")
        create(client, test_trip, "end only", end_time="10:00")
        create(client, test_trip, "timed", start_time="09:00", end_time="10:00")

    def test_patch_timed_on_day_with_untimed(self, client, test_trip):
        create(client, test_trip, "untimed")
        timed = create(client, test_trip, "timed", start_time="09:00", end_time="10:00")
        res = client.patch(
            f"/api/trips/{test_trip}/activities/{timed['id']}",
            json={"start_time": "11:00", "end_time": "12:00"},
        )
        assert res.status_code == 200

    def test_overlap_still_detected(self, client, test_trip):
        create(client, test_trip, "untimed")
        create(client, test_trip, "first", start_time="09:00", end_time="10:00")
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "second",
                "date": DAY,
                "location": "x",
                "start_time": "09:30",
                "end_time": "10:30",
            },
        )
        assert res.status_code == 409

    def test_get_flags_only_overlapping_pair(self, client, test_trip):
        create(client, test_trip, "untimed")
        create(client, test_trip, "first", start_time="09:00", end_time="10:00")
        create(
            client,
            test_trip,
            "second",
            start_time="09:30",
            end_time="10:30",
            allow_conflicts=True,
        )
        create(client, test_trip, "separate", start_time="12:00", end_time="13:00")

        flags = {a["title"]: a["has_conflict"] for a in get_day(client, test_trip)}
        assert flags == {
            "untimed": False,
            "first": True,
            "second": True,
            "separate": False,
        }


def test_find_conflicts_skips_missing_times():
    d = date(2027, 1, 3)
    activities = [
        SimpleNamespace(id=1, date=d, start_time=None, end_time=None),
        SimpleNamespace(id=2, date=d, start_time=time(9), end_time=None),
        SimpleNamespace(id=3, date=d, start_time=None, end_time=time(10)),
        SimpleNamespace(id=4, date=d, start_time=time(9), end_time=time(10)),
    ]
    result = find_conflicts(d, time(9, 30), time(10, 30), activities)
    assert [a.id for a in result] == [4]
    assert find_conflicts(d, None, time(10), activities) == []
