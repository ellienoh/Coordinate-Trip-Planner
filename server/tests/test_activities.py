"""Tests for activity list, create, update, and delete endpoints."""

import pytest
from sqlalchemy import delete

from extensions import db as _db
from models import Activity, Trip

# Coordinates of a picked search result; a location must come with these.
PIN = {"latitude": 40.4248, "longitude": -86.9109}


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
            **PIN,
        },
    )
    assert res.status_code == 201, res.get_json()
    activity_id = res.get_json()["id"]
    yield {"id": activity_id, "trip_id": test_trip}

    with app.app_context():
        _db.session.execute(delete(Activity).where(Activity.id == activity_id))
        _db.session.commit()


def make_activity(client, trip_id, **overrides):
    """Create an activity through the API and return the response."""
    body = {
        "title": "Dinner",
        "date": "2027-01-03",
        "start_time": "19:00",
        "end_time": "21:00",
        "location": "The Restaurant",
        **PIN,
    }
    body.update(overrides)
    return client.post(f"/api/trips/{trip_id}/activities", json=body)


class TestListActivities:
    def test_returns_activities_in_order(self, client, test_trip):
        """GET returns activities sorted by date, then start time."""
        make_activity(
            client,
            test_trip,
            title="Late",
            date="2027-01-04",
            start_time="18:00",
            end_time="19:00",
        )
        make_activity(
            client,
            test_trip,
            title="Afternoon",
            date="2027-01-03",
            start_time="14:00",
            end_time="15:00",
        )
        make_activity(
            client,
            test_trip,
            title="Morning",
            date="2027-01-03",
            start_time="09:00",
            end_time="10:00",
        )

        res = client.get(f"/api/trips/{test_trip}/activities")

        assert res.status_code == 200
        titles = [a["title"] for a in res.get_json()["activities"]]
        assert titles == ["Morning", "Afternoon", "Late"]

    def test_empty_trip_returns_empty_list(self, client, test_trip):
        """GET on a trip with no activities returns an empty list."""
        res = client.get(f"/api/trips/{test_trip}/activities")
        assert res.status_code == 200
        assert res.get_json() == {"activities": []}

    def test_nonexistent_trip(self, client):
        """GET for a nonexistent trip returns 404."""
        res = client.get("/api/trips/999999/activities")
        assert res.status_code == 404


