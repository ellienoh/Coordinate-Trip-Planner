"""Tests for trip availability endpoints (Story #9, Task 2)."""


class TestGetAvailability:
    def test_owner_can_get_empty(self, client, test_trip):
        """Owner sees an empty list when no availability has been submitted."""
        res = client.get(f"/api/trips/{test_trip}/availability")
        assert res.status_code == 200
        assert res.get_json()["availability"] == []

    def test_participant_can_get(self, participant_client, test_trip):
        """An accepted participant can read the availability list."""
        res = participant_client.get(f"/api/trips/{test_trip}/availability")
        assert res.status_code == 200
        assert "availability" in res.get_json()

    def test_stranger_denied(self, diff_client, test_trip):
        """A user with no relation to the trip is denied with 403."""
        res = diff_client.get(f"/api/trips/{test_trip}/availability")
        assert res.status_code == 403

    def test_logged_out_denied(self, logged_out_client, test_trip):
        """Unauthenticated requests return 401."""
        res = logged_out_client.get(f"/api/trips/{test_trip}/availability")
        assert res.status_code == 401

    def test_nonexistent_trip_returns_404(self, client):
        """GET for a non-existent trip returns 404."""
        res = client.get("/api/trips/999999/availability")
        assert res.status_code == 404

    def test_multiple_users_shown(self, client, participant_client, test_trip):
        """GET returns ranges for all users who have submitted availability."""
        client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-01", "end_date": "2027-01-05"}]},
        )
        participant_client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-03", "end_date": "2027-01-08"}]},
        )
        res = client.get(f"/api/trips/{test_trip}/availability")
        assert res.status_code == 200
        entries = res.get_json()["availability"]
        usernames = {e["username"] for e in entries}
        assert len(usernames) == 2

    def test_response_shape(self, client, test_trip):
        """Each entry includes username and ranges with expected fields."""
        client.put(
            f"/api/trips/{test_trip}/availability",
            json={
                "ranges": [
                    {
                        "start_date": "2027-02-01",
                        "end_date": "2027-02-07",
                        "preferred": True,
                    }
                ]
            },
        )
        res = client.get(f"/api/trips/{test_trip}/availability")
        assert res.status_code == 200
        entries = res.get_json()["availability"]
        assert len(entries) == 1
        r = entries[0]["ranges"][0]
        for key in ("id", "start_date", "end_date", "preferred"):
            assert key in r, f"missing key: {key}"
        assert r["preferred"] is True

    def test_participant_sees_owner_entry(self, client, participant_client, test_trip):
        """A participant can see availability submitted by the trip owner."""
        client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-01", "end_date": "2027-01-05"}]},
        )
        res = participant_client.get(f"/api/trips/{test_trip}/availability")
        assert res.status_code == 200
        entries = res.get_json()["availability"]
        assert len(entries) == 1
        assert len(entries[0]["ranges"]) == 1

    def test_ranges_ordered_by_start_date(self, client, test_trip):
        """Ranges within a user's entry are sorted by start_date ascending."""
        client.put(
            f"/api/trips/{test_trip}/availability",
            json={
                "ranges": [
                    {"start_date": "2027-03-01", "end_date": "2027-03-05"},
                    {"start_date": "2027-01-01", "end_date": "2027-01-05"},
                ]
            },
        )
        res = client.get(f"/api/trips/{test_trip}/availability")
        ranges = res.get_json()["availability"][0]["ranges"]
        assert ranges[0]["start_date"] == "2027-01-01"
        assert ranges[1]["start_date"] == "2027-03-01"


