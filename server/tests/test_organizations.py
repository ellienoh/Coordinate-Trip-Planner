"""Tests for the organization-related endpoints."""

from extensions import db as _db
from models.organization import Organization


class TestCreateOrganization:
    def test_create_organization_success(self, client):
        """POST /api/organizations creates a new organization and returns 201."""
        res = client.post(
            "/api/orgs",
            json={
                "title": "Test Organization",
                "about": "This is a test organization.",
                "is_public": True,
                "member_limit": 10,
                "request_to_join": True,
            },
        )
        assert res.status_code == 201
        data = res.get_json()
        assert data["title"] == "Test Organization"
        assert data["about"] == "This is a test organization."
        assert data["is_public"] is True
        assert data["member_limit"] == 10
        assert data["request_to_join"] is True
        assert data["member_count"] == 1

    def test_create_organization_ignores_member_count(self, client):
        """The member count always starts at 1, whatever the client sends."""
        for bad_count in (99, -5, 0):
            res = client.post(
                "/api/orgs",
                json={
                    "title": "Count Test",
                    "about": "About",
                    "member_limit": 2,
                    "member_count": bad_count,
                },
            )
            assert res.status_code == 201
            assert res.get_json()["member_count"] == 1

    def test_create_organization_logged_out(self, logged_out_client):
        """POST /api/organizations returns 401 if user is not logged in."""
        res = logged_out_client.post(
            "/api/orgs",
            json={
                "title": "Test Organization",
                "about": "This is a test organization.",
                "is_public": True,
                "member_limit": 10,
                "request_to_join": True,
            },
        )
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_create_organization_missing_title(self, client):
        """POST /api/organizations returns 400 if title is missing."""
        res = client.post(
            "/api/orgs",
            json={
                "about": "This is a test organization.",
                "is_public": True,
                "member_limit": 10,
                "request_to_join": True,
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "Title cannot be empty"

    def test_create_organization_missing_about(self, client):
        """POST /api/organizations returns 400 if about is missing."""
        res = client.post(
            "/api/orgs",
            json={
                "title": "Test Organization",
                "is_public": True,
                "member_limit": 10,
                "request_to_join": True,
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "About section cannot be empty"

    def test_create_organization_missing_is_public(self, client):
        """POST /api/organizations returns 400 if is_public is missing."""
        res = client.post(
            "/api/orgs",
            json={
                "title": "Test Organization",
                "about": "This is a test organization.",
                "member_limit": 10,
                "request_to_join": True,
            },
        )
        assert res.status_code == 201
        assert res.get_json()["is_public"] is False

    def test_create_organization_missing_member_limit(self, client):
        """POST /api/organizations returns 200 if member_limit is missing."""
        res = client.post(
            "/api/orgs",
            json={
                "title": "Test Organization",
                "about": "This is a test organization.",
                "is_public": True,
                "request_to_join": True,
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "Member limit must be provided"

    def test_create_organization_invalid_member_limit(self, client):
        """POST /api/organizations returns 400 if member_limit is invalid."""
        res = client.post(
            "/api/orgs",
            json={
                "title": "Test Organization",
                "about": "This is a test organization.",
                "is_public": True,
                "member_limit": -5,
                "request_to_join": True,
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "Member limit must between 2 and 100"


class TestListOwnedOrganizations:
    def test_list_owned_organizations_success(self, client, test_organization):
        """GET returns a list of organizations for the logged-in user."""
        res = client.get("/api/orgs/owned_orgs")
        assert res.status_code == 200
        data = res.get_json()
        assert isinstance(data, dict)
        assert "active" in data
        assert "archived" in data
        assert any(org["id"] == test_organization for org in data["active"])

    def test_list_owned_organizations_logged_out(self, logged_out_client):
        """GET /api/organizations/owned_orgs returns 401 if user is not logged in."""
        res = logged_out_client.get("/api/orgs/owned_orgs")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"


class TestListMemberOrganizations:
    def test_list_member_organizations_success(self, member_client, open_organization):
        """GET returns a list of organizations for the logged-in user."""
        member_client.post(f"/api/orgs/{open_organization}/join")
        res = member_client.get("/api/orgs/member_orgs")
        assert res.status_code == 200
        data = res.get_json()
        assert isinstance(data, dict)
        assert "active" in data
        assert "archived" in data
        assert any(org["id"] == open_organization for org in data["active"])

    def test_list_member_organizations_logged_out(self, logged_out_client):
        """GET /api/organizations/member_orgs returns 401 if user is not logged in."""
        res = logged_out_client.get("/api/orgs/member_orgs")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"


def _public_org(client, title):
    """Create a public organization with the given title and return its id."""
    res = client.post(
        "/api/orgs",
        json={
            "title": title,
            "about": "About",
            "is_public": True,
            "request_to_join": False,
            "member_limit": 5,
        },
    )
    assert res.status_code == 201
    return res.get_json()["id"]


class TestListPublicOrganizations:
    def test_list_public_organizations_success(self, client, test_organization):
        """GET /api/organizations/public returns a list of all public organizations."""
        # Make the organization public
        client.post(
            f"/api/orgs/{test_organization}",
            json={
                "title": "Test Organization",
                "about": "This is a test organization.",
                "is_public": True,
                "member_limit": 10,
                "request_to_join": True,
            },
        )
        res = client.get("/api/orgs/public_orgs")
        assert res.status_code == 200
        data = res.get_json()
        assert isinstance(data, list)
        assert any(org["id"] == test_organization for org in data)

    def test_list_public_organizations_logged_out(self, logged_out_client):
        """GET /api/organizations/public returns 401 if user is not logged in."""
        res = logged_out_client.get("/api/orgs/public_orgs")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_list_public_organizations_no_archived(self, client, test_organization):
        """GET /api/organizations/public does not return archived organizations."""
        # Archive the organization
        client.post(f"/api/orgs/{test_organization}/archive")
        res = client.get("/api/orgs/public_orgs")
        assert res.status_code == 200
        data = res.get_json()
        assert isinstance(data, list)
        assert all(org["id"] != test_organization for org in data)

    def test_list_public_organizations_no_private(self, client, test_organization):
        """GET /api/organizations/public does not return private organizations."""
        # Make the organization private
        client.post(
            f"/api/orgs/{test_organization}",
            json={
                "title": "Test Organization",
                "about": "This is a test organization.",
                "is_public": False,
                "member_limit": 10,
                "request_to_join": True,
            },
        )
        res = client.get("/api/orgs/public_orgs")
        assert res.status_code == 200
        data = res.get_json()
        assert isinstance(data, list)
        assert all(org["id"] != test_organization for org in data)

    def test_search_public_organizations_by_name(self, client):
        """GET /api/orgs/public_orgs?q= matches part of a name, ignoring case."""
        hiking = _public_org(client, "Purdue Hiking Club")
        chess = _public_org(client, "Chess Club")
        res = client.get("/api/orgs/public_orgs?q=HIKING")
        assert res.status_code == 200
        ids = [org["id"] for org in res.get_json()]
        assert hiking in ids
        assert chess not in ids

    def test_search_public_organizations_no_match(self, client, test_organization):
        """GET /api/orgs/public_orgs?q= returns an empty list if nothing matches."""
        res = client.get("/api/orgs/public_orgs?q=zzz-no-such-name")
        assert res.status_code == 200
        assert res.get_json() == []

    def test_search_public_organizations_blank_returns_all(self, client):
        """A blank search returns every public organization."""
        hiking = _public_org(client, "Purdue Hiking Club")
        chess = _public_org(client, "Chess Club")
        res = client.get("/api/orgs/public_orgs?q=%20%20")
        ids = [org["id"] for org in res.get_json()]
        assert hiking in ids
        assert chess in ids

    def test_search_public_organizations_skips_private_and_archived(self, client):
        """Search never returns private or archived organizations."""
        private = _public_org(client, "Secret Club")
        archived = _public_org(client, "Old Club")
        client.post(
            f"/api/orgs/{private}",
            json={
                "title": "Secret Club",
                "about": "About",
                "is_public": False,
                "member_limit": 5,
                "request_to_join": False,
            },
        )
        client.post(f"/api/orgs/{archived}/archive")
        res = client.get("/api/orgs/public_orgs?q=club")
        ids = [org["id"] for org in res.get_json()]
        assert private not in ids
        assert archived not in ids

    def test_search_public_organizations_wildcards_are_plain_text(self, client):
        """The characters % and _ are searched as normal text, not wildcards."""
        fun = _public_org(client, "100% Fun")
        chess = _public_org(client, "Chess Club")
        res = client.get("/api/orgs/public_orgs?q=%25")
        ids = [org["id"] for org in res.get_json()]
        assert fun in ids
        assert chess not in ids
        res = client.get("/api/orgs/public_orgs?q=_")
        ids = [org["id"] for org in res.get_json()]
        assert fun not in ids
        assert chess not in ids

    def test_search_public_organizations_logged_out(self, logged_out_client):
        """GET /api/orgs/public_orgs?q= returns 401 if user is not logged in."""
        res = logged_out_client.get("/api/orgs/public_orgs?q=club")
        assert res.status_code == 401


class TestGetOrganization:
    def test_get_organization_success_owner(
        self, client, member_client, open_organization
    ):
        """GET /api/organizations/<id> returns the organization details."""
        member_client.post(f"/api/orgs/{open_organization}/join")

        res = client.get(f"/api/orgs/{open_organization}")
        assert res.status_code == 200
        data = res.get_json()
        assert data["id"] == open_organization
        assert data["title"] == "Story7 Test Organization"
        assert data["about"] == "This is a test organization for Story7."
        assert data["member_limit"] == 2
        assert data["member_count"] == 2
        assert data["request_to_join"] is False
        assert data["is_public"] is True
        assert data["owner"]["username"] == "s7_owner"
        assert data["organizers"] == []
        assert [m["username"] for m in data["members"]] == ["s7_member"]

    def test_get_organization_success_member(self, member_client, open_organization):
        """GET /api/organizations/<id> returns the organization details for a member."""
        member_client.post(f"/api/orgs/{open_organization}/join")
        res = member_client.get(f"/api/orgs/{open_organization}")
        assert res.status_code == 200
        data = res.get_json()
        assert data["id"] == open_organization
        assert data["title"] == "Story7 Test Organization"
        assert data["about"] == "This is a test organization for Story7."
        assert data["member_limit"] == 2
        assert data["member_count"] == 2
        assert data["request_to_join"] is False
        assert data["is_public"] is True
        assert data["owner"]["username"] == "s7_owner"
        assert data["organizers"] == []
        assert [m["username"] for m in data["members"]] == ["s7_member"]

    def test_get_organization_not_found(self, client):
        """GET returns 404 if the organization ID does not exist."""
        res = client.get("/api/orgs/999999")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Organization not found"

    def test_get_organization_logged_out(self, logged_out_client, test_organization):
        """GET /api/organizations/<id> returns 401 if user is not logged in."""
        res = logged_out_client.get(f"/api/orgs/{test_organization}")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_get_organization_invalid_id(self, client):
        """GET /api/organizations/<id> returns 404 if the organization ID is invalid."""
        res = client.get("/api/orgs/invalid")
        assert res.status_code == 404

    def test_get_organization_missing_id(self, client):
        """GET /api/organizations/<id> returns 404 if the organization ID is missing."""
        res = client.get("/api/orgs/")
        assert res.status_code == 404

    def test_get_organization_not_member(self, diff_client, test_organization):
        """GET returns 403 if user is not a member of the organization."""
        res = diff_client.get(f"/api/orgs/{test_organization}")
        assert res.status_code == 403
        assert res.get_json()["error"] == "Only members have permission"


class TestUpdateOrganization:
    def test_update_organization_success(self, client, test_organization):
        """POST /api/organizations/<id> updates the organization details."""
        res = client.post(
            f"/api/orgs/{test_organization}",
            json={
                "title": "Updated Test Organization",
                "about": "This is an updated test organization.",
                "is_public": True,
                "member_limit": 20,
                "request_to_join": False,
            },
        )
        assert res.status_code == 200
        data = res.get_json()
        assert data["title"] == "Updated Test Organization"
        assert data["about"] == "This is an updated test organization."
        assert data["is_public"] is True
        assert data["member_limit"] == 20
        assert data["request_to_join"] is False
        assert data["member_count"] == 1
        assert data["about"] == "This is an updated test organization."

    def test_update_organization_logged_out(self, logged_out_client, test_organization):
        """POST /api/organizations/<id> returns 401 if user is not logged in."""
        res = logged_out_client.post(
            f"/api/orgs/{test_organization}",
            json={
                "title": "Updated Test Organization",
                "about": "This is an updated test organization.",
                "is_public": True,
                "member_limit": 20,
                "request_to_join": False,
            },
        )
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_update_organization_not_owner(self, diff_client, test_organization):
        """POST returns 403 if user is not the owner of the organization."""
        res = diff_client.post(
            f"/api/orgs/{test_organization}",
            json={
                "title": "Updated Test Organization",
                "about": "This is an updated test organization.",
                "is_public": True,
                "member_limit": 20,
                "request_to_join": False,
            },
        )
        assert res.status_code == 403
        assert res.get_json()["error"] == "Only the owner has permission"

    def test_update_organization_not_found(self, client):
        """POST returns 404 if the organization ID does not exist."""
        res = client.post(
            "/api/orgs/999999",
            json={
                "title": "Updated Test Organization",
                "about": "This is an updated test organization.",
                "is_public": True,
                "member_limit": 20,
                "request_to_join": False,
            },
        )
        assert res.status_code == 404
        assert res.get_json()["error"] == "Organization not found"

    def test_update_organization_invalid_id(self, client):
        """POST returns 404 if the organization ID is invalid."""
        res = client.post(
            "/api/orgs/invalid",
            json={
                "title": "Updated Test Organization",
                "about": "This is an updated test organization.",
                "is_public": True,
                "member_limit": 20,
                "request_to_join": False,
            },
        )
        assert res.status_code == 404

    def test_update_organization_missing_title(self, client, test_organization):
        """POST /api/organizations/<id> returns 400 if title is missing."""
        res = client.post(
            f"/api/orgs/{test_organization}",
            json={
                "about": "This is an updated test organization.",
                "is_public": True,
                "member_limit": 20,
                "request_to_join": False,
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "Title cannot be empty"

    def test_update_organization_missing_about(self, client, test_organization):
        """POST /api/organizations/<id> returns 400 if about is missing."""
        res = client.post(
            f"/api/orgs/{test_organization}",
            json={
                "title": "Updated Test Organization",
                "is_public": True,
                "member_limit": 20,
                "request_to_join": False,
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "About section cannot be empty"

    def test_update_organization_missing_is_public(self, client, test_organization):
        """POST /api/organizations/<id> returns 200 if is_public is missing."""
        res = client.post(
            f"/api/orgs/{test_organization}",
            json={
                "title": "Updated Test Organization",
                "about": "This is an updated test organization.",
                "member_limit": 20,
                "request_to_join": True,
            },
        )
        assert res.get_json()["is_public"] is False
        assert res.status_code == 200

    def test_update_organization_missing_member_limit(self, client, test_organization):
        """POST /api/organizations/<id> returns 400 if member_limit is missing."""
        res = client.post(
            f"/api/orgs/{test_organization}",
            json={
                "title": "Updated Test Organization",
                "about": "This is an updated test organization.",
                "is_public": True,
                "request_to_join": False,
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "Member limit must be provided"

    def test_update_organization_invalid_member_limit(self, client, test_organization):
        """POST /api/organizations/<id> returns 400 if member_limit is invalid."""
        res = client.post(
            f"/api/orgs/{test_organization}",
            json={
                "title": "Updated Test Organization",
                "about": "This is an updated test organization.",
                "is_public": True,
                "member_limit": -5,
                "request_to_join": False,
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "Member limit must be between 2 and 100"

    def test_update_organization_member_limit_less_than_current_count(
        self, client, test_organization, member_client, diff_client
    ):
        """POST returns 400 if member_limit is less than current member_count."""
        res1 = client.post(
            f"/api/orgs/{test_organization}",
            json={
                "title": "Story7 Test Organization",
                "about": "This is a test organization for Story7.",
                "is_public": True,
                "member_limit": 3,
                "request_to_join": False,
            },
        )
        assert res1.status_code == 200
        member_client.post(f"/api/orgs/{test_organization}/join")
        diff_client.post(f"/api/orgs/{test_organization}/join")
        res = client.post(
            f"/api/orgs/{test_organization}",
            json={
                "title": "Updated Test Organization",
                "about": "This is an updated test organization.",
                "is_public": True,
                "member_limit": 2,
                "request_to_join": False,
            },
        )
        assert res.status_code == 400
        assert (
            res.get_json()["error"]
            == "Member limit cannot be less than current member count"
        )


class TestDeleteOrganization:
    def test_delete_organization_success(self, client, test_organization):
        """DELETE /api/organizations/<id> deletes the organization."""
        res = client.delete(f"/api/orgs/{test_organization}")
        assert res.status_code == 200
        data = res.get_json()
        assert data["success"] is True

    def test_delete_organization_logged_out(self, logged_out_client, test_organization):
        """DELETE /api/organizations/<id> returns 401 if user is not logged in."""
        res = logged_out_client.delete(f"/api/orgs/{test_organization}")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_delete_organization_not_owner(self, diff_client, test_organization):
        """DELETE returns 403 if user is not the owner of the organization."""
        res = diff_client.delete(f"/api/orgs/{test_organization}")
        assert res.status_code == 403
        assert res.get_json()["error"] == "Only the owner has permission"

    def test_delete_organization_not_found(self, client):
        """DELETE returns 404 if the organization ID does not exist."""
        res = client.delete("/api/orgs/999999")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Organization not found"


class TestOrganizationTrips:
    def create_trip(self, client, organization_id, **overrides):
        """Helper method to create a trip for an organization."""
        body = {
            "title": "Official Trip",
            "start_date": "2027-02-01",
            "end_date": "2027-02-05",
        }
        body.update(overrides)
        return client.post(f"/api/orgs/{organization_id}/trips", json=body)

    def test_list_organization_trips(self, client, test_organization):
        """GET /api/orgs/<id>/trips returns a list of trips for the organization."""
        current = self.create_trip(client, test_organization)
        assert current.status_code == 201
        archived = self.create_trip(
            client, test_organization, title="Archived Trip"
        ).get_json()["id"]
        assert (
            client.post(
                f"/api/orgs/{test_organization}/trips/{archived}/archive"
            ).status_code
            == 200
        )

        response = client.get(f"/api/orgs/{test_organization}/trips")
        assert response.status_code == 200
        data = response.get_json()
        assert len(data["current"]) == 1
        assert len(data["archived"]) == 1
        assert data["current"][0]["can_manage"] is True

    def test_create_organization_trip_validation(self, client, test_organization):
        """POST /api/orgs/<id>/trips returns 400 for invalid input."""
        endpoint = f"/api/orgs/{test_organization}/trips"
        for body, message in (
            ({}, "name, start_date, and end_date are required"),
            (
                {"title": "Trip", "start_date": "bad", "end_date": "2027-01-02"},
                "Invalid date format. Use YYYY-MM-DD.",
            ),
            (
                {
                    "title": "Trip",
                    "start_date": "2027-01-03",
                    "end_date": "2027-01-02",
                },
                "start_date cannot be after end_date",
            ),
        ):
            response = client.post(endpoint, json=body)
            assert response.status_code == 400
            assert response.get_json()["error"] == message

    def test_update_organization_trip(self, client, test_organization):
        """PATCH /api/orgs/<id>/trips/<trip_id> updates the trip details."""
        trip_id = self.create_trip(client, test_organization).get_json()["id"]
        response = client.patch(
            f"/api/orgs/{test_organization}/trips/{trip_id}",
            json={
                "title": "Updated Trip",
                "start_date": "2027-03-01",
                "end_date": "2027-03-04",
            },
        )
        assert response.status_code == 200
        assert response.get_json()["title"] == "Updated Trip"

    def test_update_organization_trip_errors(self, client, test_organization):
        """PATCH returns errors for invalid input or permissions."""
        endpoint = f"/api/orgs/{test_organization}/trips/999999"
        assert client.patch(endpoint, json={}).status_code == 404

        trip_id = self.create_trip(client, test_organization).get_json()["id"]
        assert (
            client.patch(
                f"/api/orgs/{test_organization}/trips/{trip_id}", json={}
            ).status_code
            == 400
        )

        assert (
            client.post(
                f"/api/orgs/{test_organization}/trips/{trip_id}/archive"
            ).status_code
            == 200
        )
        assert (
            client.patch(
                f"/api/orgs/{test_organization}/trips/{trip_id}",
                json={
                    "title": "Updated",
                    "start_date": "2027-03-01",
                    "end_date": "2027-03-04",
                },
            ).status_code
            == 403
        )

    def test_archive_organization_trip(self, client, test_organization):
        """POST /api/orgs/<id>/trips/<trip_id>/archive archives the trip."""
        trip_id = self.create_trip(client, test_organization).get_json()["id"]
        response = client.post(f"/api/orgs/{test_organization}/trips/{trip_id}/archive")
        assert response.status_code == 200

    def test_archive_organization_trip_toggle(
        self, client, diff_client, test_organization
    ):
        """Organizer can archive and unarchive; non-organizer receives 403."""
        trip_id = self.create_trip(client, test_organization).get_json()["id"]

        archive_res = client.post(
            f"/api/orgs/{test_organization}/trips/{trip_id}/archive"
        )
        assert archive_res.status_code == 200
        assert archive_res.get_json()["is_archived"] is True

        unarchive_res = client.post(
            f"/api/orgs/{test_organization}/trips/{trip_id}/archive"
        )
        assert unarchive_res.status_code == 200
        assert unarchive_res.get_json()["is_archived"] is False

        non_organizer_res = diff_client.post(
            f"/api/orgs/{test_organization}/trips/{trip_id}/archive"
        )
        assert non_organizer_res.status_code == 403

    def test_delete_organization_trip_errors_and_success(
        self, client, test_organization
    ):
        """Returns errors for bad input or permissions, succeeds for valid input."""
        assert (
            client.delete(f"/api/orgs/{test_organization}/trips/999999").status_code
            == 404
        )

        archived_id = self.create_trip(client, test_organization).get_json()["id"]
        assert (
            client.post(
                f"/api/orgs/{test_organization}/trips/{archived_id}/archive"
            ).status_code
            == 200
        )
        assert (
            client.delete(
                f"/api/orgs/{test_organization}/trips/{archived_id}"
            ).status_code
            == 403
        )

        active_id = self.create_trip(client, test_organization).get_json()["id"]
        response = client.delete(f"/api/orgs/{test_organization}/trips/{active_id}")
        assert response.status_code == 200
        assert response.get_json()["success"] is True


class TestOrganizationTripAttendance:
    def make_trip(self, client, organization_id):
        """Helper method to create an official trip and return its ID."""
        res = client.post(
            f"/api/orgs/{organization_id}/trips",
            json={
                "title": "Official Trip",
                "start_date": "2027-02-01",
                "end_date": "2027-02-05",
            },
        )
        assert res.status_code == 201
        return res.get_json()["id"]

    def join_org(self, member_client, organization_id):
        """Helper method to make member_client a member of the organization."""
        res = member_client.post(f"/api/orgs/{organization_id}/join")
        assert res.status_code == 200

    def trip_data(self, c, organization_id, trip_id):
        """Helper method to read one trip from the organization trips list."""
        data = c.get(f"/api/orgs/{organization_id}/trips").get_json()
        return next(t for t in data["current"] if t["id"] == trip_id)

    def test_member_joins_and_appears_on_attendee_list(
        self, client, member_client, open_organization
    ):
        """A member who joins a trip appears on its attendee list with their role."""
        self.join_org(member_client, open_organization)
        trip_id = self.make_trip(client, open_organization)

        res = member_client.post(f"/api/orgs/{open_organization}/trips/{trip_id}/join")
        assert res.status_code == 201

        trip = self.trip_data(member_client, open_organization, trip_id)
        assert [a["username"] for a in trip["attendees"]] == ["s7_member"]
        assert trip["attendees"][0]["role"] == "member"
        assert trip["is_attending"] is True
        assert trip["is_host"] is False

    def test_organizers_and_members_see_the_same_attendees(
        self, client, member_client, open_organization
    ):
        """The owner sees who joined, and is not an attendee unless they joined."""
        self.join_org(member_client, open_organization)
        trip_id = self.make_trip(client, open_organization)
        member_client.post(f"/api/orgs/{open_organization}/trips/{trip_id}/join")

        trip = self.trip_data(client, open_organization, trip_id)
        assert [a["username"] for a in trip["attendees"]] == ["s7_member"]
        assert trip["is_attending"] is False
        assert trip["is_host"] is True

    def test_attendee_role_matches_organization_role(
        self, client, member_client, open_organization
    ):
        """An attendee who is an organizer is listed with the organizer role."""
        self.join_org(member_client, open_organization)
        member_id = member_client.get("/api/auth/me").get_json()["id"]
        trip_id = self.make_trip(client, open_organization)
        member_client.post(f"/api/orgs/{open_organization}/trips/{trip_id}/join")
        res = client.post(f"/api/orgs/{open_organization}/promote/{member_id}")
        assert res.status_code == 200

        trip = self.trip_data(client, open_organization, trip_id)
        assert trip["attendees"][0]["role"] == "organizer"

    def test_member_leaves_and_is_removed_from_attendee_list(
        self, client, member_client, open_organization
    ):
        """A member who leaves a trip no longer appears on its attendee list."""
        self.join_org(member_client, open_organization)
        trip_id = self.make_trip(client, open_organization)
        member_client.post(f"/api/orgs/{open_organization}/trips/{trip_id}/join")

        res = member_client.post(f"/api/orgs/{open_organization}/trips/{trip_id}/leave")
        assert res.status_code == 200

        trip = self.trip_data(client, open_organization, trip_id)
        assert trip["attendees"] == []
        assert (
            self.trip_data(member_client, open_organization, trip_id)["is_attending"]
            is False
        )

    def test_cannot_join_twice(self, client, member_client, open_organization):
        """Joining a trip twice returns 409."""
        self.join_org(member_client, open_organization)
        trip_id = self.make_trip(client, open_organization)
        endpoint = f"/api/orgs/{open_organization}/trips/{trip_id}/join"
        assert member_client.post(endpoint).status_code == 201
        assert member_client.post(endpoint).status_code == 409

    def test_cannot_leave_a_trip_you_did_not_join(
        self, client, member_client, open_organization
    ):
        """Leaving a trip you never joined returns 400."""
        self.join_org(member_client, open_organization)
        trip_id = self.make_trip(client, open_organization)
        res = member_client.post(f"/api/orgs/{open_organization}/trips/{trip_id}/leave")
        assert res.status_code == 400

    def test_host_cannot_join_own_trip(self, client, open_organization):
        """The organizer who created a trip is its host and cannot join it."""
        trip_id = self.make_trip(client, open_organization)
        res = client.post(f"/api/orgs/{open_organization}/trips/{trip_id}/join")
        assert res.status_code == 400

    def test_cannot_join_archived_trip(self, client, member_client, open_organization):
        """Archived trips cannot be joined."""
        self.join_org(member_client, open_organization)
        trip_id = self.make_trip(client, open_organization)
        client.post(f"/api/orgs/{open_organization}/trips/{trip_id}/archive")
        res = member_client.post(f"/api/orgs/{open_organization}/trips/{trip_id}/join")
        assert res.status_code == 403

    def test_non_member_denied(self, client, diff_client, open_organization):
        """A user outside the organization cannot join, leave or see attendees."""
        trip_id = self.make_trip(client, open_organization)
        base = f"/api/orgs/{open_organization}"
        assert diff_client.post(f"{base}/trips/{trip_id}/join").status_code == 403
        assert diff_client.post(f"{base}/trips/{trip_id}/leave").status_code == 403
        assert diff_client.get(f"{base}/trips").status_code == 403

    def test_logged_out(self, client, logged_out_client, open_organization):
        """Joining and leaving return 401 if the user is not logged in."""
        trip_id = self.make_trip(client, open_organization)
        base = f"/api/orgs/{open_organization}/trips/{trip_id}"
        assert logged_out_client.post(f"{base}/join").status_code == 401
        assert logged_out_client.post(f"{base}/leave").status_code == 401

    def test_trip_not_found(self, client, member_client, open_organization):
        """Joining or leaving an unknown trip returns 404."""
        self.join_org(member_client, open_organization)
        base = f"/api/orgs/{open_organization}/trips/999999"
        assert member_client.post(f"{base}/join").status_code == 404
        assert member_client.post(f"{base}/leave").status_code == 404

    def test_trip_of_another_organization_not_found(
        self, client, member_client, open_organization
    ):
        """A trip cannot be joined through a different organization."""
        self.join_org(member_client, open_organization)
        other_org = client.post(
            "/api/orgs",
            json={
                "title": "Other Org",
                "about": "A second organization.",
                "is_public": True,
                "member_limit": 2,
                "request_to_join": False,
            },
        ).get_json()["id"]
        other_trip = self.make_trip(client, other_org)
        res = member_client.post(
            f"/api/orgs/{open_organization}/trips/{other_trip}/join"
        )
        assert res.status_code == 404

    def test_leaving_organization_removes_attendance(
        self, client, member_client, open_organization
    ):
        """A member who leaves the organization is removed from its trips."""
        self.join_org(member_client, open_organization)
        trip_id = self.make_trip(client, open_organization)
        member_client.post(f"/api/orgs/{open_organization}/trips/{trip_id}/join")

        assert (
            member_client.post(f"/api/orgs/{open_organization}/leave").status_code
            == 200
        )
        self.join_org(member_client, open_organization)

        trip = self.trip_data(client, open_organization, trip_id)
        assert trip["attendees"] == []

    def test_removing_member_removes_attendance(
        self, client, member_client, open_organization
    ):
        """A member removed by an organizer is removed from the organization's trips."""
        self.join_org(member_client, open_organization)
        member_id = member_client.get("/api/auth/me").get_json()["id"]
        trip_id = self.make_trip(client, open_organization)
        member_client.post(f"/api/orgs/{open_organization}/trips/{trip_id}/join")

        res = client.post(f"/api/orgs/{open_organization}/remove/{member_id}")
        assert res.status_code == 200

        trip = self.trip_data(client, open_organization, trip_id)
        assert trip["attendees"] == []


class TestOrganizationTripAccess:
    def make_trip(self, client, organization_id):
        """Helper method to create an official trip and return its ID."""
        res = client.post(
            f"/api/orgs/{organization_id}/trips",
            json={
                "title": "Official Trip",
                "start_date": "2027-02-01",
                "end_date": "2027-02-05",
            },
        )
        assert res.status_code == 201
        return res.get_json()["id"]

    def join_org(self, member_client, organization_id):
        """Helper method to make member_client a member of the organization."""
        res = member_client.post(f"/api/orgs/{organization_id}/join")
        assert res.status_code == 200
        return member_client.get("/api/auth/me").get_json()["id"]

    def set_restricted(self, client, organization_id, trip_id, value=True):
        """Helper method to turn trip restriction on or off."""
        return client.put(
            f"/api/orgs/{organization_id}/trips/{trip_id}/access",
            json={"is_restricted": value},
        )

    def trip_ids(self, c, organization_id):
        """Helper method to list the trip ids this user sees for the organization."""
        data = c.get(f"/api/orgs/{organization_id}/trips").get_json()
        return [t["id"] for t in data["current"]]

    def test_trips_are_open_to_members_by_default(
        self, client, member_client, open_organization
    ):
        """A new trip is not restricted, so every member can see it."""
        self.join_org(member_client, open_organization)
        trip_id = self.make_trip(client, open_organization)
        assert self.trip_ids(member_client, open_organization) == [trip_id]
        assert member_client.get(f"/api/trips/{trip_id}").status_code == 200

    def test_restricted_trip_is_hidden_from_member_without_access(
        self, client, member_client, open_organization
    ):
        """A member without access cannot list, open, or join a restricted trip."""
        self.join_org(member_client, open_organization)
        trip_id = self.make_trip(client, open_organization)
        assert (
            self.set_restricted(client, open_organization, trip_id).status_code == 200
        )

        assert self.trip_ids(member_client, open_organization) == []
        assert member_client.get(f"/api/trips/{trip_id}").status_code == 403
        assert member_client.get(f"/api/trips/{trip_id}/expenses").status_code == 403
        res = member_client.post(f"/api/orgs/{open_organization}/trips/{trip_id}/join")
        assert res.status_code == 403

    def test_organizers_always_see_restricted_trip(self, client, open_organization):
        """The owner can still see and open a restricted trip."""
        trip_id = self.make_trip(client, open_organization)
        self.set_restricted(client, open_organization, trip_id)
        assert self.trip_ids(client, open_organization) == [trip_id]
        assert client.get(f"/api/trips/{trip_id}").status_code == 200

    def test_grant_access_lets_member_open_trip(
        self, client, member_client, open_organization
    ):
        """Granting access lets the member list, open, and join the trip."""
        member_id = self.join_org(member_client, open_organization)
        trip_id = self.make_trip(client, open_organization)
        self.set_restricted(client, open_organization, trip_id)

        res = client.post(
            f"/api/orgs/{open_organization}/trips/{trip_id}/access/{member_id}"
        )
        assert res.status_code == 200

        assert self.trip_ids(member_client, open_organization) == [trip_id]
        assert member_client.get(f"/api/trips/{trip_id}").status_code == 200
        res = member_client.post(f"/api/orgs/{open_organization}/trips/{trip_id}/join")
        assert res.status_code == 201

    def test_revoke_access_removes_member_and_attendance(
        self, client, member_client, open_organization
    ):
        """Revoking access hides the trip and takes the member off its attendees."""
        member_id = self.join_org(member_client, open_organization)
        trip_id = self.make_trip(client, open_organization)
        self.set_restricted(client, open_organization, trip_id)
        client.post(f"/api/orgs/{open_organization}/trips/{trip_id}/access/{member_id}")
        member_client.post(f"/api/orgs/{open_organization}/trips/{trip_id}/join")

        res = client.delete(
            f"/api/orgs/{open_organization}/trips/{trip_id}/access/{member_id}"
        )
        assert res.status_code == 200

        assert member_client.get(f"/api/trips/{trip_id}").status_code == 403
        data = client.get(f"/api/orgs/{open_organization}/trips").get_json()
        assert data["current"][0]["attendees"] == []

    def test_restricting_keeps_current_attendees(
        self, client, member_client, open_organization
    ):
        """Members who already joined keep access when the trip becomes restricted."""
        self.join_org(member_client, open_organization)
        trip_id = self.make_trip(client, open_organization)
        member_client.post(f"/api/orgs/{open_organization}/trips/{trip_id}/join")

        self.set_restricted(client, open_organization, trip_id)

        assert self.trip_ids(member_client, open_organization) == [trip_id]
        assert member_client.get(f"/api/trips/{trip_id}").status_code == 200

    def test_unrestricting_opens_trip_to_everyone(
        self, client, member_client, open_organization
    ):
        """Turning restriction off makes the trip visible to all members again."""
        self.join_org(member_client, open_organization)
        trip_id = self.make_trip(client, open_organization)
        self.set_restricted(client, open_organization, trip_id)
        self.set_restricted(client, open_organization, trip_id, False)
        assert self.trip_ids(member_client, open_organization) == [trip_id]

    def test_get_access_lists_members(self, client, member_client, open_organization):
        """GET access lists every member and whether they can open the trip."""
        member_id = self.join_org(member_client, open_organization)
        trip_id = self.make_trip(client, open_organization)
        self.set_restricted(client, open_organization, trip_id)

        data = client.get(
            f"/api/orgs/{open_organization}/trips/{trip_id}/access"
        ).get_json()
        assert data["is_restricted"] is True
        by_id = {m["id"]: m for m in data["members"]}
        assert by_id[member_id]["has_access"] is False
        assert [m["has_access"] for m in data["members"] if m["role"] == "owner"] == [
            True
        ]

    def test_member_cannot_manage_access(
        self, client, member_client, open_organization
    ):
        """Regular members cannot read or change trip access."""
        member_id = self.join_org(member_client, open_organization)
        trip_id = self.make_trip(client, open_organization)
        base = f"/api/orgs/{open_organization}/trips/{trip_id}/access"
        assert member_client.get(base).status_code == 403
        assert member_client.put(base, json={"is_restricted": True}).status_code == 403
        assert member_client.post(f"{base}/{member_id}").status_code == 403
        assert member_client.delete(f"{base}/{member_id}").status_code == 403

    def test_cannot_change_access_of_organizers(self, client, open_organization):
        """Owners and organizers always have access, so changing it returns 400."""
        trip_id = self.make_trip(client, open_organization)
        owner_id = client.get("/api/auth/me").get_json()["id"]
        base = f"/api/orgs/{open_organization}/trips/{trip_id}/access"
        assert client.post(f"{base}/{owner_id}").status_code == 400
        assert client.delete(f"{base}/{owner_id}").status_code == 400

    def test_grant_requires_organization_member(self, client, open_organization):
        """Granting access to someone outside the organization returns 400."""
        trip_id = self.make_trip(client, open_organization)
        res = client.post(
            f"/api/orgs/{open_organization}/trips/{trip_id}/access/999999"
        )
        assert res.status_code == 400

    def test_set_restricted_validates_body(self, client, open_organization):
        """is_restricted must be a boolean."""
        trip_id = self.make_trip(client, open_organization)
        res = client.put(
            f"/api/orgs/{open_organization}/trips/{trip_id}/access",
            json={"is_restricted": "yes"},
        )
        assert res.status_code == 400

    def test_access_unknown_trip_returns_404(self, client, open_organization):
        """Unknown trips return 404."""
        res = client.get(f"/api/orgs/{open_organization}/trips/999999/access")
        assert res.status_code == 404

    def test_removed_member_loses_granted_access(
        self, client, member_client, open_organization
    ):
        """A member who leaves the organization is not kept on the access list."""
        member_id = self.join_org(member_client, open_organization)
        trip_id = self.make_trip(client, open_organization)
        self.set_restricted(client, open_organization, trip_id)
        client.post(f"/api/orgs/{open_organization}/trips/{trip_id}/access/{member_id}")

        member_client.post(f"/api/orgs/{open_organization}/leave")
        self.join_org(member_client, open_organization)

        assert self.trip_ids(member_client, open_organization) == []


class TestOrganizationType:
    def test_create_with_type_family(self, client):
        """POST /api/orgs with type Family returns 201 and echoes the type."""
        res = client.post(
            "/api/orgs",
            json={
                "title": "Family Org",
                "about": "A family org.",
                "org_type": "Family",
                "is_public": True,
                "member_limit": 20,
                "request_to_join": False,
            },
        )
        assert res.status_code == 201
        assert res.get_json()["org_type"] == "Family"

    def test_create_with_type_travel_agency(self, client):
        """POST /api/orgs with type Travel agency returns 201."""
        res = client.post(
            "/api/orgs",
            json={
                "title": "Travel Org",
                "about": "A travel org.",
                "is_public": True,
                "member_limit": 20,
                "request_to_join": False,
                "org_type": "Travel agency",
            },
        )
        assert res.status_code == 201
        assert res.get_json()["org_type"] == "Travel agency"

    def test_create_with_type_school(self, client):
        """POST /api/orgs with type School returns 201."""
        res = client.post(
            "/api/orgs",
            json={
                "title": "School Org",
                "about": "A school org.",
                "org_type": "School",
                "is_public": True,
                "member_limit": 20,
                "request_to_join": False,
            },
        )
        assert res.status_code == 201
        assert res.get_json()["org_type"] == "School"

    def test_create_with_type_club(self, client):
        """POST /api/orgs with type Club returns 201."""
        res = client.post(
            "/api/orgs",
            json={
                "title": "Club Org",
                "about": "A club org.",
                "org_type": "Club",
                "is_public": True,
                "member_limit": 20,
                "request_to_join": False,
            },
        )
        assert res.status_code == 201
        assert res.get_json()["org_type"] == "Club"

    def test_create_without_type_defaults_null(self, client):
        """POST /api/orgs without org_type returns null org_type."""
        res = client.post(
            "/api/orgs",
            json={
                "title": "Untyped Org",
                "about": "No type provided.",
                "is_public": True,
                "member_limit": 20,
                "request_to_join": False,
            },
        )
        assert res.status_code == 201
        assert res.get_json()["org_type"] is None

    def test_create_with_invalid_type_returns_400(self, client):
        """POST /api/orgs with an invalid type returns 400."""
        res = client.post(
            "/api/orgs",
            json={
                "title": "Bad Type Org",
                "about": "Invalid type.",
                "org_type": "Corporation",
                "is_public": True,
                "member_limit": 20,
                "request_to_join": False,
            },
        )
        assert res.status_code == 400
        assert "Invalid org_type" in res.get_json()["error"]

    def test_get_returns_org_type(self, client, test_organization):
        """GET /api/orgs/<id> includes org_type in the response."""
        res = client.get(f"/api/orgs/{test_organization}")
        assert res.status_code == 200
        assert "org_type" in res.get_json()

    def test_update_type(self, client, test_organization):
        """POST /api/orgs/<id> can change org_type and it is returned."""
        res = client.post(
            f"/api/orgs/{test_organization}",
            json={
                "title": "Story7 Test Organization",
                "about": "This is a test organization for Story7.",
                "org_type": "Club",
                "is_public": True,
                "member_limit": 20,
                "request_to_join": False,
            },
        )
        assert res.status_code == 200
        assert res.get_json()["org_type"] == "Club"

    def test_update_type_persists_to_db(self, app, client, test_organization):
        """After PATCH, the org_type value is present in the database row."""
        client.post(
            f"/api/orgs/{test_organization}",
            json={
                "title": "Story7 Test Organization",
                "about": "This is a test organization for Story7.",
                "is_public": True,
                "member_limit": 20,
                "request_to_join": False,
                "org_type": "School",
            },
        )
        with app.app_context():
            org = _db.session.get(Organization, test_organization)
            assert org.org_type == "School"

    def test_update_with_invalid_type_returns_400(self, client, test_organization):
        """POST /api/orgs/<id> with an invalid type returns 400."""
        res = client.post(
            f"/api/orgs/{test_organization}",
            json={
                "title": "Story7 Test Organization",
                "about": "This is a test organization for Story7.",
                "org_type": "NotAType",
                "is_public": True,
                "member_limit": 20,
                "request_to_join": False,
            },
        )
        assert res.status_code == 400
        assert "Invalid org_type" in res.get_json()["error"]

    def test_update_type_to_null_clears_type(self, app, client, test_organization):
        """Sending org_type: null on update clears the stored type."""
        client.post(
            f"/api/orgs/{test_organization}",
            json={
                "title": "Story7 Test Organization",
                "about": "This is a test organization for Story7.",
                "is_public": True,
                "member_limit": 20,
                "request_to_join": False,
                "org_type": "Family",
            },
        )
        client.post(
            f"/api/orgs/{test_organization}",
            json={
                "title": "Story7 Test Organization",
                "about": "This is a test organization for Story7.",
                "org_type": None,
                "is_public": True,
                "member_limit": 20,
                "request_to_join": False,
            },
        )
        with app.app_context():
            org = _db.session.get(Organization, test_organization)
            assert org.org_type is None

    def test_existing_org_without_type_returns_null(self, client, test_organization):
        """An existing org created without a type returns null org_type on GET."""
        res = client.get(f"/api/orgs/{test_organization}")
        assert res.status_code == 200
        assert res.get_json()["org_type"] is None

    def test_update_type_owner_only(self, diff_client, test_organization):
        """Non-owner cannot update org type — returns 403."""
        res = diff_client.post(
            f"/api/orgs/{test_organization}",
            json={
                "title": "Story7 Test Organization",
                "about": "This is a test organization for Story7.",
                "org_type": "Family",
                "is_public": True,
                "member_limit": 20,
                "request_to_join": False,
            },
        )
        assert res.status_code == 403
        assert res.get_json()["error"] == "Only the owner has permission"


class TestToggleArchiveOrganization:
    def test_toggle_archive_organization_success(self, client, test_organization):
        """POST /api/organizations/<id>/archive toggles the archived status."""
        res = client.post(f"/api/orgs/{test_organization}/archive")
        assert res.status_code == 200
        data = res.get_json()
        assert data["success"] is True

    def test_toggle_archive_organization_logged_out(
        self, logged_out_client, test_organization
    ):
        """POST /api/organizations/<id>/archive returns 401 if user is not logged in."""
        res = logged_out_client.post(f"/api/orgs/{test_organization}/archive")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_toggle_archive_organization_not_owner(
        self, diff_client, test_organization
    ):
        """POST returns 403 if user is not the owner of the organization."""
        res = diff_client.post(f"/api/orgs/{test_organization}/archive")
        assert res.status_code == 403
        assert res.get_json()["error"] == "Only the owner has permission"

    def test_toggle_archive_organization_not_found(self, client):
        """POST returns 404 if the organization ID does not exist."""
        res = client.post("/api/orgs/999999/archive")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Organization not found"
