"""Tests for trip suggestion endpoints (Story #8, Task 4)."""


class TestSubmitSuggestion:
    def test_participant_can_submit(self, participant_client, test_trip):
        """A trip participant can submit a suggestion and receives 201."""
        res = participant_client.post(
            f"/api/trips/{test_trip}/suggestions",
            json={"note": "Please extend the trip by two days."},
        )
        assert res.status_code == 201
        data = res.get_json()
        assert data["note"] == "Please extend the trip by two days."
        assert data["status"] == "pending"
        assert data["trip_id"] == test_trip

    def test_invitee_with_pending_invitation_can_submit(
        self, invited_client, test_trip
    ):
        """A user with a pending invitation can submit a suggestion."""
        c, username = invited_client
        res = c.post(
            f"/api/trips/{test_trip}/suggestions",
            json={"note": "Can we change the budget?"},
        )
        assert res.status_code == 201
        data = res.get_json()
        assert data["submitter_username"] == username
        assert data["status"] == "pending"

    def test_owner_cannot_submit(self, client, test_trip):
        """The trip owner is not allowed to submit suggestions to their own trip."""
        res = client.post(
            f"/api/trips/{test_trip}/suggestions",
            json={"note": "I want to change the title."},
        )
        assert res.status_code == 403
        assert "owner" in res.get_json()["error"].lower()

    def test_logged_out_cannot_submit(self, logged_out_client, test_trip):
        """Unauthenticated requests are rejected with 401."""
        res = logged_out_client.post(
            f"/api/trips/{test_trip}/suggestions",
            json={"note": "Some suggestion."},
        )
        assert res.status_code == 401

    def test_stranger_cannot_submit(self, diff_client, test_trip):
        """A user who is neither a participant nor an invitee is denied with 403."""
        res = diff_client.post(
            f"/api/trips/{test_trip}/suggestions",
            json={"note": "Change the destination."},
        )
        assert res.status_code == 403

    def test_empty_note_rejected(self, participant_client, test_trip):
        """A blank note returns 400."""
        res = participant_client.post(
            f"/api/trips/{test_trip}/suggestions",
            json={"note": "   "},
        )
        assert res.status_code == 400
        assert "note" in res.get_json()["error"].lower()

    def test_missing_note_rejected(self, participant_client, test_trip):
        """A request with no note field returns 400."""
        res = participant_client.post(
            f"/api/trips/{test_trip}/suggestions",
            json={},
        )
        assert res.status_code == 400

    def test_note_too_long_rejected(self, participant_client, test_trip):
        """A note exceeding 2000 characters returns 400."""
        res = participant_client.post(
            f"/api/trips/{test_trip}/suggestions",
            json={"note": "x" * 2001},
        )
        assert res.status_code == 400
        assert "2000" in res.get_json()["error"]

    def test_note_at_max_length_accepted(self, participant_client, test_trip):
        """A note of exactly 2000 characters is accepted."""
        res = participant_client.post(
            f"/api/trips/{test_trip}/suggestions",
            json={"note": "a" * 2000},
        )
        assert res.status_code == 201

    def test_nonexistent_trip_returns_404(self, participant_client):
        """Submitting to a non-existent trip returns 404."""
        res = participant_client.post(
            "/api/trips/999999/suggestions",
            json={"note": "This trip does not exist."},
        )
        assert res.status_code == 404

    def test_response_shape(self, participant_client, test_trip):
        """Response body includes all expected fields."""
        res = participant_client.post(
            f"/api/trips/{test_trip}/suggestions",
            json={"note": "Add a hotel stop."},
        )
        assert res.status_code == 201
        data = res.get_json()
        expected = (
            "id",
            "trip_id",
            "submitter_username",
            "note",
            "status",
            "created_at",
        )
        for key in expected:
            assert key in data, f"missing key: {key}"

    def test_suggestion_does_not_modify_trip(
        self, participant_client, client, test_trip
    ):
        """Submitting a suggestion leaves trip details unchanged (AC 5)."""
        before = client.get(f"/api/trips/{test_trip}").get_json()

        participant_client.post(
            f"/api/trips/{test_trip}/suggestions",
            json={"note": "Move everything a week later."},
        )

        after = client.get(f"/api/trips/{test_trip}").get_json()
        assert after["title"] == before["title"]
        assert after["start_date"] == before["start_date"]
        assert after["end_date"] == before["end_date"]
        assert after["budget"] == before["budget"]

    def test_declined_invitation_cannot_submit(self, app, client, test_trip):
        """A user whose invitation was declined is denied with 403."""
        from tests.conftest import _delete_test_user, _signup_test_user

        username = "s8_declined"
        _delete_test_user(app, username)
        c = app.test_client()
        _signup_test_user(c, username, "s8declined@coord.test", "S8 Declined")

        inv_res = client.post(
            f"/api/trips/{test_trip}/invitations",
            json={"username": username},
        )
        assert inv_res.status_code == 201
        inv_id = inv_res.get_json()["id"]

        c.patch(
            f"/api/trips/invitations/{inv_id}",
            json={"status": "declined"},
        )

        res = c.post(
            f"/api/trips/{test_trip}/suggestions",
            json={"note": "Can I still suggest?"},
        )
        assert res.status_code == 403

        _delete_test_user(app, username)