class TestSetAvailability:
    def test_owner_can_put(self, client, test_trip):
        """The trip owner can submit availability ranges."""
        res = client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-01", "end_date": "2027-01-10"}]},
        )
        assert res.status_code == 200
        assert len(res.get_json()["ranges"]) == 1

    def test_participant_can_put(self, participant_client, test_trip):
        """An accepted participant can submit availability ranges."""
        res = participant_client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-05", "end_date": "2027-01-08"}]},
        )
        assert res.status_code == 200

    def test_stranger_denied(self, diff_client, test_trip):
        """A user with no relation to the trip is denied with 403."""
        res = diff_client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-01", "end_date": "2027-01-02"}]},
        )
        assert res.status_code == 403

    def test_logged_out_denied(self, logged_out_client, test_trip):
        """Unauthenticated PUT returns 401."""
        res = logged_out_client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": []},
        )
        assert res.status_code == 401

    def test_missing_ranges_field(self, client, test_trip):
        """Body without ranges field returns 400."""
        res = client.put(f"/api/trips/{test_trip}/availability", json={})
        assert res.status_code == 400
        assert "ranges" in res.get_json()["error"]

    def test_ranges_not_a_list(self, client, test_trip):
        """ranges value that is not a list returns 400."""
        res = client.put(f"/api/trips/{test_trip}/availability", json={"ranges": "bad"})
        assert res.status_code == 400

    def test_range_missing_start_date(self, client, test_trip):
        """A range without start_date returns 400."""
        res = client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"end_date": "2027-01-10"}]},
        )
        assert res.status_code == 400
        assert "start_date" in res.get_json()["error"]

    def test_range_missing_end_date(self, client, test_trip):
        """A range without end_date returns 400."""
        res = client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-01"}]},
        )
        assert res.status_code == 400
        assert "end_date" in res.get_json()["error"]

    def test_invalid_start_date_format(self, client, test_trip):
        """Non-ISO start_date returns 400."""
        res = client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "Jan 1 2027", "end_date": "2027-01-10"}]},
        )
        assert res.status_code == 400
        assert "YYYY-MM-DD" in res.get_json()["error"]

    def test_invalid_end_date_format(self, client, test_trip):
        """Non-ISO end_date returns 400."""
        res = client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-01", "end_date": "01/10/2027"}]},
        )
        assert res.status_code == 400
        assert "YYYY-MM-DD" in res.get_json()["error"]

    def test_start_after_end_rejected(self, client, test_trip):
        """A range where start_date is after end_date returns 400."""
        res = client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-10", "end_date": "2027-01-01"}]},
        )
        assert res.status_code == 400
        assert "after" in res.get_json()["error"]

    def test_same_day_range_accepted(self, client, test_trip):
        """A range where start_date equals end_date is valid."""
        res = client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-05", "end_date": "2027-01-05"}]},
        )
        assert res.status_code == 200

    def test_put_replaces_existing(self, client, test_trip):
        """A second PUT fully replaces the first submission (not appended)."""
        client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-01", "end_date": "2027-01-05"}]},
        )
        client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-02-01", "end_date": "2027-02-05"}]},
        )
        res = client.get(f"/api/trips/{test_trip}/availability")
        ranges = res.get_json()["availability"][0]["ranges"]
        assert len(ranges) == 1
        assert ranges[0]["start_date"] == "2027-02-01"

    def test_empty_ranges_clears_availability(self, client, test_trip):
        """PUT with an empty list removes the user's availability."""
        client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-01", "end_date": "2027-01-10"}]},
        )
        client.put(f"/api/trips/{test_trip}/availability", json={"ranges": []})
        res = client.get(f"/api/trips/{test_trip}/availability")
        assert res.get_json()["availability"] == []

    def test_preferred_defaults_to_false(self, client, test_trip):
        """preferred defaults to false when not provided."""
        client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-01", "end_date": "2027-01-05"}]},
        )
        res = client.get(f"/api/trips/{test_trip}/availability")
        r = res.get_json()["availability"][0]["ranges"][0]
        assert r["preferred"] is False

    def test_preferred_true_stored(self, client, test_trip):
        """preferred=true is stored and returned correctly."""
        client.put(
            f"/api/trips/{test_trip}/availability",
            json={
                "ranges": [
                    {
                        "start_date": "2027-01-01",
                        "end_date": "2027-01-05",
                        "preferred": True,
                    }
                ]
            },
        )
        res = client.get(f"/api/trips/{test_trip}/availability")
        r = res.get_json()["availability"][0]["ranges"][0]
        assert r["preferred"] is True

    def test_multiple_ranges_accepted(self, client, test_trip):
        """A user can submit multiple ranges in one PUT."""
        res = client.put(
            f"/api/trips/{test_trip}/availability",
            json={
                "ranges": [
                    {"start_date": "2027-01-01", "end_date": "2027-01-05"},
                    {
                        "start_date": "2027-01-15",
                        "end_date": "2027-01-20",
                        "preferred": True,
                    },
                ]
            },
        )
        assert res.status_code == 200
        assert len(res.get_json()["ranges"]) == 2

    def test_ranges_can_fall_outside_trip_dates(self, client, test_trip):
        """Availability ranges are not constrained to the trip's scheduled dates."""
        res = client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-06-01", "end_date": "2027-06-30"}]},
        )
        assert res.status_code == 200

    def test_put_does_not_modify_trip_dates(self, client, test_trip):
        """Submitting availability never changes the trip's scheduled dates."""
        before = client.get(f"/api/trips/{test_trip}").get_json()
        client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-01", "end_date": "2027-12-31"}]},
        )
        after = client.get(f"/api/trips/{test_trip}").get_json()
        assert after["start_date"] == before["start_date"]
        assert after["end_date"] == before["end_date"]

    def test_too_many_ranges_rejected(self, client, test_trip):
        """More than 50 ranges in a single PUT returns 400."""
        ranges = [
            {"start_date": "2027-01-01", "end_date": "2027-01-02"} for _ in range(51)
        ]
        res = client.put(
            f"/api/trips/{test_trip}/availability", json={"ranges": ranges}
        )
        assert res.status_code == 400
        assert "50" in res.get_json()["error"]

    def test_nonexistent_trip_returns_404(self, client):
        """PUT to a non-existent trip returns 404."""
        res = client.put(
            "/api/trips/999999/availability",
            json={"ranges": [{"start_date": "2027-01-01", "end_date": "2027-01-05"}]},
        )
        assert res.status_code == 404

    def test_put_response_includes_ids(self, client, test_trip):
        """PUT response includes a numeric id for each saved range."""
        res = client.put(
            f"/api/trips/{test_trip}/availability",
            json={
                "ranges": [
                    {"start_date": "2027-01-01", "end_date": "2027-01-05"},
                    {"start_date": "2027-02-01", "end_date": "2027-02-05"},
                ]
            },
        )
        assert res.status_code == 200
        ranges = res.get_json()["ranges"]
        assert len(ranges) == 2
        for r in ranges:
            assert "id" in r, "each range in PUT response must include id"
            assert isinstance(r["id"], int)

    def test_update_preferred_flag(self, client, test_trip):
        """A second PUT changing preferred=True to False is reflected in GET."""
        client.put(
            f"/api/trips/{test_trip}/availability",
            json={
                "ranges": [
                    {
                        "start_date": "2027-01-01",
                        "end_date": "2027-01-05",
                        "preferred": True,
                    }
                ]
            },
        )
        client.put(
            f"/api/trips/{test_trip}/availability",
            json={
                "ranges": [
                    {
                        "start_date": "2027-01-01",
                        "end_date": "2027-01-05",
                        "preferred": False,
                    }
                ]
            },
        )
        res = client.get(f"/api/trips/{test_trip}/availability")
        r = res.get_json()["availability"][0]["ranges"][0]
        assert r["preferred"] is False

    def test_overlapping_ranges_same_user_accepted(self, client, test_trip):
        """A user may submit date ranges that overlap; all are stored as-is."""
        res = client.put(
            f"/api/trips/{test_trip}/availability",
            json={
                "ranges": [
                    {"start_date": "2027-01-01", "end_date": "2027-01-10"},
                    {"start_date": "2027-01-05", "end_date": "2027-01-15"},
                ]
            },
        )
        assert res.status_code == 200
        assert len(res.get_json()["ranges"]) == 2

    def test_put_only_replaces_own_ranges(self, client, participant_client, test_trip):
        """A user's PUT does not affect other participants' availability."""
        client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-01", "end_date": "2027-01-05"}]},
        )
        participant_client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-03", "end_date": "2027-01-08"}]},
        )
        # Owner re-submits — should not wipe participant's entry
        client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-02-01", "end_date": "2027-02-05"}]},
        )
        res = client.get(f"/api/trips/{test_trip}/availability")
        usernames = {e["username"] for e in res.get_json()["availability"]}
        assert len(usernames) == 2

    def test_past_start_date_rejected(self, client, test_trip):
        """A range with start_date in the past returns 422."""
        res = client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2020-01-01", "end_date": "2020-01-10"}]},
        )
        assert res.status_code == 422
        assert "past" in res.get_json()["error"]

    def test_today_start_date_accepted(self, client, test_trip):
        """A range whose start_date is today is valid."""
        from datetime import date

        today = date.today().isoformat()
        tomorrow = date.fromordinal(date.today().toordinal() + 1).isoformat()
        res = client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": today, "end_date": tomorrow}]},
        )
        assert res.status_code == 200

    def test_past_date_in_second_range_rejected(self, client, test_trip):
        """A past date in any range (not just the first) is rejected."""
        res = client.put(
            f"/api/trips/{test_trip}/availability",
            json={
                "ranges": [
                    {"start_date": "2027-01-01", "end_date": "2027-01-05"},
                    {"start_date": "2019-06-01", "end_date": "2019-06-30"},
                ]
            },
        )
        assert res.status_code == 422
        assert "past" in res.get_json()["error"]


