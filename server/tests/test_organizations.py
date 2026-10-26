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
            },
        )
        assert res.status_code == 201
        data = res.get_json()
        assert data["title"] == "Test Organization"
        assert data["about"] == "This is a test organization."

    def test_create_organization_logged_out(self, logged_out_client):
        """POST /api/organizations returns 401 if user is not logged in."""
        res = logged_out_client.post(
            "/api/orgs",
            json={
                "title": "Test Organization",
                "about": "This is a test organization.",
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
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "About section cannot be empty"


class TestListMyOrganizations:
    def test_list_my_organizations_success(self, client, test_organization):
        """GET  returns a list of organizations for the logged-in user."""
        res = client.get("/api/orgs")
        assert res.status_code == 200
        data = res.get_json()
        assert isinstance(data, dict)
        assert "active" in data
        assert "archived" in data
        assert any(org["id"] == test_organization for org in data["active"])

    def test_list_my_organizations_logged_out(self, logged_out_client):
        """GET /api/organizations returns 401 if user is not logged in."""
        res = logged_out_client.get("/api/orgs")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_list_my_organizations_no_organizations(self, client):
        """GET  returns an empty list if the user has no organizations."""
        res = client.get("/api/orgs")
        assert res.status_code == 200
        data = res.get_json()
        assert data == {"active": [], "archived": []}


class TestGetOrganization:
    def test_get_organization_success_owner(
        self, client, member_client, test_organization
    ):
        """GET /api/organizations/<id> returns the organization details."""
        member_client.post(f"/api/orgs/{test_organization}/join")

        res = client.get(f"/api/orgs/{test_organization}")
        assert res.status_code == 200
        data = res.get_json()
        assert data["id"] == test_organization
        assert data["title"] == "Story7 Test Organization"
        assert data["about"] == "This is a test organization for Story7."
        assert data["owner"]["username"] == "s7_owner"
        assert data["organizers"] == []
        assert [m["username"] for m in data["members"]] == ["s7_member"]

    def test_get_organization_success_member(self, member_client, test_organization):
        """GET /api/organizations/<id> returns the organization details for a member."""
        member_client.post(f"/api/orgs/{test_organization}/join")
        res = member_client.get(f"/api/orgs/{test_organization}")
        assert res.status_code == 200
        data = res.get_json()
        assert data["id"] == test_organization
        assert data["title"] == "Story7 Test Organization"
        assert data["about"] == "This is a test organization for Story7."
        assert data["owner"]["username"] == "s7_owner"
        assert data["organizers"] == []
        assert [m["username"] for m in data["members"]] == ["s7_member"]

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
            },
        )
        assert res.status_code == 200
        data = res.get_json()
        assert data["title"] == "Updated Test Organization"
        assert data["about"] == "This is an updated test organization."

    def test_update_organization_logged_out(self, logged_out_client, test_organization):
        """POST /api/organizations/<id> returns 401 if user is not logged in."""
        res = logged_out_client.post(
            f"/api/orgs/{test_organization}",
            json={
                "title": "Updated Test Organization",
                "about": "This is an updated test organization.",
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
            },
        )
        assert res.status_code == 404

    def test_update_organization_missing_title(self, client, test_organization):
        """POST /api/organizations/<id> returns 400 if title is missing."""
        res = client.post(
            f"/api/orgs/{test_organization}",
            json={
                "about": "This is an updated test organization.",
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
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "About section cannot be empty"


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
            },
        )
        assert res.status_code == 201
        assert res.get_json()["org_type"] == "School"

    def test_create_with_type_club(self, client):
        """POST /api/orgs with type Club returns 201."""
        res = client.post(
            "/api/orgs",
            json={"title": "Club Org", "about": "A club org.", "org_type": "Club"},
        )
        assert res.status_code == 201
        assert res.get_json()["org_type"] == "Club"

    def test_create_without_type_defaults_null(self, client):
        """POST /api/orgs without org_type returns null org_type."""
        res = client.post(
            "/api/orgs",
            json={"title": "Untyped Org", "about": "No type provided."},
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
                "org_type": "Family",
            },
        )
        client.post(
            f"/api/orgs/{test_organization}",
            json={
                "title": "Story7 Test Organization",
                "about": "This is a test organization for Story7.",
                "org_type": None,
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


class TestJoinOrganization:
    def test_join_organization_success(self, member_client, test_organization):
        """POST /api/organizations/<id>/join allows a user to join an organization."""
        res = member_client.post(f"/api/orgs/{test_organization}/join")
        assert res.status_code == 200
        data = res.get_json()
        assert data["success"] is True
        assert (
            member_client.get(f"/api/orgs/{test_organization}").get_json()["id"]
            == test_organization
        )

    def test_join_organization_logged_out(self, logged_out_client, test_organization):
        """POST /api/organizations/<id>/join returns 401 if user is not logged in."""
        res = logged_out_client.post(f"/api/orgs/{test_organization}/join")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_join_organization_not_found(self, member_client):
        """POST returns 404 if the organization ID does not exist."""
        res = member_client.post("/api/orgs/999999/join")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Organization not found"

    def test_join_organization_invalid_org_id(self, member_client):
        """POST returns 404 if the organization ID is invalid."""
        res = member_client.post("/api/orgs/invalid/join")
        assert res.status_code == 404

    def test_join_organization_owner_cannot_join(self, client, test_organization):
        """POST returns 400 if the owner tries to join their own organization."""
        res = client.post(f"/api/orgs/{test_organization}/join")
        assert res.status_code == 400
        assert res.get_json()["error"] == "Owner cannot join their own organization"

    def test_join_organization_already_member(self, member_client, test_organization):
        """POST returns 400 if the user is already a member of the organization."""
        # First join attempt should succeed
        res1 = member_client.post(f"/api/orgs/{test_organization}/join")
        assert res1.status_code == 200

        # Second join attempt should fail
        res2 = member_client.post(f"/api/orgs/{test_organization}/join")
        assert res2.status_code == 400
        assert (
            res2.get_json()["error"] == "User is already a member of this organization"
        )


class TestLeaveOrganization:
    def test_leave_organization_success(self, member_client, test_organization):
        """POST /api/organizations/<id>/leave allows a user to leave an organization."""
        # First join the organization
        join_res = member_client.post(f"/api/orgs/{test_organization}/join")
        assert join_res.status_code == 200

        # Now leave the organization
        leave_res = member_client.post(f"/api/orgs/{test_organization}/leave")
        assert leave_res.status_code == 200
        data = leave_res.get_json()
        assert data["success"] is True
        assert member_client.get(f"/api/orgs/{test_organization}").status_code == 403

    def test_leave_organization_logged_out(self, logged_out_client, test_organization):
        """POST /api/organizations/<id>/leave returns 401 if user is not logged in."""
        res = logged_out_client.post(f"/api/orgs/{test_organization}/leave")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_leave_organization_not_found(self, member_client):
        """POST returns 404 if the organization ID does not exist."""
        res = member_client.post("/api/orgs/999999/leave")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Organization not found"

    def test_leave_organization_invalid_org_id(self, member_client):
        """POST returns 404 if the organization ID is invalid."""
        res = member_client.post("/api/orgs/invalid/leave")
        assert res.status_code == 404

    def test_leave_organization_not_a_member(self, member_client, test_organization):
        """POST returns 403 if the user is not a member of the organization."""
        res = member_client.post(f"/api/orgs/{test_organization}/leave")
        assert res.status_code == 403
        assert res.get_json()["error"] == "Only members have permission"


class TestPromoteToOrganizer:
    def test_promote_to_organizer_success(
        self, client, member_client, test_organization
    ):
        """POST /api/organizations/<id>/promote promotes a member to organizer."""
        join_res = member_client.post(f"/api/orgs/{test_organization}/join")
        assert join_res.status_code == 200

        promote_res = client.post(
            f"/api/orgs/{test_organization}/promote/{member_client.get('/api/auth/me').get_json()['id']}"
        )
        assert promote_res.status_code == 200
        data = promote_res.get_json()
        assert data["success"] is True

    def test_promote_to_organizer_logged_out(
        self, logged_out_client, test_organization
    ):
        """POST /api/organizations/<id>/promote returns 401 if user is not logged in."""
        res = logged_out_client.post(f"/api/orgs/{test_organization}/promote/1")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_promote_to_organizer_not_owner(self, member_client, test_organization):
        """POST returns 403 if user is not the owner of the organization."""
        join_res = member_client.post(f"/api/orgs/{test_organization}/join")
        assert join_res.status_code == 200

        promote_res = member_client.post(
            f"/api/orgs/{test_organization}/promote/{member_client.get('/api/profile').get_json()['id']}"
        )
        assert promote_res.status_code == 403
        assert promote_res.get_json()["error"] == "Only the owner has permission"

    def test_promote_to_organizer_not_a_member(self, client, test_organization):
        """POST returns 400 if the user to be promoted is not a member."""
        res = client.post(f"/api/orgs/{test_organization}/promote/999999")
        assert res.status_code == 400
        assert res.get_json()["error"] == "User is not a member of this organization"


class TestDemoteToMember:
    def test_demote_to_member_success(self, client, member_client, test_organization):
        """POST /api/organizations/<id>/demote demotes an organizer to member."""
        join_res = member_client.post(f"/api/orgs/{test_organization}/join")
        assert join_res.status_code == 200

        promote_res = client.post(
            f"/api/orgs/{test_organization}/promote/{member_client.get('/api/auth/me').get_json()['id']}"
        )
        assert promote_res.status_code == 200

        demote_res = client.post(
            f"/api/orgs/{test_organization}/demote/{member_client.get('/api/auth/me').get_json()['id']}"
        )
        assert demote_res.status_code == 200
        data = demote_res.get_json()
        assert data["success"] is True

    def test_demote_to_member_logged_out(self, logged_out_client, test_organization):
        """POST /api/organizations/<id>/demote returns 401 if user is not logged in."""
        res = logged_out_client.post(f"/api/orgs/{test_organization}/demote/1")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_demote_to_member_not_owner(self, member_client, test_organization):
        """POST returns 403 if user is not the owner of the organization."""
        join_res = member_client.post(f"/api/orgs/{test_organization}/join")
        assert join_res.status_code == 200

        promote_res = member_client.post(
            f"/api/orgs/{test_organization}/promote/{member_client.get('/api/profile').get_json()['id']}"
        )
        assert promote_res.status_code == 403

        demote_res = member_client.post(
            f"/api/orgs/{test_organization}/demote/{member_client.get('/api/profile').get_json()['id']}"
        )
        assert demote_res.status_code == 403
        assert demote_res.get_json()["error"] == "Only the owner has permission"

    def test_demote_to_member_not_a_member(self, client, test_organization):
        """POST returns 400 if the user to be demoted is not a member."""
        res = client.post(f"/api/orgs/{test_organization}/demote/999999")
        assert res.status_code == 400
        assert res.get_json()["error"] == "User is not a member of this organization"


class TestTransferOwnership:
    def test_transfer_ownership_success(self, client, member_client, test_organization):
        """POST /api/organizations/<id>/transfer transfers ownership to a member."""
        join_res = member_client.post(f"/api/orgs/{test_organization}/join")
        assert join_res.status_code == 200

        transfer_res = client.post(
            f"/api/orgs/{test_organization}/transfer/{member_client.get('/api/profile').get_json()['id']}"
        )
        assert transfer_res.status_code == 200
        data = transfer_res.get_json()
        assert data["success"] is True

    def test_transfer_ownership_logged_out(self, logged_out_client, test_organization):
        """POST returns 401 if user is not logged in."""
        res = logged_out_client.post(f"/api/orgs/{test_organization}/transfer/1")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_transfer_ownership_not_owner(self, member_client, test_organization):
        """POST returns 403 if user is not the owner of the organization."""
        join_res = member_client.post(f"/api/orgs/{test_organization}/join")
        assert join_res.status_code == 200

        transfer_res = member_client.post(
            f"/api/orgs/{test_organization}/transfer/{member_client.get('/api/profile').get_json()['id']}"
        )
        assert transfer_res.status_code == 403
        assert transfer_res.get_json()["error"] == "Only the owner has permission"

    def test_transfer_ownership_not_a_member(self, client, test_organization):
        """POST returns 400 if the user to be transferred to is not a member."""
        res = client.post(f"/api/orgs/{test_organization}/transfer/999999")
        assert res.status_code == 400
        assert res.get_json()["error"] == "User is not a member of this organization"

    def test_transfer_ownership_to_self(self, client, test_organization):
        """POST returns 400 if the user tries to transfer ownership to themselves."""
        res = client.post(
            f"/api/orgs/{test_organization}/transfer/{client.get('/api/profile').get_json()['id']}"
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "User is already the owner"