class TestActivityAccess:
    def test_logged_out_list(self, app, test_trip):
        """Logged-out users can't list activities."""
        anonymous = app.test_client()
        res = anonymous.get(f"/api/trips/{test_trip}/activities")
        assert res.status_code == 401

    def test_logged_out_create(self, app, test_trip):
        """Logged-out users can't create activities."""
        anonymous = app.test_client()
        assert make_activity(anonymous, test_trip).status_code == 401

    def test_logged_out_update(self, app, test_activity):
        """Logged-out users can't update activities."""
        anonymous = app.test_client()
        res = anonymous.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"title": "X"},
        )
        assert res.status_code == 401

    def test_other_user_list(self, diff_client, test_trip):
        """A user who doesn't own the trip gets 403 when listing."""
        res = diff_client.get(f"/api/trips/{test_trip}/activities")
        assert res.status_code == 403

    def test_other_user_create(self, diff_client, test_trip):
        """A user who doesn't own the trip gets 403 when creating."""
        assert make_activity(diff_client, test_trip).status_code == 403

    def test_other_user_update(self, diff_client, test_activity):
        """A user who doesn't own the trip gets 403 when updating."""
        res = diff_client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"title": "Hijacked"},
        )
        assert res.status_code == 403

    def test_logged_out_delete(self, app, test_activity):
        """Logged-out users can't delete activities."""
        anonymous = app.test_client()
        res = anonymous.delete(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}"
        )
        assert res.status_code == 401

    def test_other_user_delete(self, client, diff_client, test_activity):
        """A user who doesn't own the trip gets 403, and nothing is deleted."""
        trip_id = test_activity["trip_id"]
        res = diff_client.delete(
            f"/api/trips/{trip_id}/activities/{test_activity['id']}"
        )
        assert res.status_code == 403

        listing = client.get(f"/api/trips/{trip_id}/activities")
        assert len(listing.get_json()["activities"]) == 1

    def test_participant_cannot_delete(self, client, diff_client, test_activity):
        """A participant can view the itinerary but cannot delete activities."""
        trip_id = test_activity["trip_id"]
        added = client.post(
            f"/api/trips/{trip_id}/participants", json={"username": "s7_diff"}
        )
        assert added.status_code == 201

        res = diff_client.delete(
            f"/api/trips/{trip_id}/activities/{test_activity['id']}"
        )
        assert res.status_code == 403

        listing = client.get(f"/api/trips/{trip_id}/activities")
        assert len(listing.get_json()["activities"]) == 1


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
                **PIN,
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
                **PIN,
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
                **PIN,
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
                **PIN,
            },
        )
        assert res.status_code == 400

    def test_create_without_times(self, client, test_trip):
        """An activity with no times is created."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={"title": "Walk", "date": "2027-01-03", "location": "Park", **PIN},
        )
        assert res.status_code == 201
        body = res.get_json()
        assert body["start_time"] is None
        assert body["end_time"] is None

    def test_create_without_start_time(self, client, test_trip):
        """An activity with only an end time (a deadline) is created."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "Walk",
                "date": "2027-01-03",
                "end_time": "10:00",
                "location": "Park",
                **PIN,
            },
        )
        assert res.status_code == 201
        body = res.get_json()
        assert body["start_time"] is None
        assert body["end_time"] == "10:00"

    def test_create_without_end_time(self, client, test_trip):
        """An activity with only a start time is created"""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "Walk",
                "date": "2027-01-03",
                "start_time": "09:00",
                "location": "Park",
                **PIN,
            },
        )
        assert res.status_code == 201
        body = res.get_json()
        assert body["end_time"] is None
        assert body["start_time"] == "09:00"

    def test_create_empty_string_times_treated_as_missing(self, client, test_trip):
        """Empty-string times (what an empty <input type="time"> sends) mean no time."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "Walk",
                "date": "2027-01-03",
                "location": "Park",
                **PIN,
                "start_time": "",
                "end_time": "",
            },
        )
        assert res.status_code == 201
        assert res.get_json()["start_time"] is None

    def test_create_end_before_start_rejected(self, client, test_trip):
        """When both times are given, end must be after start."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "Walk",
                "date": "2027-01-03",
                "location": "Park",
                **PIN,
                "start_time": "11:00",
                "end_time": "10:00",
            },
        )
        assert res.status_code == 400

    def test_create_missing_location(self, client, test_trip):
        """An activity without a location is created with no location or pin."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "Walk",
                "date": "2027-01-03",
                "start_time": "09:00",
                "end_time": "10:00",
            },
        )
        assert res.status_code == 201
        body = res.get_json()
        assert body["location"] is None
        assert body["latitude"] is None
        assert body["longitude"] is None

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
                **PIN,
            },
        )
        assert res.status_code == 400

    def test_create_empty_location(self, client, test_trip):
        """A whitespace-only location counts as no location."""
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
        assert res.status_code == 201
        assert res.get_json()["location"] is None

    def test_create_location_without_coordinates(self, client, test_trip):
        """Typed text that wasn't picked from search is rejected."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={"title": "Walk", "date": "2027-01-03", "location": "Park"},
        )
        assert res.status_code == 400

    def test_create_coordinates_without_location(self, client, test_trip):
        """Coordinates with no location name are rejected."""
        res = client.post(
            f"/api/trips/{test_trip}/activities",
            json={"title": "Walk", "date": "2027-01-03", **PIN},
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
                **PIN,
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
                **PIN,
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
                **PIN,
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
                **PIN,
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
                **PIN,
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
                **PIN,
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
                **PIN,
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
                **PIN,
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
                **PIN,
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
                **PIN,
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

    def test_update_clear_start_time(self, client, test_activity):
        """PATCH where clearing start time returns 200."""
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"start_time": None, "end_time": "14:00"},
        )
        assert res.status_code == 200
        data = res.get_json()
        assert data["start_time"] is None
        assert data["end_time"] == "14:00"

    def test_update_end_before_existing_start_rejected(self, client, test_activity):
        """PATCH where updated end thats before start returns 400 (start is 09:00)"""
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"end_time": "08:00"},
        )
        assert res.status_code == 400

    def test_update_location(self, client, test_activity):
        """PATCH with a new picked location returns 200."""
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"location": "New Spot", **PIN},
        )
        assert res.status_code == 200
        assert res.get_json()["location"] == "New Spot"

    def test_update_location_text_only_rejected(self, client, app, test_activity):
        """Changing the text without picking a place returns 400 and changes nothing."""
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"location": "New Spot"},
        )
        assert res.status_code == 400
        with app.app_context():
            assert (
                _db.session.get(Activity, test_activity["id"]).location == "Trailhead"
            )

    def test_update_remove_pin_only_rejected(self, client, test_activity):
        """Removing the pin but keeping the text returns 400."""
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"latitude": None, "longitude": None},
        )
        assert res.status_code == 400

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
                **PIN,
                **PIN,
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
        """PATCH with an empty location removes the location and its pin."""
        res = client.patch(
            f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}",
            json={"location": ""},
        )
        assert res.status_code == 200
        body = res.get_json()
        assert body["location"] is None
        assert body["latitude"] is None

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
            json={"title": "x" * 200, "location": "y" * 500, **PIN},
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


