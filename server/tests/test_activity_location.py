"""Tests for activity coordinates and location search (Story #16)."""

import pytest

DAY = "2027-01-03"
PURDUE = {"latitude": 40.4248, "longitude": -86.9109}


def create(client, trip_id, **extra):
    body = {"title": "Tour", "date": DAY, "location": "Purdue Memorial Union", **extra}
    return client.post(f"/api/trips/{trip_id}/activities", json=body)


def patch(client, trip_id, activity_id, body):
    return client.patch(f"/api/trips/{trip_id}/activities/{activity_id}", json=body)


class TestCreateCoordinates:
    def test_create_with_coordinates(self, client, test_trip):
        res = create(client, test_trip, **PURDUE)
        assert res.status_code == 201
        body = res.get_json()
        assert body["latitude"] == pytest.approx(40.4248)
        assert body["longitude"] == pytest.approx(-86.9109)

    def test_create_without_coordinates(self, client, test_trip):
        res = create(client, test_trip)
        assert res.status_code == 201
        assert res.get_json()["latitude"] is None
        assert res.get_json()["longitude"] is None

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
        assert create(client, test_trip, **coords).status_code == 400


class TestUpdateCoordinates:
    @pytest.fixture()
    def pinned(self, client, test_trip):
        res = create(client, test_trip, **PURDUE)
        assert res.status_code == 201
        return res.get_json()

    def test_title_only_keeps_pin(self, client, test_trip, pinned):
        res = patch(client, test_trip, pinned["id"], {"title": "Renamed"})
        assert res.status_code == 200
        assert res.get_json()["latitude"] == pytest.approx(PURDUE["latitude"])

    def test_location_change_without_coordinates_clears_pin(
        self, client, test_trip, pinned
    ):
        res = patch(client, test_trip, pinned["id"], {"location": "Somewhere else"})
        assert res.status_code == 200
        assert res.get_json()["latitude"] is None
        assert res.get_json()["longitude"] is None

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

    def test_explicit_null_coordinates_remove_pin(self, client, test_trip, pinned):
        res = patch(
            client, test_trip, pinned["id"], {"latitude": None, "longitude": None}
        )
        assert res.status_code == 200
        assert res.get_json()["latitude"] is None

    def test_same_location_text_keeps_pin(self, client, test_trip, pinned):
        res = patch(client, test_trip, pinned["id"], {"location": pinned["location"]})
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
