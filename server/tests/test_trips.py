"""Tests for trip, invitation, and participant endpoints."""


class TestGetTrip:
    def test_get_trip_success(self, client, test_trip):
        """GET /api/trips/<id> returns trip details."""
        res = client.get(f"/api/trips/{test_trip}")
        assert res.status_code == 200
        data = res.get_json()
        assert data["id"] == test_trip
        assert data["title"] == "Story7 Test Trip"
        assert data["start_date"] == "2027-01-01"
        assert data["end_date"] == "2027-01-10"

    def test_get_trip_not_found(self, client):
        """GET for a nonexistent trip returns 404."""
        res = client.get("/api/trips/999999")
        assert res.status_code == 404


class TestTripInvitations:
    def test_invite_success(self, client, test_trip, test_user):
        """Inviting an existing user returns 201 with a pending invitation only.
        Story #8 handles acceptance and participant conversion."""
        res = client.post(
            f"/api/trips/{test_trip}/invitations",
            json={"username": test_user["username"]},
        )
        assert res.status_code == 201
        data = res.get_json()
        assert data["invitee_username"] == test_user["username"]
        assert data["trip_id"] == test_trip
        assert data["status"] == "pending"

        parts_res = client.get(f"/api/trips/{test_trip}/participants")
        usernames = [p["username"] for p in parts_res.get_json()["participants"]]
        assert test_user["username"] not in usernames

    def test_invite_nonexistent_user(self, client, test_trip):
        """Inviting a username that doesn't exist returns 404."""
        res = client.post(
            f"/api/trips/{test_trip}/invitations",
            json={"username": "nobody_s7_xyz"},
        )
        assert res.status_code == 404

    def test_invite_duplicate(self, client, test_trip, test_user):
        """A second pending invitation for the same user returns 409."""
        client.post(
            f"/api/trips/{test_trip}/invitations",
            json={"username": test_user["username"]},
        )
        res = client.post(
            f"/api/trips/{test_trip}/invitations",
            json={"username": test_user["username"]},
        )
        assert res.status_code == 409

    def test_invite_missing_username(self, client, test_trip):
        """POST with empty body returns 400."""
        res = client.post(f"/api/trips/{test_trip}/invitations", json={})
        assert res.status_code == 400

    def test_invite_nonexistent_trip(self, client, test_user):
        """Inviting to a trip that doesn't exist returns 404."""
        res = client.post(
            "/api/trips/999999/invitations",
            json={"username": test_user["username"]},
        )
        assert res.status_code == 404


class TestTripParticipants:
    def test_add_participant_success(self, client, test_trip, test_user):
        """Adding a participant returns 201 with participant data."""
        res = client.post(
            f"/api/trips/{test_trip}/participants",
            json={"username": test_user["username"]},
        )
        assert res.status_code == 201
        data = res.get_json()
        assert data["username"] == test_user["username"]
        assert data["trip_id"] == test_trip

    def test_add_participant_duplicate(self, client, test_trip, test_user):
        """Adding the same participant twice returns 409."""
        client.post(
            f"/api/trips/{test_trip}/participants",
            json={"username": test_user["username"]},
        )
        res = client.post(
            f"/api/trips/{test_trip}/participants",
            json={"username": test_user["username"]},
        )
        assert res.status_code == 409

    def test_add_participant_nonexistent_trip(self, client, test_user):
        """Adding a participant to a nonexistent trip returns 404."""
        res = client.post(
            "/api/trips/999999/participants",
            json={"username": test_user["username"]},
        )
        assert res.status_code == 404

    def test_list_participants(self, client, test_trip, test_user):
        """GET participants returns the added participant."""
        client.post(
            f"/api/trips/{test_trip}/participants",
            json={"username": test_user["username"]},
        )
        res = client.get(f"/api/trips/{test_trip}/participants")
        assert res.status_code == 200
        usernames = [p["username"] for p in res.get_json()["participants"]]
        assert test_user["username"] in usernames

    def test_remove_participant_disabled(self, client, test_trip, test_user):
        """DELETE participant returns 501 until trip ownership is implemented."""
        res = client.delete(
            f"/api/trips/{test_trip}/participants/{test_user['username']}"
        )
        assert res.status_code == 501
