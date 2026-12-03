"""Tests for trip, invitation, and participant endpoints."""

from datetime import date

from sqlalchemy import func, select

from extensions import db as _db
from models import Activity, Notification, Trip, TripInvitation, TripParticipant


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


class TestTripHelpers:
    def test_trip_to_dict(self, app, test_trip, test_user):
        """trip_to_dict returns a dict with the expected keys and values."""

        from models import Trip
        from routes.trips import trip_to_dict

        with app.app_context():
            trip = Trip.query.get(test_trip)
            trip_dict = trip_to_dict(trip)

        assert trip_dict["id"] == trip.id
        assert trip_dict["title"] == trip.title
        assert trip_dict["start_date"] == trip.start_date.isoformat()
        assert trip_dict["end_date"] == trip.end_date.isoformat()
        assert trip_dict["budget"] == str(trip.budget) if trip.budget else None
        assert trip_dict["participants_can_edit"] == trip.participants_can_edit
        assert trip_dict["created_at"] == trip.created_at.isoformat()

    def test_trip_to_dict_reflects_is_archived(self, app, test_trip):
        """trip_to_dict returns the actual is_archived value, not a hardcoded False."""
        from models import Trip
        from routes.trips import trip_to_dict

        with app.app_context():
            trip = Trip.query.get(test_trip)
            assert trip_to_dict(trip)["is_archived"] == trip.is_archived

    def test_is_public_defaults_to_false(self, app, test_user):
        """A trip created without an explicit is_public value is private by default."""
        from models import Trip

        with app.app_context():
            trip = Trip(
                title="Default Visibility",
                start_date=date.fromisoformat("2027-03-01"),
                end_date=date.fromisoformat("2027-03-05"),
                owner_id=test_user["id"],
            )
            from extensions import db as _db

            _db.session.add(trip)
            _db.session.commit()
            assert trip.is_public is False
            _db.session.delete(trip)
            _db.session.commit()

    def test_get_user_by_username(self, app, test_user):
        """get_user_by_username returns the correct user object."""
        from models import User
        from routes.trips import get_user_by_username

        username = test_user["username"]
        with app.app_context():
            user = get_user_by_username(username)
        assert isinstance(user, User)
        assert user.username == username

    def test_can_edit_trip_archived(self, app, test_trip, test_user):
        """can_edit_trip returns False for an archived trip."""

        from models import Trip
        from utils.permissions import can_edit_trip

        with app.app_context():
            trip = Trip.query.get(test_trip)
            trip.is_archived = True
            assert can_edit_trip(test_user["id"], trip) is False

    def test_can_edit_organization_trip(
        self, app, client, test_organization, test_user
    ):
        """can_edit_trip returns True for an organization trip if the user is owner."""

        from models import Trip
        from utils.permissions import can_edit_trip

        response = client.post(
            f"/api/orgs/{test_organization}/trips",
            json={
                "title": "Official",
                "start_date": "2027-02-01",
                "end_date": "2027-02-02",
            },
        )
        assert response.status_code == 201
        with app.app_context():
            trip = Trip.query.get(response.get_json()["id"])
            assert can_edit_trip(test_user["id"], trip) is True


