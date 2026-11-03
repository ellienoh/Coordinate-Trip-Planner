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
