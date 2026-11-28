"""Tests for public-trip search by activity location and trip dates."""

from datetime import date

from extensions import db as _db
from models import Activity, Trip


def _add_trip(
    app,
    owner_id,
    title,
    start_date,
    end_date,
    *,
    is_public=True,
    locations=("Purdue Memorial Union",),
):
    with app.app_context():
        trip = Trip(
            title=title,
            start_date=date.fromisoformat(start_date),
            end_date=date.fromisoformat(end_date),
            is_public=is_public,
            owner_id=owner_id,
        )
        _db.session.add(trip)
        _db.session.flush()
        for index, location in enumerate(locations):
            _db.session.add(
                Activity(
                    trip_id=trip.id,
                    title=f"Activity {index}",
                    date=trip.start_date,
                    location=location,
                )
            )
        _db.session.commit()
        return trip.id


class TestPublicTripSearch:
    def test_search_returns_public_trips_across_users_once(
        self, app, client, member_client
    ):
        member_id = member_client.get("/api/auth/me").get_json()["id"]
        owner_id = client.get("/api/auth/me").get_json()["id"]
        matching_id = _add_trip(
            app,
            member_id,
            "Matching Trip",
            "2027-01-01",
            "2027-01-05",
            locations=("Purdue Memorial Union", "Purdue Memorial Union Cafe"),
        )
        _add_trip(
            app,
            owner_id,
            "Private Trip",
            "2027-01-01",
            "2027-01-05",
            is_public=False,
        )
        _add_trip(
            app,
            owner_id,
            "No Location Trip",
            "2027-01-01",
            "2027-01-05",
            locations=(),
        )

        response = client.get(
            "/api/trips/search_public_trips?location=memorial%20union"
        )

        assert response.status_code == 200
        trips = response.get_json()["trips"]
        assert [trip["id"] for trip in trips] == [matching_id]
        assert trips[0]["title"] == "Matching Trip"

    def test_date_bounds_are_inclusive_and_can_be_supplied_independently(
        self, app, client, member_client
    ):
        member_id = member_client.get("/api/auth/me").get_json()["id"]
        inside_id = _add_trip(app, member_id, "Inside", "2027-01-10", "2027-01-20")
        _add_trip(app, member_id, "Starts Too Early", "2027-01-09", "2027-01-15")
        _add_trip(app, member_id, "Ends Too Late", "2027-01-15", "2027-01-21")

        bounded = client.get(
            "/api/trips/search_public_trips"
            "?location=Purdue&start_date=2027-01-10&end_date=2027-01-20"
        )
        assert [trip["id"] for trip in bounded.get_json()["trips"]] == [inside_id]

        start_only = client.get(
            "/api/trips/search_public_trips?location=Purdue&start_date=2027-01-10"
        )
        assert {trip["title"] for trip in start_only.get_json()["trips"]} == {
            "Inside",
            "Ends Too Late",
        }

        end_only = client.get(
            "/api/trips/search_public_trips?location=Purdue&end_date=2027-01-20"
        )
        assert {trip["title"] for trip in end_only.get_json()["trips"]} == {
            "Inside",
            "Starts Too Early",
        }

    def test_invalid_or_reversed_dates_return_bad_request(self, client):
        invalid = client.get(
            "/api/trips/search_public_trips?location=Purdue&start_date=not-a-date"
        )
        reversed_range = client.get(
            "/api/trips/search_public_trips"
            "?location=Purdue&start_date=2027-01-20&end_date=2027-01-10"
        )

        assert invalid.status_code == 400
        assert reversed_range.status_code == 400
        assert client.get("/api/trips/search_public_trips").status_code == 400