class TestGetSuggestions:
    def test_owner_sees_pending_suggestions(
        self, client, participant_client, test_trip
    ):
        """Trip owner can retrieve pending suggestions."""
        participant_client.post(
            f"/api/trips/{test_trip}/suggestions",
            json={"note": "Move the start date earlier."},
        )
        res = client.get(f"/api/trips/{test_trip}/suggestions")
        assert res.status_code == 200
        data = res.get_json()
        assert "suggestions" in data
        notes = [s["note"] for s in data["suggestions"]]
        assert "Move the start date earlier." in notes

    def test_participant_cannot_get_suggestions(self, participant_client, test_trip):
        """Non-owner participants cannot retrieve the suggestion list."""
        res = participant_client.get(f"/api/trips/{test_trip}/suggestions")
        assert res.status_code == 403

    def test_logged_out_cannot_get(self, logged_out_client, test_trip):
        """Unauthenticated requests to GET suggestions return 401."""
        res = logged_out_client.get(f"/api/trips/{test_trip}/suggestions")
        assert res.status_code == 401

    def test_nonexistent_trip_returns_404(self, client):
        """GET suggestions for a non-existent trip returns 404."""
        res = client.get("/api/trips/999999/suggestions")
        assert res.status_code == 404

    def test_empty_list_when_no_suggestions(self, client, test_trip):
        """Owner sees an empty list when no suggestions have been submitted."""
        res = client.get(f"/api/trips/{test_trip}/suggestions")
        assert res.status_code == 200
        assert res.get_json()["suggestions"] == []

    def test_suggestion_list_response_shape(
        self, client, participant_client, test_trip
    ):
        """Each suggestion in the list includes the expected fields."""
        participant_client.post(
            f"/api/trips/{test_trip}/suggestions",
            json={"note": "Reduce the budget."},
        )
        res = client.get(f"/api/trips/{test_trip}/suggestions")
        assert res.status_code == 200
        s = res.get_json()["suggestions"][0]
        for key in ("id", "submitter_username", "note", "created_at"):
            assert key in s, f"missing key: {key}"

    def test_stranger_cannot_get_suggestions(self, diff_client, test_trip):
        """A user with no relation to the trip cannot retrieve suggestions."""
        res = diff_client.get(f"/api/trips/{test_trip}/suggestions")
        assert res.status_code == 403

    def test_invitee_cannot_get_suggestions(self, invited_client, test_trip):
        """A pending invitee cannot retrieve the owner's suggestion list."""
        c, _ = invited_client
        res = c.get(f"/api/trips/{test_trip}/suggestions")
        assert res.status_code == 403