class TestClearAvailability:
    def test_owner_can_delete(self, client, test_trip):
        """The trip owner can clear their availability."""
        client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-01", "end_date": "2027-01-10"}]},
        )
        res = client.delete(f"/api/trips/{test_trip}/availability")
        assert res.status_code == 200
        assert res.get_json()["success"] is True

    def test_participant_can_delete(self, participant_client, test_trip):
        """An accepted participant can clear their availability."""
        participant_client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-01", "end_date": "2027-01-10"}]},
        )
        res = participant_client.delete(f"/api/trips/{test_trip}/availability")
        assert res.status_code == 200

    def test_stranger_denied(self, diff_client, test_trip):
        """A user with no relation to the trip is denied with 403."""
        res = diff_client.delete(f"/api/trips/{test_trip}/availability")
        assert res.status_code == 403

    def test_logged_out_denied(self, logged_out_client, test_trip):
        """Unauthenticated DELETE returns 401."""
        res = logged_out_client.delete(f"/api/trips/{test_trip}/availability")
        assert res.status_code == 401

    def test_delete_clears_only_own_ranges(self, client, participant_client, test_trip):
        """DELETE clears only the current user's ranges, not others'."""
        client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-01", "end_date": "2027-01-05"}]},
        )
        participant_client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-03", "end_date": "2027-01-08"}]},
        )
        client.delete(f"/api/trips/{test_trip}/availability")
        res = client.get(f"/api/trips/{test_trip}/availability")
        entries = res.get_json()["availability"]
        assert len(entries) == 1  # only participant's entry remains

    def test_delete_idempotent(self, client, test_trip):
        """DELETE when there is no availability still returns 200."""
        res = client.delete(f"/api/trips/{test_trip}/availability")
        assert res.status_code == 200

    def test_nonexistent_trip_returns_404(self, client):
        """DELETE on a non-existent trip returns 404."""
        res = client.delete("/api/trips/999999/availability")
        assert res.status_code == 404

    def test_delete_confirmed_by_get(self, client, test_trip):
        """After DELETE, GET returns no entry for the deleted user."""
        client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-01", "end_date": "2027-01-10"}]},
        )
        client.delete(f"/api/trips/{test_trip}/availability")
        res = client.get(f"/api/trips/{test_trip}/availability")
        assert res.get_json()["availability"] == []

    def test_range_item_must_be_object(self, client, test_trip):
        """A range that is not an object returns 400."""
        response = client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": ["not an object"]},
        )
        assert response.status_code == 400
        assert response.get_json()["error"] == "ranges[0] must be an object"

    def test_organization_member_can_use_availability(
        self, client, member_client, open_organization
    ):
        """A member of an organization can submit and read availability an org trip."""
        assert (
            member_client.post(f"/api/orgs/{open_organization}/join").status_code == 200
        )
        created = client.post(
            f"/api/orgs/{open_organization}/trips",
            json={
                "title": "Official",
                "start_date": "2027-02-01",
                "end_date": "2027-02-02",
            },
        )
        trip_id = created.get_json()["id"]
        response = member_client.get(f"/api/trips/{trip_id}/availability")
        assert response.status_code == 200
