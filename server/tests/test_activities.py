"""Tests for activity create and update endpoints."""

import pytest
from sqlalchemy import delete

from extensions import db as _db
from models import Activity, Trip


@pytest.fixture()
def test_activity(client, app, test_trip):
    """Create an activity via the API and clean up afterward."""
    res = client.post(
        f"/api/trips/{test_trip}/activities",
        json={
            "title": "Hike",
            "date": "2027-01-05",
            "start_time": "09:00",
            "end_time": "12:00",
            "location": "Trailhead",
        },
    )
    assert res.status_code == 201, res.get_json()
    activity_id = res.get_json()["id"]
    yield {"id": activity_id, "trip_id": test_trip}

    with app.app_context():
        _db.session.execute(delete(Activity).where(Activity.id == activity_id))
        _db.session.commit()


class TestCreateActivity:
    def test_create_success(self, client, test_trip):
        """POST returns 201 with all five fields echoed back."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "Dinner",
                "date": "2027-01-03",
                "start_time": "19:00",
                "end_time": "21:00",
                "location": "The Restaurant",
            },
        )
        assert res.status_code == 201, res.get_data(as_text=True)
        data = res.get_json()
        assert data["title"] == "Dinner"
        assert data["date"] == "2027-01-03"
        assert data["start_time"] == "19:00"
        assert data["end_time"] == "21:00"
        assert data["location"] == "The Restaurant"
        assert data["trip_id"] == test_trip
        assert "id" in data
        assert "created_at" in data

    def test_create_persists_to_db(self, client, app, test_trip):
        """Created activity is retrievable directly from the database."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "Museum",
                "date": "2027-01-04",
                "start_time": "10:00",
                "end_time": "13:00",
                "location": "Art Museum",
            },
        )
        assert res.status_code == 201
        activity_id = res.get_json()["id"]

        with app.app_context():
            activity = _db.session.get(Activity, activity_id)
            assert activity is not None
            assert activity.title == "Museum"
            assert activity.location == "Art Museum"
            assert activity.trip_id == test_trip
            _db.session.execute(delete(Activity).where(Activity.id == activity_id))
            _db.session.commit()

    def test_create_missing_title(self, client, test_trip):
        """Missing title returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "date": "2027-01-03",
                "start_time": "09:00",
                "end_time": "10:00",
                "location": "Park",
            },
        )
        assert res.status_code == 400

    def test_create_missing_date(self, client, test_trip):
        """Missing date returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "Walk",
                "start_time": "09:00",
                "end_time": "10:00",
                "location": "Park",
            },
        )
        assert res.status_code == 400

    def test_create_missing_start_time(self, client, test_trip):
        """Missing start_time returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "Walk",
                "date": "2027-01-03",
                "end_time": "10:00",
                "location": "Park",
            },
        )
        assert res.status_code == 400

    def test_create_missing_end_time(self, client, test_trip):
        """Missing end_time returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "Walk",
                "date": "2027-01-03",
                "start_time": "09:00",
                "location": "Park",
            },
        )
        assert res.status_code == 400

    def test_create_missing_location(self, client, test_trip):
        """Missing location returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "Walk",
                "date": "2027-01-03",
                "start_time": "09:00",
                "end_time": "10:00",
            },
        )
        assert res.status_code == 400

    def test_create_empty_title(self, client, test_trip):
        """Whitespace-only title returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "   ",
                "date": "2027-01-03",
                "start_time": "09:00",
                "end_time": "10:00",
                "location": "Park",
            },
        )
        assert res.status_code == 400

    def test_create_empty_location(self, client, test_trip):
        """Whitespace-only location returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "Walk",
                "date": "2027-01-03",
                "start_time": "09:00",
                "end_time": "10:00",
                "location": "  ",
            },
        )
        assert res.status_code == 400

    def test_create_title_too_long(self, client, test_trip):
        """Title over 200 characters returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "x" * 201,
                "date": "2027-01-03",
                "start_time": "09:00",
                "end_time": "10:00",
                "location": "Park",
            },
        )
        assert res.status_code == 400
        assert "200" in res.get_json()["error"]

    def test_create_location_too_long(self, client, test_trip):
        """Location over 500 characters returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "Walk",
                "date": "2027-01-03",
                "start_time": "09:00",
                "end_time": "10:00",
                "location": "x" * 501,
            },
        )
        assert res.status_code == 400
        assert "500" in res.get_json()["error"]

    def test_create_maximum_lengths_allowed(self, client, test_trip):
        """A 200-character title and 500-character location are accepted."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "x" * 200,
                "date": "2027-01-03",
                "start_time": "09:00",
                "end_time": "10:00",
                "location": "y" * 500,
            },
        )
        assert res.status_code == 201

    def test_create_invalid_date(self, client, test_trip):
        """Non-ISO date format returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "Walk",
                "date": "01-03-2027",
                "start_time": "09:00",
                "end_time": "10:00",
                "location": "Park",
            },
        )
        assert res.status_code == 400

    def test_create_invalid_start_time(self, client, test_trip):
        """Non-HH:MM start_time returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "Walk",
                "date": "2027-01-03",
                "start_time": "9am",
                "end_time": "10:00",
                "location": "Park",
            },
        )
        assert res.status_code == 400

    def test_create_invalid_end_time(self, client, test_trip):
        """Non-HH:MM end_time returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "Walk",
                "date": "2027-01-03",
                "start_time": "09:00",
                "end_time": "10pm",
                "location": "Park",
            },
        )
        assert res.status_code == 400

    def test_create_nonexistent_trip(self, client):
        """Creating an activity for a nonexistent trip returns 404."""
        res = client.post(
            "/api/trips/999999/activities",
            json={
                "title": "Walk",
                "date": "2027-01-03",
                "start_time": "09:00",
                "end_time": "10:00",
                "location": "Park",
            },
        )
        assert res.status_code == 404

    def test_create_null_field(self, client, test_trip):
        """POST with a null JSON value for a required field returns 400, not 500."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": None,
                "date": "2027-01-03",
                "start_time": "09:00",
                "end_time": "10:00",
                "location": "Park",
            },
        )
        assert res.status_code == 400

    def test_create_start_after_end(self, client, test_trip):
        """POST where start_time is after end_time returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "Walk",
                "date": "2027-01-03",
                "start_time": "14:00",
                "end_time": "09:00",
                "location": "Park",
            },
        )
        assert res.status_code == 400

    def test_create_start_equals_end(self, client, test_trip):
        """POST where start_time equals end_time returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "Walk",
                "date": "2027-01-03",
                "start_time": "10:00",
                "end_time": "10:00",
                "location": "Park",
            },
        )
        assert res.status_code == 400


