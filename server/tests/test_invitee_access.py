"""Tests for read-only trip access granted to pending invitees (Story #8, Task 1)."""


class TestPendingInvitationDiscovery:
    """The frontend derives invitation state from GET /invitations/pending.

    These tests guard against regressions where tab navigation would lose
    location.state — the client must be able to re-discover the invitation
    without any state from the original navigation.
    """

    def test_pending_list_includes_id_and_trip_id(self, invited_client, test_trip):
        """GET /invitations/pending returns id and trip_id so the frontend can
        identify which invitation belongs to the current trip page."""
        c, _ = invited_client
        res = c.get("/api/trips/invitations/pending")
        assert res.status_code == 200
        invitations = res.get_json()["invitations"]
        assert len(invitations) >= 1
        match = next((i for i in invitations if i["trip_id"] == test_trip), None)
        assert match is not None, "No pending invitation found for test_trip"
        assert "id" in match
        assert match["trip_id"] == test_trip

    def test_accepted_invitation_absent_from_pending(self, app, client, test_trip):
        """After accepting, the invitation no longer appears in pending — the
        frontend correctly hides the banner when navigating to the trip page."""
        from tests.conftest import _delete_test_user, _signup_test_user

        username = "s8_tab_nav_accept"
        _delete_test_user(app, username)
        c = app.test_client()
        _signup_test_user(c, username, "s8tabnav@coord.test", "S8 Tab Nav")

        inv_res = client.post(
            f"/api/trips/{test_trip}/invitations",
            json={"username": username},
        )
        assert inv_res.status_code == 201
        inv_id = inv_res.get_json()["id"]

        c.patch(f"/api/trips/invitations/{inv_id}", json={"status": "accepted"})

        pending = c.get("/api/trips/invitations/pending").get_json()["invitations"]
        assert all(i["id"] != inv_id for i in pending)

        _delete_test_user(app, username)

    def test_declined_invitation_absent_from_pending(self, app, client, test_trip):
        """After declining, the invitation is absent from pending — navigating
        directly to the trip URL shows no banner and denies access."""
        from tests.conftest import _delete_test_user, _signup_test_user

        username = "s8_tab_nav_decline"
        _delete_test_user(app, username)
        c = app.test_client()
        _signup_test_user(c, username, "s8tabnavdecline@coord.test", "S8 Tab Decline")

        inv_res = client.post(
            f"/api/trips/{test_trip}/invitations",
            json={"username": username},
        )
        assert inv_res.status_code == 201
        inv_id = inv_res.get_json()["id"]

        c.patch(f"/api/trips/invitations/{inv_id}", json={"status": "declined"})

        pending = c.get("/api/trips/invitations/pending").get_json()["invitations"]
        assert all(i["id"] != inv_id for i in pending)

        res = c.get(f"/api/trips/{test_trip}")
        assert res.status_code == 403

        _delete_test_user(app, username)


class TestInviteeTripAccess:
    def test_invitee_can_get_trip(self, invited_client, test_trip):
        """A pending invitee can read trip details."""
        c, _ = invited_client
        res = c.get(f"/api/trips/{test_trip}")
        assert res.status_code == 200
        assert res.get_json()["id"] == test_trip

    def test_invitee_can_get_activities(self, invited_client, test_trip):
        """A pending invitee can read the trip's activity list."""
        c, _ = invited_client
        res = c.get(f"/api/trips/{test_trip}/activities")
        assert res.status_code == 200
        assert "activities" in res.get_json()

    def test_invitee_can_get_participants(self, invited_client, test_trip):
        """A pending invitee can read the trip's participant list."""
        c, _ = invited_client
        res = c.get(f"/api/trips/{test_trip}/participants")
        assert res.status_code == 200
        assert "participants" in res.get_json()

    def test_stranger_still_denied_trip(self, diff_client, test_trip):
        """A user with no relation to the trip is still denied trip details."""
        res = diff_client.get(f"/api/trips/{test_trip}")
        assert res.status_code == 403

    def test_stranger_still_denied_activities(self, diff_client, test_trip):
        """A user with no relation to the trip is still denied the activity list."""
        res = diff_client.get(f"/api/trips/{test_trip}/activities")
        assert res.status_code == 403

    def test_stranger_still_denied_participants(self, diff_client, test_trip):
        """A user with no relation to the trip is still denied the participant list."""
        res = diff_client.get(f"/api/trips/{test_trip}/participants")
        assert res.status_code == 403

    def test_declined_invitee_cannot_get_trip(self, app, client, test_trip):
        """A user whose invitation was declined is denied trip details."""
        from tests.conftest import _delete_test_user, _signup_test_user

        username = "s8_declined_access"
        _delete_test_user(app, username)
        c = app.test_client()
        _signup_test_user(c, username, "s8declinedaccess@coord.test", "S8 Declined")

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

        res = c.get(f"/api/trips/{test_trip}")
        assert res.status_code == 403

        _delete_test_user(app, username)

    def test_invitee_cannot_update_trip(self, invited_client, test_trip):
        """An invitee cannot update trip details (write endpoints stay owner-only)."""
        c, _ = invited_client
        res = c.post(
            f"/api/trips/{test_trip}",
            json={
                "title": "Hijacked Title",
                "start_date": "2027-01-01",
                "end_date": "2027-01-10",
            },
        )
        assert res.status_code == 403

    def test_invitee_cannot_create_activity(self, invited_client, test_trip):
        """An invitee cannot add activities to the trip."""
        c, _ = invited_client
        res = c.post(
            f"/api/trips/{test_trip}/activities",
            json={
                "title": "Unauthorized Activity",
                "date": "2027-01-05",
                "start_time": "10:00",
                "end_time": "11:00",
                "location": "Somewhere",
            },
        )
        assert res.status_code == 403

    def test_invitee_cannot_delete_trip(self, invited_client, test_trip):
        """An invitee cannot delete the trip."""
        c, _ = invited_client
        res = c.delete(f"/api/trips/{test_trip}")
        assert res.status_code == 403

    def test_accepted_invitee_has_participant_access(self, app, client, test_trip):
        """After accepting, the user is a participant and retains read access."""
        from tests.conftest import _delete_test_user, _signup_test_user

        username = "s8_accepted_access"
        _delete_test_user(app, username)
        c = app.test_client()
        _signup_test_user(c, username, "s8acceptedaccess@coord.test", "S8 Accepted")

        inv_res = client.post(
            f"/api/trips/{test_trip}/invitations",
            json={"username": username},
        )
        assert inv_res.status_code == 201
        inv_id = inv_res.get_json()["id"]

        c.patch(
            f"/api/trips/invitations/{inv_id}",
            json={"status": "accepted"},
        )

        res = c.get(f"/api/trips/{test_trip}")
        assert res.status_code == 200

        _delete_test_user(app, username)