class TestCreateTrip:
    def test_create_trip_success(self, client):
        """POST /api/trips creates a new trip and returns 201."""
        res = client.post(
            "/api/trips",
            json={
                "title": "Test Trip",
                "start_date": "2027-01-01",
                "end_date": "2027-01-10",
                "budget": "1000.00",
                "participants_can_edit": True,
            },
        )
        assert res.status_code == 201
        data = res.get_json()
        assert data["title"] == "Test Trip"
        assert data["start_date"] == "2027-01-01"
        assert data["end_date"] == "2027-01-10"
        assert data["budget"] == "1000.00"
        assert data["participants_can_edit"] is True

    def test_create_trip_logged_out(self, logged_out_client):
        """POST returns error 401 if the user is not logged in."""
        res = logged_out_client.post(
            "/api/trips",
            json={
                "title": "Test Trip",
                "start_date": "2027-01-01",
                "end_date": "2027-01-10",
                "budget": "1000.00",
                "participants_can_edit": True,
            },
        )
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_create_trip_missing_title(self, client):
        """trip with a missing title returns error 400."""
        res = client.post(
            "/api/trips",
            json={
                "title": "",
                "start_date": "2027-01-01",
                "end_date": "2027-01-10",
                "budget": "1000.00",
                "participants_can_edit": False,
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "title cannot be empty"

    def test_create_trip_missing_start_date(self, client):
        """Trip with a missing start date returns error 400."""
        res = client.post(
            "/api/trips",
            json={
                "title": "Test Trip",
                "start_date": "",
                "end_date": "2027-01-10",
                "budget": "1000.00",
                "participants_can_edit": False,
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "start_date cannot be empty"

    def test_create_trip_missing_end_date(self, client):
        """Trip with a missing end date returns error 400."""
        res = client.post(
            "/api/trips",
            json={
                "title": "Test Trip",
                "start_date": "2027-01-01",
                "end_date": "",
                "budget": "1000.00",
                "participants_can_edit": False,
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "end_date cannot be empty"

    def test_create_trip_invalid_start_date_format(self, client):
        """Trip with an invalid date format returns error 400."""
        res = client.post(
            "/api/trips",
            json={
                "title": "Test Trip",
                "start_date": "01-01-2027",
                "end_date": "2027-01-10",
                "budget": "1000.00",
                "participants_can_edit": False,
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "Invalid date format. Use YYYY-MM-DD."

    def test_create_trip_invalid_end_date_format(self, client):
        """Trip with an invalid date format returns error 400."""
        res = client.post(
            "/api/trips",
            json={
                "title": "Test Trip",
                "start_date": "2027-01-01",
                "end_date": "10-01-2027",
                "budget": "1000.00",
                "participants_can_edit": False,
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "Invalid date format. Use YYYY-MM-DD."

    def test_create_trip_start_date_after_end_date(self, client):
        """Trip with a start date after the end date returns error 400."""
        res = client.post(
            "/api/trips",
            json={
                "title": "Test Trip",
                "start_date": "2027-01-10",
                "end_date": "2027-01-01",
                "budget": "1000.00",
                "participants_can_edit": False,
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "start_date cannot be after end_date"

    def test_create_trip_missing_budget(self, client):
        """Trip with a missing budget returns success 201 with budget as None."""
        res = client.post(
            "/api/trips",
            json={
                "title": "Test Trip",
                "start_date": "2027-01-01",
                "end_date": "2027-01-10",
                "participants_can_edit": False,
            },
        )
        assert res.status_code == 201
        data = res.get_json()
        assert data["budget"] is None

    def test_create_trip_missing_participants_can_edit(self, client):
        """Trip with a missing participants_can_edit returns success 201 with False."""
        res = client.post(
            "/api/trips",
            json={
                "title": "Test Trip",
                "start_date": "2027-01-01",
                "end_date": "2027-01-10",
                "budget": "1000.00",
            },
        )
        assert res.status_code == 201
        data = res.get_json()
        assert data["participants_can_edit"] is False


class TestGetTrip:
    def test_get_trip_success(self, client, test_trip):
        """GET /api/trips/<id> returns trip details and returns 201."""
        res = client.get(f"/api/trips/{test_trip}")
        assert res.status_code == 200
        data = res.get_json()
        assert data["id"] == test_trip
        assert data["title"] == "Story7 Test Trip"
        assert data["start_date"] == "2027-01-01"
        assert data["end_date"] == "2027-01-10"

    def test_get_trip_logged_out(self, logged_out_client, test_trip):
        """GET returns error 401 if the user is not logged in."""
        res = logged_out_client.get(f"/api/trips/{test_trip}")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_get_trip_not_owner(self, diff_client, test_trip):
        """GET returns error 403 if the user is not the trip owner."""
        res = diff_client.get(f"/api/trips/{test_trip}")
        assert res.status_code == 403
        assert res.get_json()["error"] == "Permission denied"

    def test_get_trip_invalid_id(self, client):
        """GET with a non-integer trip ID returns error 404."""
        res = client.get("/api/trips/abc")
        assert res.status_code == 404

    def test_get_trip_missing_id(self, client):
        """GET with a missing trip ID returns error 404."""
        res = client.get("/api/trips/")
        assert res.status_code == 404

    def test_get_trip_not_found(self, client):
        """GET for a nonexistent trip returns error 404."""
        res = client.get("/api/trips/999999")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Trip not found"

    def test_get_trip_returns_owner_username(self, client, test_trip):
        """GET /api/trips/<id> includes owner_username (not owner_usernamed)."""
        res = client.get(f"/api/trips/{test_trip}")
        assert res.status_code == 200
        data = res.get_json()
        assert "owner_username" in data
        assert "owner_usernamed" not in data


class TestListMyTrips:
    def test_list_my_trips_success(self, client, test_trip):
        """Returns a list of trips for the current user with code 201."""
        res = client.get("/api/trips")
        assert res.status_code == 200
        data = res.get_json()
        assert "current" in data and "archived" in data
        current_ids = [t["id"] for t in data["current"]]
        archived_ids = [t["id"] for t in data["archived"]]
        assert test_trip in current_ids or test_trip in archived_ids

    def test_list_my_trips_logged_out(self, logged_out_client):
        """Returns error 401 if the user is not logged in."""
        res = logged_out_client.get("/api/trips")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_list_no_trips(self, diff_client):
        """Returns empty lists if the user has no trips."""
        res = diff_client.get("/api/trips")
        assert res.status_code == 200
        data = res.get_json()
        assert data["current"] == []
        assert data["archived"] == []


class TestUpdateTrip:
    def test_update_trip_success(self, client, test_trip):
        """POST /api/trips/<id> updates trip details and returns 201."""
        res = client.post(
            f"/api/trips/{test_trip}",
            json={
                "title": "Updated Trip Title",
                "start_date": "2027-02-01",
                "end_date": "2027-02-10",
                "budget": "1500.00",
                "participants_can_edit": True,
            },
        )
        assert res.status_code == 200
        data = res.get_json()
        assert data["title"] == "Updated Trip Title"
        assert data["start_date"] == "2027-02-01"
        assert data["end_date"] == "2027-02-10"
        assert data["budget"] == "1500.00"
        assert data["participants_can_edit"] is True

    def test_update_trip_logged_out(self, logged_out_client, test_trip):
        """POST returns error 401 if the user is not logged in."""
        res = logged_out_client.post(
            f"/api/trips/{test_trip}",
            json={
                "title": "Updated Trip Title",
                "start_date": "2027-02-01",
                "end_date": "2027-02-10",
                "budget": "1500.00",
                "participants_can_edit": True,
            },
        )
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_update_trip_not_owner(self, diff_client, test_trip):
        """POST returns error 403 if the user is not the trip owner."""
        res = diff_client.post(
            f"/api/trips/{test_trip}",
            json={
                "title": "Updated Trip Title",
                "start_date": "2027-02-01",
                "end_date": "2027-02-10",
                "budget": "1500.00",
                "participants_can_edit": True,
            },
        )
        assert res.status_code == 403
        assert res.get_json()["error"] == "Permission denied"

    def test_update_trip_not_found(self, client):
        """POST for a nonexistent trip returns error 404."""
        res = client.post(
            "/api/trips/999999",
            json={"title": "Nonexistent Trip"},
        )
        assert res.status_code == 404
        assert res.get_json()["error"] == "Trip not found"

    def test_update_trip_invalid_id(self, client):
        """POST with a non-integer trip ID returns error 404."""
        res = client.post(
            "/api/trips/abc",
            json={"title": "Invalid Trip ID"},
        )
        assert res.status_code == 404

    def test_update_trip_missing_title(self, client, test_trip):
        """Trip with a missing title returns error 400."""
        res = client.post(
            f"/api/trips/{test_trip}",
            json={"title": "", "start_date": "2027-01-01", "end_date": "2027-01-10"},
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "title cannot be empty"

    def test_update_trip_missing_start_date(self, client, test_trip):
        """Trip with a missing start date returns error 400."""
        res = client.post(
            f"/api/trips/{test_trip}",
            json={"title": "Test Trip", "start_date": "", "end_date": "2027-01-10"},
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "start_date cannot be empty"

    def test_update_trip_missing_end_date(self, client, test_trip):
        """Trip with a missing end date returns error 400."""
        res = client.post(
            f"/api/trips/{test_trip}",
            json={"title": "Test Trip", "start_date": "2027-01-01", "end_date": ""},
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "end_date cannot be empty"

    def test_update_trip_invalid_start_date_format(self, client, test_trip):
        """Trip with an invalid start date format returns error 400."""
        res = client.post(
            f"/api/trips/{test_trip}",
            json={
                "title": "Test Trip",
                "start_date": "01-01-2027",
                "end_date": "2027-01-10",
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "Invalid start_date format. Use YYYY-MM-DD."

    def test_update_trip_invalid_end_date_format(self, client, test_trip):
        """Trip with an invalid end date format returns error 400."""
        res = client.post(
            f"/api/trips/{test_trip}",
            json={
                "title": "Test Trip",
                "start_date": "2027-01-01",
                "end_date": "10-01-2027",
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "Invalid end_date format. Use YYYY-MM-DD."

    def test_update_trip_start_date_after_end_date(self, client, test_trip):
        """Trip with a start date after the end date returns error 400."""
        res = client.post(
            f"/api/trips/{test_trip}",
            json={
                "title": "Test Trip",
                "start_date": "2027-01-10",
                "end_date": "2027-01-01",
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "start_date cannot be after end_date"

    def test_update_trip_removed_budget(self, client, test_trip):
        """Trip with a removed budget returns success 201 with budget as None."""
        res = client.post(
            f"/api/trips/{test_trip}",
            json={
                "title": "Test Trip",
                "start_date": "2027-01-01",
                "end_date": "2027-01-10",
                "budget": None,
                "participants_can_edit": True,
            },
        )
        assert res.status_code == 200
        data = res.get_json()
        assert data["budget"] is None

    def test_update_trip_toggled_participants_can_edit(self, client, test_trip):
        """Trip with a toggled participants_can_edit returns success 201 with False."""
        res = client.post(
            f"/api/trips/{test_trip}",
            json={
                "title": "Test Trip",
                "start_date": "2027-01-01",
                "end_date": "2027-01-10",
                "budget": "1000.00",
                "participants_can_edit": False,
            },
        )
        assert res.status_code == 200
        data = res.get_json()
        assert data["participants_can_edit"] is False

    def test_update_trip_editor_without_budget_succeeds(
        self, client, participant_client, test_trip
    ):
        """An editor (can_edit=True) can update title/dates without sending budget."""
        client.patch(
            f"/api/trips/{test_trip}/participants/s7_participant",
            json={"can_edit": True},
        )
        res = participant_client.post(
            f"/api/trips/{test_trip}",
            json={
                "title": "Editor Updated",
                "start_date": "2027-01-01",
                "end_date": "2027-01-10",
            },
        )
        assert res.status_code == 200
        assert res.get_json()["title"] == "Editor Updated"

    def test_update_trip_editor_with_budget_forbidden(
        self, client, participant_client, test_trip
    ):
        """An editor (can_edit=True) is blocked when the budget key is present."""
        client.patch(
            f"/api/trips/{test_trip}/participants/s7_participant",
            json={"can_edit": True},
        )
        res = participant_client.post(
            f"/api/trips/{test_trip}",
            json={
                "title": "Editor Updated",
                "start_date": "2027-01-01",
                "end_date": "2027-01-10",
                "budget": "500",
            },
        )
        assert res.status_code == 403
        assert "budget" in res.get_json()["error"].lower()

    def test_editor_cannot_change_is_public(
        self, client, participant_client, test_trip
    ):
        """An editor who sends is_public gets 403; title-only update still works."""
        client.patch(
            f"/api/trips/{test_trip}/participants/s7_participant",
            json={"can_edit": True},
        )
        res = participant_client.post(
            f"/api/trips/{test_trip}",
            json={
                "title": "Editor Title",
                "start_date": "2027-01-01",
                "end_date": "2027-01-10",
                "is_public": True,
            },
        )
        assert res.status_code == 403
        assert "owner" in res.get_json()["error"].lower()

    def test_editor_cannot_change_participants_can_edit(
        self, client, participant_client, test_trip
    ):
        """An editor who sends participants_can_edit gets 403."""
        client.patch(
            f"/api/trips/{test_trip}/participants/s7_participant",
            json={"can_edit": True},
        )
        res = participant_client.post(
            f"/api/trips/{test_trip}",
            json={
                "title": "Editor Title",
                "start_date": "2027-01-01",
                "end_date": "2027-01-10",
                "participants_can_edit": True,
            },
        )
        assert res.status_code == 403
        assert "owner" in res.get_json()["error"].lower()

    def test_editor_can_update_title_without_owner_fields(
        self, client, participant_client, test_trip
    ):
        """Editor sending only title/dates succeeds even when trip has is_public set."""
        client.patch(
            f"/api/trips/{test_trip}/participants/s7_participant",
            json={"can_edit": True},
        )
        res = participant_client.post(
            f"/api/trips/{test_trip}",
            json={
                "title": "Editor Title Only",
                "start_date": "2027-01-01",
                "end_date": "2027-01-10",
            },
        )
        assert res.status_code == 200
        assert res.get_json()["title"] == "Editor Title Only"

    def test_update_trip_omitting_budget_key_preserves_budget(self, client, test_trip):
        """Owner can update title without budget key; existing budget is preserved."""
        client.post(
            f"/api/trips/{test_trip}",
            json={
                "title": "Budgeted",
                "start_date": "2027-01-01",
                "end_date": "2027-01-10",
                "budget": "1000",
            },
        )
        res = client.post(
            f"/api/trips/{test_trip}",
            json={
                "title": "New Title",
                "start_date": "2027-01-01",
                "end_date": "2027-01-10",
            },
        )
        assert res.status_code == 200
        assert res.get_json()["budget"] == "1000.00"


class TestDeleteTrip:
    def test_delete_trip_success(self, client, test_trip):
        """DELETE /api/trips/<id> deletes the trip and returns 200."""
        res = client.delete(f"/api/trips/{test_trip}")
        assert res.status_code == 200
        data = res.get_json()
        assert data["success"] is True

    def test_delete_trip_logged_out(self, logged_out_client, test_trip):
        """DELETE returns error 401 if the user is not logged in."""
        res = logged_out_client.delete(f"/api/trips/{test_trip}")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_delete_trip_not_owner(self, diff_client, test_trip):
        """DELETE returns error 403 if the user is not the trip owner."""
        res = diff_client.delete(f"/api/trips/{test_trip}")
        assert res.status_code == 403
        assert res.get_json()["error"] == "Permission denied"

    def test_delete_trip_not_found(self, client):
        """DELETE for a nonexistent trip returns error 404."""
        res = client.delete("/api/trips/999999")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Trip not found"

    def test_delete_archived_trip_success(self, client):
        """Owner can delete a personal trip even when it is archived."""
        res = client.post(
            "/api/trips",
            json={
                "title": "Archived Trip To Delete",
                "start_date": "2027-03-01",
                "end_date": "2027-03-10",
            },
        )
        assert res.status_code == 201
        trip_id = res.get_json()["id"]
        archive_res = client.post(f"/api/trips/{trip_id}/archive")
        assert archive_res.status_code == 200
        delete_res = client.delete(f"/api/trips/{trip_id}")
        assert delete_res.status_code == 200
        assert delete_res.get_json()["success"] is True


class TestToggleArchive:
    def test_toggle_archive_success(self, client, test_trip):
        """POST /api/trips/<id>/archive toggles the archived status and returns 201."""
        res = client.post(f"/api/trips/{test_trip}/archive")
        assert res.status_code == 200
        data = res.get_json()
        assert data["success"] is True

    def test_toggle_archive_logged_out(self, logged_out_client, test_trip):
        """POST returns error 401 if the user is not logged in."""
        res = logged_out_client.post(f"/api/trips/{test_trip}/archive")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_toggle_archive_not_owner(self, diff_client, test_trip):
        """POST returns error 403 if the user is not the trip owner."""
        res = diff_client.post(f"/api/trips/{test_trip}/archive")
        assert res.status_code == 403
        assert res.get_json()["error"] == "Permission denied"

    def test_toggle_archive_not_found(self, client):
        """POST for a nonexistent trip returns error 404."""
        res = client.post("/api/trips/999999/archive")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Trip not found"

    def test_toggle_archive_invalid_id(self, client):
        """POST with a non-integer trip ID returns error 404."""
        res = client.post("/api/trips/abc/archive")
        assert res.status_code == 404

    def test_unarchive_archived_trip(self, client, test_trip):
        """Owner can unarchive a personal trip that is already archived."""
        archive_res = client.post(f"/api/trips/{test_trip}/archive")
        assert archive_res.status_code == 200
        unarchive_res = client.post(f"/api/trips/{test_trip}/archive")
        assert unarchive_res.status_code == 200
        assert unarchive_res.get_json()["success"] is True

    def test_archived_org_trip_blocked_via_personal_delete(
        self, client, open_organization
    ):
        """Archived org trip cannot be deleted via the personal delete endpoint."""
        trip_res = client.post(
            f"/api/orgs/{open_organization}/trips",
            json={
                "title": "Org Trip Delete",
                "start_date": "2027-04-01",
                "end_date": "2027-04-05",
            },
        )
        assert trip_res.status_code == 201
        trip_id = trip_res.get_json()["id"]
        archive_res = client.post(
            f"/api/orgs/{open_organization}/trips/{trip_id}/archive"
        )
        assert archive_res.status_code == 200
        personal_res = client.delete(f"/api/trips/{trip_id}")
        assert personal_res.status_code == 403


class TestTripInvitations:
    def test_invite_success(self, client, test_trip, test_invitee_user):
        """Inviting an existing user returns 201 with a pending invitation only.
        Story #8 handles acceptance and participant conversion."""
        res = client.post(
            f"/api/trips/{test_trip}/invitations",
            json={"username": test_invitee_user["username"]},
        )
        assert res.status_code == 201
        data = res.get_json()
        assert data["invitee_username"] == test_invitee_user["username"]
        assert data["trip_id"] == test_trip

    def test_add_participant_missing_username(self, client, test_trip):
        response = client.post(
            f"/api/trips/{test_trip}/participants",
            json={"username": "   "},
        )
        assert response.status_code == 400

    def test_add_participant_unknown_username(self, client, test_trip):
        response = client.post(
            f"/api/trips/{test_trip}/participants",
            json={"username": "unknown_s7_user"},
        )
        assert response.status_code == 404

    def test_invite_logged_out(self, logged_out_client, test_trip, test_invitee_user):
        """POST returns 401 if the requester is not logged in."""
        res = logged_out_client.post(
            f"/api/trips/{test_trip}/invitations",
            json={"username": test_invitee_user["username"]},
        )
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_invite_not_owner(self, diff_client, test_trip, test_invitee_user):
        """POST returns 403 if the requester does not own the trip."""
        res = diff_client.post(
            f"/api/trips/{test_trip}/invitations",
            json={"username": test_invitee_user["username"]},
        )
        assert res.status_code == 403
        assert res.get_json()["error"] == "Permission denied"

    def test_invite_nonexistent_user(self, client, test_trip):
        """Inviting a username that doesn't exist returns 404."""
        res = client.post(
            f"/api/trips/{test_trip}/invitations",
            json={"username": "nobody_s7_xyz"},
        )
        assert res.status_code == 404

    def test_invite_duplicate(self, client, test_trip, test_invitee_user):
        """A second pending invitation for the same user returns 409."""
        client.post(
            f"/api/trips/{test_trip}/invitations",
            json={"username": test_invitee_user["username"]},
        )
        res = client.post(
            f"/api/trips/{test_trip}/invitations",
            json={"username": test_invitee_user["username"]},
        )
        assert res.status_code == 409

    def test_invite_missing_username(self, client, test_trip):
        """POST with empty body returns 400."""
        res = client.post(f"/api/trips/{test_trip}/invitations", json={})
        assert res.status_code == 400

    def test_invite_nonexistent_trip(self, client, test_invitee_user):
        """Inviting to a trip that doesn't exist returns 404."""
        res = client.post(
            "/api/trips/999999/invitations",
            json={"username": test_invitee_user["username"]},
        )
        assert res.status_code == 404

    def test_invite_self(self, client, test_trip, test_user):
        """Owner inviting themselves returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/invitations",
            json={"username": test_user["username"]},
        )
        assert res.status_code == 400
        assert "yourself" in res.get_json()["error"].lower()

    def test_invite_self_creates_no_notification(
        self, app, client, test_trip, test_user
    ):
        """Rejected self-invite creates no notification row for the owner."""
        with app.app_context():
            before = _db.session.execute(
                select(func.count())
                .select_from(Notification)
                .where(Notification.user_id == test_user["id"])
            ).scalar()
        client.post(
            f"/api/trips/{test_trip}/invitations",
            json={"username": test_user["username"]},
        )
        with app.app_context():
            after = _db.session.execute(
                select(func.count())
                .select_from(Notification)
                .where(Notification.user_id == test_user["id"])
            ).scalar()
        assert after == before

    def test_invite_existing_participant(self, client, test_trip, test_invitee_user):
        """Inviting a user who is already a participant returns 409."""
        client.post(
            f"/api/trips/{test_trip}/participants",
            json={"username": test_invitee_user["username"]},
        )
        res = client.post(
            f"/api/trips/{test_trip}/invitations",
            json={"username": test_invitee_user["username"]},
        )
        assert res.status_code == 409
        assert "already a participant" in res.get_json()["error"].lower()

    def test_invite_existing_participant_creates_no_notification(
        self, app, client, test_trip, test_invitee_user
    ):
        """Rejected already-participant invite creates no notification row."""
        client.post(
            f"/api/trips/{test_trip}/participants",
            json={"username": test_invitee_user["username"]},
        )
        with app.app_context():
            before = _db.session.execute(
                select(func.count())
                .select_from(Notification)
                .where(Notification.user_id == test_invitee_user["id"])
            ).scalar()
        client.post(
            f"/api/trips/{test_trip}/invitations",
            json={"username": test_invitee_user["username"]},
        )
        with app.app_context():
            after = _db.session.execute(
                select(func.count())
                .select_from(Notification)
                .where(Notification.user_id == test_invitee_user["id"])
            ).scalar()
        assert after == before


class TestInvitationResponses:
    def _send_invitation(self, client, trip_id, invitee_username):
        """Helper: owner sends invitation and returns the invitation id."""
        res = client.post(
            f"/api/trips/{trip_id}/invitations",
            json={"username": invitee_username},
        )
        assert res.status_code == 201
        return res.get_json()["id"]

    def test_list_pending_empty(self, invitee_client):
        """GET /api/trips/invitations/pending returns empty list when no invitations."""
        c, _ = invitee_client
        res = c.get("/api/trips/invitations/pending")
        assert res.status_code == 200
        assert res.get_json()["invitations"] == []

    def test_list_pending_with_invitation(self, client, test_trip, invitee_client):
        """GET returns the pending invitation with trip title and inviter username."""
        c, invitee = invitee_client
        self._send_invitation(client, test_trip, invitee["username"])
        res = c.get("/api/trips/invitations/pending")
        assert res.status_code == 200
        invitations = res.get_json()["invitations"]
        assert len(invitations) == 1
        assert invitations[0]["trip_id"] == test_trip
        assert "trip_title" in invitations[0]
        assert invitations[0]["inviter_username"] == "s7_owner"

    def test_list_pending_logged_out(self, logged_out_client):
        """GET returns 401 if the requester is not logged in."""
        res = logged_out_client.get("/api/trips/invitations/pending")
        assert res.status_code == 401

    def test_accept_invitation(self, client, test_trip, invitee_client):
        """PATCH with accepted adds the invitee as a participant."""
        c, invitee = invitee_client
        inv_id = self._send_invitation(client, test_trip, invitee["username"])
        res = c.patch(f"/api/trips/invitations/{inv_id}", json={"status": "accepted"})
        assert res.status_code == 200
        assert res.get_json()["status"] == "accepted"

        parts = client.get(f"/api/trips/{test_trip}/participants").get_json()
        usernames = [p["username"] for p in parts["participants"]]
        assert invitee["username"] in usernames

    def test_decline_invitation(self, client, test_trip, invitee_client):
        """PATCH with declined does NOT add the invitee as a participant."""
        c, invitee = invitee_client
        inv_id = self._send_invitation(client, test_trip, invitee["username"])
        res = c.patch(f"/api/trips/invitations/{inv_id}", json={"status": "declined"})
        assert res.status_code == 200
        assert res.get_json()["status"] == "declined"

        parts = client.get(f"/api/trips/{test_trip}/participants").get_json()
        usernames = [p["username"] for p in parts["participants"]]
        assert invitee["username"] not in usernames

    def test_accept_removes_from_pending(self, client, test_trip, invitee_client):
        """After accepting, the invitation no longer appears as pending."""
        c, invitee = invitee_client
        inv_id = self._send_invitation(client, test_trip, invitee["username"])
        c.patch(f"/api/trips/invitations/{inv_id}", json={"status": "accepted"})
        res = c.get("/api/trips/invitations/pending")
        assert all(i["id"] != inv_id for i in res.get_json()["invitations"])

    def test_respond_logged_out(
        self, client, test_trip, invitee_client, logged_out_client
    ):
        """PATCH returns 401 if the requester is not logged in."""
        _, invitee = invitee_client
        inv_id = self._send_invitation(client, test_trip, invitee["username"])
        res = logged_out_client.patch(
            f"/api/trips/invitations/{inv_id}", json={"status": "accepted"}
        )
        assert res.status_code == 401

    def test_respond_wrong_user(self, client, test_trip, invitee_client, diff_client):
        """PATCH returns 403 if the requester is not the invitee."""
        _, invitee = invitee_client
        inv_id = self._send_invitation(client, test_trip, invitee["username"])
        res = diff_client.patch(
            f"/api/trips/invitations/{inv_id}", json={"status": "accepted"}
        )
        assert res.status_code == 403

    def test_respond_not_found(self, invitee_client):
        """PATCH returns 404 for a non-existent invitation."""
        c, _ = invitee_client
        res = c.patch("/api/trips/invitations/999999", json={"status": "accepted"})
        assert res.status_code == 404

    def test_respond_invalid_status(self, client, test_trip, invitee_client):
        """PATCH returns 400 for an unrecognised status value."""
        c, invitee = invitee_client
        inv_id = self._send_invitation(client, test_trip, invitee["username"])
        res = c.patch(f"/api/trips/invitations/{inv_id}", json={"status": "maybe"})
        assert res.status_code == 400

    def test_respond_already_resolved(self, client, test_trip, invitee_client):
        """PATCH returns 409 when the invitation is no longer pending."""
        c, invitee = invitee_client
        inv_id = self._send_invitation(client, test_trip, invitee["username"])
        c.patch(f"/api/trips/invitations/{inv_id}", json={"status": "declined"})
        res = c.patch(f"/api/trips/invitations/{inv_id}", json={"status": "accepted"})
        assert res.status_code == 409

    def test_accept_self_invitation_blocked(self, app, client, test_trip, test_user):
        """Owner accepting an invitation to their own trip returns 409.

        The invitation is inserted directly (bypassing API validation) to
        simulate a stale record that pre-dates the self-invite guard.
        """
        with app.app_context():
            inv = TripInvitation(trip_id=test_trip, invitee_id=test_user["id"])
            _db.session.add(inv)
            _db.session.commit()
            inv_id = inv.id

        res = client.patch(
            f"/api/trips/invitations/{inv_id}", json={"status": "accepted"}
        )
        assert res.status_code == 409
        assert "owner" in res.get_json()["error"].lower()

        # Verify no TripParticipant row was created for the owner
        with app.app_context():
            row = _db.session.execute(
                select(TripParticipant).where(
                    TripParticipant.trip_id == test_trip,
                    TripParticipant.user_id == test_user["id"],
                )
            ).scalar()
        assert row is None

    def test_accept_when_already_participant_no_duplicate(
        self, app, client, test_trip, invitee_client
    ):
        """Accepting after being directly added creates no duplicate participant row.

        Scenario: invitation is legitimate when created; owner later adds the
        user directly; invitee accepts the now-stale invitation. The status
        updates to accepted but TripParticipant is not duplicated.
        """
        c, invitee = invitee_client
        inv_id = self._send_invitation(client, test_trip, invitee["username"])
        # Add as direct participant after invitation was sent
        client.post(
            f"/api/trips/{test_trip}/participants",
            json={"username": invitee["username"]},
        )
        res = c.patch(f"/api/trips/invitations/{inv_id}", json={"status": "accepted"})
        assert res.status_code == 200

        with app.app_context():
            count = _db.session.execute(
                select(func.count())
                .select_from(TripParticipant)
                .where(
                    TripParticipant.trip_id == test_trip,
                    TripParticipant.user_id == invitee["id"],
                )
            ).scalar()
        assert count == 1


class TestTripParticipants:
    def test_update_participant_permissions_success(
        self, client, test_trip, test_invitee_user
    ):
        """PATCH updates can_edit and returns 200."""
        client.post(
            f"/api/trips/{test_trip}/participants",
            json={"username": test_invitee_user["username"]},
        )
        response = client.patch(
            f"/api/trips/{test_trip}/participants/{test_invitee_user['username']}",
            json={"can_edit": True},
        )
        assert response.status_code == 200
        assert response.get_json()["can_edit"] is True

    def test_update_participant_permissions_invalid_value(
        self, client, test_trip, test_invitee_user
    ):
        """PATCH with an invalid can_edit value returns 400."""
        response = client.patch(
            f"/api/trips/{test_trip}/participants/{test_invitee_user['username']}",
            json={"can_edit": "yes"},
        )
        assert response.status_code == 400

    def test_update_participant_permissions_missing_trip(
        self, client, test_invitee_user
    ):
        """PATCH for a non-existent trip returns 404."""
        response = client.patch(
            f"/api/trips/999999/participants/{test_invitee_user['username']}",
            json={"can_edit": True},
        )
        assert response.status_code == 404

    def test_update_participant_permissions_not_owner(
        self, diff_client, test_trip, test_invitee_user
    ):
        """PATCH returns 403 if the requester does not own the trip."""
        response = diff_client.patch(
            f"/api/trips/{test_trip}/participants/{test_invitee_user['username']}",
            json={"can_edit": True},
        )
        assert response.status_code == 403

    def test_update_participant_permissions_missing_user(self, client, test_trip):
        """PATCH for a username that is not a participant returns 404."""
        response = client.patch(
            f"/api/trips/{test_trip}/participants/missing_s7",
            json={"can_edit": True},
        )
        assert response.status_code == 404

    def test_update_participant_permissions_not_participant(
        self, client, test_trip, test_invitee_user
    ):
        """PATCH for a known user who is not a participant returns 404."""
        response = client.patch(
            f"/api/trips/{test_trip}/participants/{test_invitee_user['username']}",
            json={"can_edit": True},
        )
        assert response.status_code == 404

    def test_add_participant_success(self, client, test_trip, test_invitee_user):
        """Adding a participant returns 201 with participant data."""
        res = client.post(
            f"/api/trips/{test_trip}/participants",
            json={"username": test_invitee_user["username"]},
        )
        assert res.status_code == 201
        data = res.get_json()
        assert data["username"] == test_invitee_user["username"]
        assert data["trip_id"] == test_trip

    def test_add_participant_duplicate(self, client, test_trip, test_invitee_user):
        """Adding the same participant twice returns 409."""
        client.post(
            f"/api/trips/{test_trip}/participants",
            json={"username": test_invitee_user["username"]},
        )
        res = client.post(
            f"/api/trips/{test_trip}/participants",
            json={"username": test_invitee_user["username"]},
        )
        assert res.status_code == 409

    def test_add_participant_nonexistent_trip(self, client, test_invitee_user):
        """Adding a participant to a nonexistent trip returns 404."""
        res = client.post(
            "/api/trips/999999/participants",
            json={"username": test_invitee_user["username"]},
        )
        assert res.status_code == 404

    def test_list_participants(self, client, test_trip, test_invitee_user):
        """GET participants returns the added participant."""
        client.post(
            f"/api/trips/{test_trip}/participants",
            json={"username": test_invitee_user["username"]},
        )
        res = client.get(f"/api/trips/{test_trip}/participants")
        assert res.status_code == 200
        usernames = [p["username"] for p in res.get_json()["participants"]]
        assert test_invitee_user["username"] in usernames

    def test_list_participants_missing_trip(self, client):
        """GET participants for a nonexistent trip returns 404."""
        response = client.get("/api/trips/999999/participants")
        assert response.status_code == 404

    def test_participant_can_view_trip(self, participant_client, test_trip):
        """A trip participant can view the trip details."""
        res = participant_client.get(f"/api/trips/{test_trip}")
        assert res.status_code == 200
        assert res.get_json()["id"] == test_trip

    def test_non_participant_cannot_view_trip(self, diff_client, test_trip):
        """A logged-in user who is not a participant is denied access."""
        res = diff_client.get(f"/api/trips/{test_trip}")
        assert res.status_code == 403

    def test_participant_can_view_activities(self, participant_client, test_trip):
        """A trip participant can fetch the trip's activity list."""
        res = participant_client.get(f"/api/trips/{test_trip}/activities")
        assert res.status_code == 200
        assert "activities" in res.get_json()

    def test_remove_participant_success(self, client, test_trip, test_invitee_user):
        """Owner removes a participant and receives 200."""
        client.post(
            f"/api/trips/{test_trip}/participants",
            json={"username": test_invitee_user["username"]},
        )
        res = client.delete(
            f"/api/trips/{test_trip}/participants/{test_invitee_user['username']}"
        )
        assert res.status_code == 200
        assert res.get_json()["success"] is True

    def test_remove_participant_logged_out(
        self, logged_out_client, test_trip, test_invitee_user
    ):
        """DELETE returns 401 if the requester is not logged in."""
        res = logged_out_client.delete(
            f"/api/trips/{test_trip}/participants/{test_invitee_user['username']}"
        )
        assert res.status_code == 401

    def test_remove_participant_not_owner(
        self, diff_client, test_trip, test_invitee_user
    ):
        """DELETE returns 403 if the requester does not own the trip."""
        res = diff_client.delete(
            f"/api/trips/{test_trip}/participants/{test_invitee_user['username']}"
        )
        assert res.status_code == 403

    def test_remove_participant_not_found(self, client, test_trip):
        """DELETE returns 404 if the username is not on the participant list."""
        res = client.delete(f"/api/trips/{test_trip}/participants/nobody_xyz_s7")
        assert res.status_code == 404

    def test_remove_participant_missing_trip(self, client):
        """DELETE returns 404 if the trip does not exist."""
        response = client.delete("/api/trips/999999/participants/nobody_xyz_s7")
        assert response.status_code == 404

    def test_remove_known_user_who_is_not_participant(
        self, client, test_trip, test_invitee_user
    ):
        """DELETE returns 404 if the username is known but not a participant."""
        response = client.delete(
            f"/api/trips/{test_trip}/participants/{test_invitee_user['username']}"
        )
        assert response.status_code == 404

    def test_remove_participant_revokes_access(
        self, client, participant_client, test_trip
    ):
        """After removal, the ex-participant can no longer view the trip."""
        assert participant_client.get(f"/api/trips/{test_trip}").status_code == 200
        res = client.delete(f"/api/trips/{test_trip}/participants/s7_participant")
        assert res.status_code == 200
        assert participant_client.get(f"/api/trips/{test_trip}").status_code == 403

    def test_add_participant_logged_out(
        self, logged_out_client, test_trip, test_invitee_user
    ):
        """POST returns 401 if the requester is not logged in."""
        res = logged_out_client.post(
            f"/api/trips/{test_trip}/participants",
            json={"username": test_invitee_user["username"]},
        )
        assert res.status_code == 401

    def test_add_participant_not_owner(self, diff_client, test_trip, test_invitee_user):
        """POST returns 403 if the requester does not own the trip."""
        res = diff_client.post(
            f"/api/trips/{test_trip}/participants",
            json={"username": test_invitee_user["username"]},
        )
        assert res.status_code == 403

    def test_get_participants_logged_out(self, logged_out_client, test_trip):
        """GET returns 401 if the requester is not logged in."""
        res = logged_out_client.get(f"/api/trips/{test_trip}/participants")
        assert res.status_code == 401

    def test_get_participants_unrelated_user_denied(self, diff_client, test_trip):
        """GET returns 403 for a user who is neither the owner nor a participant."""
        res = diff_client.get(f"/api/trips/{test_trip}/participants")
        assert res.status_code == 403

    def test_get_participants_participant_can_view(self, participant_client, test_trip):
        """A trip participant can view the participant list."""
        res = participant_client.get(f"/api/trips/{test_trip}/participants")
        assert res.status_code == 200
        assert "participants" in res.get_json()

    def test_remove_participant_clears_their_availability(
        self, client, participant_client, test_trip
    ):
        """Removing a participant also deletes their availability for that trip."""
        res = participant_client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-01", "end_date": "2027-01-05"}]},
        )
        assert res.status_code == 200

        client.delete(f"/api/trips/{test_trip}/participants/s7_participant")

        avail = client.get(f"/api/trips/{test_trip}/availability").get_json()
        usernames = [entry["username"] for entry in avail["availability"]]
        assert "s7_participant" not in usernames

    def test_remove_participant_clears_their_suggestions(
        self, client, participant_client, test_trip
    ):
        """Removing a participant also deletes their suggestions for that trip."""
        res = participant_client.post(
            f"/api/trips/{test_trip}/suggestions",
            json={"note": "Move the trip dates to February."},
        )
        assert res.status_code == 201

        client.delete(f"/api/trips/{test_trip}/participants/s7_participant")

        suggestions = client.get(f"/api/trips/{test_trip}/suggestions").get_json()[
            "suggestions"
        ]
        assert all(s["submitter_username"] != "s7_participant" for s in suggestions)

    def test_remove_does_not_clear_other_participants_availability(
        self, app, client, participant_client, test_trip
    ):
        """Removing participant A leaves participant B's availability intact."""
        from tests.conftest import _delete_test_user, _signup_test_user

        second = "s7_second_part"
        _delete_test_user(app, second)
        c2 = app.test_client()
        _signup_test_user(c2, second, f"{second}@coord.test", "S7 Second")
        client.post(f"/api/trips/{test_trip}/participants", json={"username": second})

        c2.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-02", "end_date": "2027-01-07"}]},
        )

        client.delete(f"/api/trips/{test_trip}/participants/s7_participant")

        avail = client.get(f"/api/trips/{test_trip}/availability").get_json()
        usernames = [entry["username"] for entry in avail["availability"]]
        assert second in usernames

        _delete_test_user(app, second)

    def test_remove_does_not_clear_other_participants_suggestions(
        self, app, client, participant_client, test_trip
    ):
        """Removing participant A leaves participant B's suggestions intact."""
        from tests.conftest import _delete_test_user, _signup_test_user

        second = "s7_second_sugg"
        _delete_test_user(app, second)
        c2 = app.test_client()
        _signup_test_user(c2, second, f"{second}@coord.test", "S7 Second S")
        client.post(f"/api/trips/{test_trip}/participants", json={"username": second})

        res = c2.post(
            f"/api/trips/{test_trip}/suggestions",
            json={"note": "Add a beach day."},
        )
        assert res.status_code == 201

        client.delete(f"/api/trips/{test_trip}/participants/s7_participant")

        suggestions = client.get(f"/api/trips/{test_trip}/suggestions").get_json()[
            "suggestions"
        ]
        assert any(s["submitter_username"] == second for s in suggestions)

        _delete_test_user(app, second)

    def test_add_participant_self(self, client, test_trip, test_user):
        """Owner adding themselves as a participant returns 409."""
        res = client.post(
            f"/api/trips/{test_trip}/participants",
            json={"username": test_user["username"]},
        )
        assert res.status_code == 409
        assert "owner" in res.get_json()["error"].lower()

    def test_add_participant_self_creates_no_participant_record(
        self, app, client, test_trip, test_user
    ):
        """Rejected self-add creates no TripParticipant row for the owner."""
        client.post(
            f"/api/trips/{test_trip}/participants",
            json={"username": test_user["username"]},
        )
        with app.app_context():
            row = _db.session.execute(
                select(TripParticipant).where(
                    TripParticipant.trip_id == test_trip,
                    TripParticipant.user_id == test_user["id"],
                )
            ).scalar()
        assert row is None


class TestLeaveTrip:
    def test_participant_can_leave(self, participant_client, test_trip):
        """DELETE /leave returns 200 and success for a valid participant."""
        res = participant_client.delete(f"/api/trips/{test_trip}/leave")
        assert res.status_code == 200
        assert res.get_json()["success"] is True

    def test_leave_revokes_trip_access(self, participant_client, test_trip):
        """After leaving, the former participant cannot view the trip."""
        assert participant_client.get(f"/api/trips/{test_trip}").status_code == 200
        participant_client.delete(f"/api/trips/{test_trip}/leave")
        assert participant_client.get(f"/api/trips/{test_trip}").status_code == 403

    def test_leave_clears_availability(self, client, participant_client, test_trip):
        """Leaving a trip deletes the participant's availability for that trip."""
        participant_client.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-01", "end_date": "2027-01-05"}]},
        )
        participant_client.delete(f"/api/trips/{test_trip}/leave")

        avail = client.get(f"/api/trips/{test_trip}/availability").get_json()
        usernames = [entry["username"] for entry in avail["availability"]]
        assert "s7_participant" not in usernames

    def test_leave_clears_suggestions(self, client, participant_client, test_trip):
        """Leaving a trip deletes the participant's suggestions for that trip."""
        participant_client.post(
            f"/api/trips/{test_trip}/suggestions",
            json={"note": "Consider a shorter itinerary."},
        )
        participant_client.delete(f"/api/trips/{test_trip}/leave")

        suggestions = client.get(f"/api/trips/{test_trip}/suggestions").get_json()[
            "suggestions"
        ]
        assert all(s["submitter_username"] != "s7_participant" for s in suggestions)

    def test_leave_does_not_clear_others_availability(
        self, app, client, participant_client, test_trip
    ):
        """A participant leaving does not remove the owner's availability."""
        from tests.conftest import _delete_test_user, _signup_test_user

        second = "s7_leave_other"
        _delete_test_user(app, second)
        c2 = app.test_client()
        _signup_test_user(c2, second, f"{second}@coord.test", "S7 Leave Other")
        client.post(f"/api/trips/{test_trip}/participants", json={"username": second})

        c2.put(
            f"/api/trips/{test_trip}/availability",
            json={"ranges": [{"start_date": "2027-01-03", "end_date": "2027-01-08"}]},
        )

        participant_client.delete(f"/api/trips/{test_trip}/leave")

        avail = client.get(f"/api/trips/{test_trip}/availability").get_json()
        usernames = [entry["username"] for entry in avail["availability"]]
        assert second in usernames

        _delete_test_user(app, second)

    def test_owner_cannot_leave(self, client, test_trip):
        """Trip owner receives 403 when attempting to leave their own trip."""
        res = client.delete(f"/api/trips/{test_trip}/leave")
        assert res.status_code == 403
        assert "owner" in res.get_json()["error"].lower()

    def test_non_participant_cannot_leave(self, diff_client, test_trip):
        """A user who is not a participant receives 403."""
        res = diff_client.delete(f"/api/trips/{test_trip}/leave")
        assert res.status_code == 403

    def test_logged_out_cannot_leave(self, logged_out_client, test_trip):
        """An unauthenticated request receives 401."""
        res = logged_out_client.delete(f"/api/trips/{test_trip}/leave")
        assert res.status_code == 401

    def test_nonexistent_trip_returns_404(self, participant_client):
        """DELETE /leave on a non-existent trip ID returns 404."""
        res = participant_client.delete("/api/trips/999999/leave")
        assert res.status_code == 404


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

    def test_blocked_owner_trips_excluded_bidirectionally(self, app, client):
        """Trips from users who blocked the searcher, or were blocked, are hidden."""
        from tests.conftest import _delete_test_user, _signup_test_user

        blocker_username = "s39_blocker"
        blocked_username = "s39_blocked"
        _delete_test_user(app, blocker_username)
        _delete_test_user(app, blocked_username)

        blocker_client = app.test_client()
        _signup_test_user(
            blocker_client, blocker_username, f"{blocker_username}@coord.test"
        )
        blocked_client = app.test_client()
        _signup_test_user(
            blocked_client, blocked_username, f"{blocked_username}@coord.test"
        )

        blocker_id = blocker_client.get("/api/auth/me").get_json()["id"]
        blocked_id = blocked_client.get("/api/auth/me").get_json()["id"]

        # blocker has blocked the searching user
        searcher_username = client.get("/api/auth/me").get_json()["username"]
        blocker_client.post("/api/blocks", json={"username": searcher_username})

        # searching user has blocked the other user
        client.post("/api/blocks", json={"username": blocked_username})

        blocker_trip_id = _add_trip(
            app, blocker_id, "Blocker Trip", "2027-06-01", "2027-06-10"
        )
        blocked_trip_id = _add_trip(
            app, blocked_id, "Blocked Trip", "2027-06-01", "2027-06-10"
        )

        response = client.get("/api/trips/search_public_trips?location=Purdue")
        trip_ids = [t["id"] for t in response.get_json()["trips"]]

        assert blocker_trip_id not in trip_ids, "blocked-me owner trip must be hidden"
        assert blocked_trip_id not in trip_ids, "i-blocked owner trip must be hidden"

        _delete_test_user(app, blocker_username)
        _delete_test_user(app, blocked_username)