class TestDeleteActivity:
    def test_delete_success(self, client, test_activity):
        """DELETE removes the activity, and it no longer appears in the list."""
        trip_id = test_activity["trip_id"]
        res = client.delete(f"/api/trips/{trip_id}/activities/{test_activity['id']}")
        assert res.status_code == 200
        assert res.get_json() == {"success": True}

        listing = client.get(f"/api/trips/{trip_id}/activities")
        assert listing.get_json() == {"activities": []}

    def test_delete_twice_returns_404(self, client, test_activity):
        """Deleting an already-deleted activity returns 404."""
        url = f"/api/trips/{test_activity['trip_id']}/activities/{test_activity['id']}"
        assert client.delete(url).status_code == 200
        assert client.delete(url).status_code == 404

    def test_delete_only_removes_that_activity(self, client, test_trip):
        """Other activities on the same trip are left alone."""
        keep_id = make_activity(
            client, test_trip, title="Keep", start_time="09:00", end_time="10:00"
        ).get_json()["id"]
        remove_id = make_activity(
            client, test_trip, title="Remove", start_time="11:00", end_time="12:00"
        ).get_json()["id"]

        res = client.delete(f"/api/trips/{test_trip}/activities/{remove_id}")
        assert res.status_code == 200

        activities = client.get(f"/api/trips/{test_trip}/activities").get_json()
        assert [a["id"] for a in activities["activities"]] == [keep_id]

    def test_delete_nonexistent_activity(self, client, test_trip):
        """DELETE for an activity that doesn't exist returns 404."""
        res = client.delete(f"/api/trips/{test_trip}/activities/999999")
        assert res.status_code == 404

    def test_delete_nonexistent_trip(self, client):
        """DELETE under a trip that doesn't exist returns 404."""
        res = client.delete("/api/trips/999999/activities/1")
        assert res.status_code == 404

    def test_delete_with_wrong_trip_id(self, client, test_activity):
        """An activity can't be deleted through a different trip's URL."""
        other = client.post(
            "/api/trips",
            json={
                "title": "Other Trip",
                "start_date": "2027-02-01",
                "end_date": "2027-02-05",
            },
        )
        assert other.status_code == 201, other.get_json()
        other_id = other.get_json()["id"]

        res = client.delete(f"/api/trips/{other_id}/activities/{test_activity['id']}")
        assert res.status_code == 404

        listing = client.get(f"/api/trips/{test_activity['trip_id']}/activities")
        assert len(listing.get_json()["activities"]) == 1