class TestUpdateActivity:
    def test_update_title(self, client, test_activity):
        """PATCH with a new title returns 200 with updated title."""
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"title": "Updated Hike"},
        )
        assert res.status_code == 200
        assert res.get_json()["title"] == "Updated Hike"

    def test_update_date(self, client, test_activity):
        """PATCH with a new date returns 200 with updated date."""
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"date": "2027-01-06"},
        )
        assert res.status_code == 200
        assert res.get_json()["date"] == "2027-01-06"

    def test_update_times(self, client, test_activity):
        """PATCH with new start/end times returns 200."""
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"start_time": "10:00", "end_time": "14:00"},
        )
        assert res.status_code == 200
        data = res.get_json()
        assert data["start_time"] == "10:00"
        assert data["end_time"] == "14:00"

    def test_update_location(self, client, test_activity):
        """PATCH with a new location returns 200."""
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"location": "New Spot"},
        )
        assert res.status_code == 200
        assert res.get_json()["location"] == "New Spot"

    def test_update_all_fields(self, client, test_activity):
        """PATCH with all five fields updates everything."""
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={
                "title": "Night Walk",
                "date": "2027-01-07",
                "start_time": "20:00",
                "end_time": "22:00",
                "location": "City Park",
            },
        )
        assert res.status_code == 200
        data = res.get_json()
        assert data["title"] == "Night Walk"
        assert data["date"] == "2027-01-07"
        assert data["start_time"] == "20:00"
        assert data["end_time"] == "22:00"
        assert data["location"] == "City Park"

    def test_update_persists_to_db(self, client, app, test_activity):
        """PATCH change is readable from the database afterward."""
        client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"title": "Persisted Update"},
        )
        with app.app_context():
            activity = _db.session.get(Activity, test_activity["id"])
            assert activity.title == "Persisted Update"

    def test_update_nonexistent_trip(self, client, test_activity):
        """PATCH for a nonexistent trip returns 404."""
        res = client.patch(
            f"/api/trips/999999/activities/{test_activity['id']}",
            json={"title": "X"},
        )
        assert res.status_code == 404

    def test_update_nonexistent_activity(self, client, test_trip):
        """PATCH for a nonexistent activity returns 404."""
        res = client.patch(
            f"/api/trips/{test_trip}/activities/999999",
            json={"title": "X"},
        )
        assert res.status_code == 404

    def test_update_activity_wrong_trip(self, client, app, test_activity):
        """Activity is not reachable via a different trip's URL."""
        other_res = client.post(
            "/api/trips",
            json={
                "title": "Other Trip",
                "start_date": "2028-01-01",
                "end_date": "2028-01-05",
            },
        )
        assert other_res.status_code == 201
        other_trip_id = other_res.get_json()["id"]
        try:
            res = client.patch(
                f"/api/trips/{other_trip_id}/activities/{test_activity['id']}",
                json={"title": "Should fail"},
            )
            assert res.status_code == 404
        finally:
            with app.app_context():
                _db.session.execute(delete(Trip).where(Trip.id == other_trip_id))
                _db.session.commit()

    def test_update_invalid_date(self, client, test_activity):
        """PATCH with a non-ISO date returns 400."""
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"date": "January 5 2027"},
        )
        assert res.status_code == 400

    def test_update_invalid_start_time(self, client, test_activity):
        """PATCH with a non-HH:MM start_time returns 400."""
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"start_time": "9am"},
        )
        assert res.status_code == 400

    def test_update_invalid_end_time(self, client, test_activity):
        """PATCH with a non-HH:MM end_time returns 400."""
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"end_time": "10pm"},
        )
        assert res.status_code == 400

    def test_update_empty_title(self, client, test_activity):
        """PATCH with whitespace-only title returns 400."""
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"title": "  "},
        )
        assert res.status_code == 400

    def test_update_empty_location(self, client, test_activity):
        """PATCH with empty location string returns 400."""
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"location": ""},
        )
        assert res.status_code == 400

    def test_update_title_too_long(self, client, test_activity):
        """PATCH with a title over 200 characters returns 400."""
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"title": "x" * 201},
        )
        assert res.status_code == 400
        assert "200" in res.get_json()["error"]

    def test_update_location_too_long(self, client, test_activity):
        """PATCH with a location over 500 characters returns 400."""
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"location": "x" * 501},
        )
        assert res.status_code == 400
        assert "500" in res.get_json()["error"]

    def test_update_maximum_lengths_allowed(self, client, test_activity):
        """PATCH with a 200-character title and 500-character location works."""
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"title": "x" * 200, "location": "y" * 500},
        )
        assert res.status_code == 200

    def test_update_null_field(self, client, test_activity):
        """PATCH with a null JSON value returns 400, not 500."""
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"title": None},
        )
        assert res.status_code == 400

    def test_update_start_after_end(self, client, test_activity):
        """PATCH that would make start_time >= end_time returns 400.

        test_activity has start=09:00 end=12:00; moving start to 23:00 crosses end.
        """
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"start_time": "23:00"},
        )
        assert res.status_code == 400

    def test_update_end_before_start(self, client, test_activity):
        """PATCH that would make end_time <= start_time returns 400.

        test_activity has start=09:00 end=12:00; moving end to 08:00 crosses start.
        """
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"end_time": "08:00"},
        )
        assert res.status_code == 400
