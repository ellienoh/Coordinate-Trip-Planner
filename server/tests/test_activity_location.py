"""Tests for activity coordinates and location search (Story #16)."""

from datetime import date

import pytest

from extensions import db as _db
from models import Activity

DAY = "2027-01-03"
PURDUE = {"latitude": 40.4248, "longitude": -86.9109}
PICKED = {"location": "Purdue Memorial Union", **PURDUE}


def create(client, trip_id, **extra):
    body = {"title": "Tour", "date": DAY, **extra}
    return client.post(f"/api/trips/{trip_id}/activities", json=body)


def patch(client, trip_id, activity_id, body):
    return client.patch(f"/api/trips/{trip_id}/activities/{activity_id}", json=body)


class TestCreateCoordinates:
    def test_create_with_picked_location(self, client, test_trip):
        res = create(client, test_trip, **PICKED)
        assert res.status_code == 201
        body = res.get_json()
        assert body["latitude"] == pytest.approx(40.4248)
        assert body["longitude"] == pytest.approx(-86.9109)

    def test_create_without_location(self, client, test_trip):
        res = create(client, test_trip)
        assert res.status_code == 201
        body = res.get_json()
        assert body["location"] is None
        assert body["latitude"] is None
        assert body["longitude"] is None

    def test_create_text_without_coordinates_rejected(self, client, test_trip):
        res = create(client, test_trip, location="Purdue Memorial Union")
        assert res.status_code == 400

    @pytest.mark.parametrize(
        "coords",
        [
            {"latitude": 40.4},  # only one
            {"longitude": -86.9},
            {"latitude": "40.4", "longitude": "-86.9"},  # strings
            {"latitude": True, "longitude": False},  # booleans
            {"latitude": 91, "longitude": 0},  # out of range
            {"latitude": 0, "longitude": -181},
        ],
    )
    def test_create_invalid_coordinates(self, client, test_trip, coords):
        res = create(client, test_trip, location="Purdue Memorial Union", **coords)
        assert res.status_code == 400


class TestUpdateCoordinates:
    @pytest.fixture()
    def pinned(self, client, test_trip):
        res = create(client, test_trip, **PICKED)
        assert res.status_code == 201
        return res.get_json()

    def test_title_only_keeps_pin(self, client, test_trip, pinned):
        res = patch(client, test_trip, pinned["id"], {"title": "Renamed"})
        assert res.status_code == 200
        assert res.get_json()["latitude"] == pytest.approx(PURDUE["latitude"])

    def test_location_text_only_rejected(self, client, test_trip, pinned):
        res = patch(client, test_trip, pinned["id"], {"location": "Somewhere else"})
        assert res.status_code == 400
        after = client.get(f"/api/trips/{test_trip}/activities").get_json()
        a = next(a for a in after["activities"] if a["id"] == pinned["id"])
        assert a["location"] == "Purdue Memorial Union"
        assert a["latitude"] == pytest.approx(PURDUE["latitude"])

    def test_location_change_with_coordinates_moves_pin(
        self, client, test_trip, pinned
    ):
        res = patch(
            client,
            test_trip,
            pinned["id"],
            {
                "location": "Downtown Lafayette",
                "latitude": 40.4193,
                "longitude": -86.8925,
            },
        )
        assert res.status_code == 200
        assert res.get_json()["latitude"] == pytest.approx(40.4193)

    def test_removing_pin_but_keeping_text_rejected(self, client, test_trip, pinned):
        res = patch(
            client, test_trip, pinned["id"], {"latitude": None, "longitude": None}
        )
        assert res.status_code == 400

    def test_clearing_location_removes_pin(self, client, test_trip, pinned):
        res = patch(
            client,
            test_trip,
            pinned["id"],
            {"location": "", "latitude": None, "longitude": None},
        )
        assert res.status_code == 200
        body = res.get_json()
        assert body["location"] is None
        assert body["latitude"] is None

    def test_same_location_text_keeps_pin(self, client, test_trip, pinned):
        res = patch(client, test_trip, pinned["id"], {"location": pinned["location"]})
        assert res.status_code == 200
        assert res.get_json()["latitude"] == pytest.approx(PURDUE["latitude"])

    def test_deleted_activity_not_returned(self, client, test_trip, pinned):
        client.delete(f"/api/trips/{test_trip}/activities/{pinned['id']}")
        res = client.get(f"/api/trips/{test_trip}/activities")
        assert all(a["id"] != pinned["id"] for a in res.get_json()["activities"])

    def test_get_includes_coordinates(self, client, test_trip, pinned):
        res = client.get(f"/api/trips/{test_trip}/activities")
        a = next(a for a in res.get_json()["activities"] if a["id"] == pinned["id"])
        assert a["latitude"] == pytest.approx(PURDUE["latitude"])