class TestActivityNote:
    def note_url(self, activity):
        return f"/api/trips/{activity['trip_id']}/activities/{activity['id']}/note"

    def test_set_note(self, client, app, test_activity):
        """PATCH saves the note on the activity."""
        res = client.patch(self.note_url(test_activity), json={"note": "Bring water"})
        assert res.status_code == 200
        assert res.get_json()["note"] == "Bring water"
        with app.app_context():
            assert _db.session.get(Activity, test_activity["id"]).note == "Bring water"

    def test_note_only_applies_to_that_activity(self, client, test_trip, test_activity):
        """Other activities on the trip don't get the note."""
        other_id = make_activity(
            client, test_trip, start_time="13:00", end_time="14:00"
        ).get_json()["id"]

        client.patch(self.note_url(test_activity), json={"note": "Only here"})

        activities = client.get(f"/api/trips/{test_trip}/activities").get_json()
        notes = {a["id"]: a["note"] for a in activities["activities"]}
        assert notes[test_activity["id"]] == "Only here"
        assert notes[other_id] is None

    def test_empty_note_removes_it(self, client, app, test_activity):
        """Saving an empty note deletes it from the database."""
        client.patch(self.note_url(test_activity), json={"note": "Bring water"})
        res = client.patch(self.note_url(test_activity), json={"note": ""})
        assert res.status_code == 200
        assert res.get_json()["note"] is None
        with app.app_context():
            assert _db.session.get(Activity, test_activity["id"]).note is None

    def test_note_too_long(self, client, test_activity):
        """A note over 500 characters returns 400."""
        res = client.patch(self.note_url(test_activity), json={"note": "x" * 501})
        assert res.status_code == 400

    def test_note_ignores_conflicts(self, client, test_trip, test_activity):
        """Saving a note on an overlapping activity doesn't return 409."""
        make_activity(
            client,
            test_trip,
            date="2027-01-05",
            start_time="10:00",
            end_time="11:00",
            allow_conflicts=True,
        )
        res = client.patch(self.note_url(test_activity), json={"note": "Still works"})
        assert res.status_code == 200

    def test_note_other_user(self, diff_client, test_activity):
        """A user who doesn't own the trip gets 403."""
        res = diff_client.patch(self.note_url(test_activity), json={"note": "X"})
        assert res.status_code == 403

    def test_create_with_note(self, client, test_trip):
        """POST with a note stores it on the new activity."""
        res = make_activity(client, test_trip, note="Reservation at 7")
        assert res.status_code == 201
        assert res.get_json()["note"] == "Reservation at 7"

    def test_create_note_too_long(self, client, test_trip):
        """POST with a note over 500 characters returns 400."""
        response = make_activity(client, test_trip, note="x" * 501)
        assert response.status_code == 400

    def test_update_conflict_without_override(self, client, test_trip, test_activity):
        """PATCH that would create a conflict returns 409 unless explicitly allowed."""
        make_activity(
            client,
            test_trip,
            date="2027-01-05",
            start_time="10:00",
            end_time="11:00",
            allow_conflicts=True,
        )
        response = client.patch(
            f"/api/trips/{test_trip}/activities/{test_activity['id']}",
            json={
                "title": "Updated",
                "date": "2027-01-05",
                "location": "Updated location",
                **PIN,
                **PIN,
                "start_time": "10:30",
                "end_time": "11:30",
            },
        )
        assert response.status_code == 409

    def test_create_conflict_without_override(self, client, test_trip):
        """A conflicting timed activity is rejected unless explicitly allowed."""
        assert (
            make_activity(
                client,
                test_trip,
                date="2027-01-05",
                start_time="10:00",
                end_time="11:00",
            ).status_code
            == 201
        )
        response = make_activity(
            client,
            test_trip,
            date="2027-01-05",
            start_time="10:30",
            end_time="11:30",
        )
        assert response.status_code == 409

    def test_note_missing_activity(self, client, test_trip):
        """PATCH for a nonexistent activity returns 404."""
        response = client.patch(
            f"/api/trips/{test_trip}/activities/999999/note",
            json={"note": "Missing"},
        )
        assert response.status_code == 404

    def test_organization_member_can_list_activities(
        self, client, member_client, open_organization
    ):
        """A member of an organization can list activities for a trip in that org."""
        assert (
            member_client.post(f"/api/orgs/{open_organization}/join").status_code == 200
        )
        create = client.post(
            f"/api/orgs/{open_organization}/trips",
            json={
                "title": "Official",
                "start_date": "2027-02-01",
                "end_date": "2027-02-02",
            },
        )
        trip_id = create.get_json()["id"]
        response = member_client.get(f"/api/trips/{trip_id}/activities")
        assert response.status_code == 200