class TestLocationSearch:
    def test_returns_results(self, client, monkeypatch):
        fake = [{"display_name": "Purdue Memorial Union", **PURDUE}]
        monkeypatch.setattr("routes.geocode.search_locations", lambda q, limit=5: fake)
        res = client.get("/api/geocode/search?q=purdue")
        assert res.status_code == 200
        assert res.get_json()["results"] == fake

    def test_empty_query_rejected(self, client):
        assert client.get("/api/geocode/search?q=").status_code == 400

    def test_no_results(self, client, monkeypatch):
        monkeypatch.setattr("routes.geocode.search_locations", lambda q, limit=5: [])
        res = client.get("/api/geocode/search?q=asdfgh")
        assert res.status_code == 200
        assert res.get_json()["results"] == []


class TestLegacyActivityCompat:
    """Backward-compat: activities created before coordinates were required.

    These rows have location != NULL but latitude = NULL. Any PATCH — even a
    title-only change — must succeed without touching the location or pin.
    """

    @pytest.fixture()
    def legacy(self, app, test_trip):
        """Insert a legacy activity directly (bypasses the API's new XOR rule)."""
        with app.app_context():
            a = Activity(
                trip_id=test_trip,
                title="Old Tour",
                date=date(2027, 1, 3),
                location="Old Trailhead",
                latitude=None,
                longitude=None,
            )
            _db.session.add(a)
            _db.session.commit()
            activity_id = a.id

        yield {"id": activity_id, "trip_id": test_trip, "location": "Old Trailhead"}

    def test_title_only_patch_succeeds(self, client, test_trip, legacy):
        res = patch(client, test_trip, legacy["id"], {"title": "New Title"})
        assert res.status_code == 200
        assert res.get_json()["title"] == "New Title"

    def test_title_only_patch_preserves_location_and_pin(
        self, client, test_trip, legacy
    ):
        patch(client, test_trip, legacy["id"], {"title": "New Title"})
        acts = client.get(f"/api/trips/{test_trip}/activities").get_json()["activities"]
        a = next(x for x in acts if x["id"] == legacy["id"])
        assert a["location"] == "Old Trailhead"
        assert a["latitude"] is None

    def test_sending_same_location_text_succeeds(self, client, test_trip, legacy):
        # Frontend may echo back the existing location string; that must not fail.
        res = patch(
            client,
            test_trip,
            legacy["id"],
            {"title": "New Title", "location": "Old Trailhead"},
        )
        assert res.status_code == 200
        assert res.get_json()["location"] == "Old Trailhead"
        assert res.get_json()["latitude"] is None

    def test_changing_location_text_still_requires_coordinates(
        self, client, test_trip, legacy
    ):
        res = patch(client, test_trip, legacy["id"], {"location": "New Place"})
        assert res.status_code == 400

    def test_upgrading_legacy_activity_with_new_pin(self, client, test_trip, legacy):
        res = patch(
            client,
            test_trip,
            legacy["id"],
            {"location": "Purdue Memorial Union", **PURDUE},
        )
        assert res.status_code == 200
        body = res.get_json()
        assert body["location"] == "Purdue Memorial Union"
        assert body["latitude"] == pytest.approx(PURDUE["latitude"])

    def test_no_location_activity_can_be_edited(self, client, test_trip):
        res = create(client, test_trip)
        assert res.status_code == 201
        activity_id = res.get_json()["id"]
        res2 = patch(client, test_trip, activity_id, {"title": "Retitled"})
        assert res2.status_code == 200
        assert res2.get_json()["title"] == "Retitled"
        assert res2.get_json()["location"] is None
