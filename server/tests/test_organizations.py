"""Tests for the organization-related endpoints."""


class TestCreateOrganization:
    """Tests for the POST /api/organizations endpoint."""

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
        assert res.get_json()["error"] == "Authentication required."

    def test_create_organization_missing_title(self, client):
        """POST /api/organizations returns 400 if title is missing."""
        res = client.post(
            "/api/orgs",
            json={
                "about": "This is a test organization.",
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "Title cannot be empty."

    def test_create_organization_missing_about(self, client):
        """POST /api/organizations returns 400 if about is missing."""
        res = client.post(
            "/api/orgs",
            json={
                "title": "Test Organization",
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "About section cannot be empty."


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
        assert res.get_json()["error"] == "Authentication required."

    def test_list_my_organizations_no_organizations(self, client):
        """GET  returns an empty list if the user has no organizations."""
        res = client.get("/api/orgs")
        assert res.status_code == 200
        data = res.get_json()
        assert data == {"active": [], "archived": []}


class TestGetOrganization:
    def test_get_organization_success(self, client, test_organization):
        """GET /api/organizations/<id> returns the organization details."""
        res = client.get(f"/api/orgs/{test_organization}")
        assert res.status_code == 200
        data = res.get_json()
        assert data["id"] == test_organization
        assert data["title"] == "Story7 Test Organization"
        assert data["about"] == "This is a test organization for Story7."

    def test_get_organization_logged_out(self, logged_out_client, test_organization):
        """GET /api/organizations/<id> returns 401 if user is not logged in."""
        res = logged_out_client.get(f"/api/orgs/{test_organization}")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required."

    # TODO: Change when members are included in the organization model.
    # Currently, only the owner can view the organization.
    def test_get_organization_not_owner(self, diff_client, test_organization):
        """GET returns 403 if user is not the owner of the organization."""
        res = diff_client.get(f"/api/orgs/{test_organization}")
        assert res.status_code == 403
        assert res.get_json()["error"] == "Permission denied."

    def test_get_organization_invalid_id(self, client):
        """GET /api/organizations/<id> returns 404 if the organization ID is invalid."""
        res = client.get("/api/orgs/invalid")
        assert res.status_code == 404

    def test_get_organization_missing_id(self, client):
        """GET /api/organizations/<id> returns 404 if the organization ID is missing."""
        res = client.get("/api/orgs/")
        assert res.status_code == 404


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
        assert res.get_json()["error"] == "Authentication required."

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
        assert res.get_json()["error"] == "Permission denied."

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
        assert res.get_json()["error"] == "Organization not found."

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
        assert res.get_json()["error"] == "Title cannot be empty."

    def test_update_organization_missing_about(self, client, test_organization):
        """POST /api/organizations/<id> returns 400 if about is missing."""
        res = client.post(
            f"/api/orgs/{test_organization}",
            json={
                "title": "Updated Test Organization",
            },
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "About section cannot be empty."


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
        assert res.get_json()["error"] == "Authentication required."

    def test_toggle_archive_organization_not_owner(
        self, diff_client, test_organization
    ):
        """POST returns 403 if user is not the owner of the organization."""
        res = diff_client.post(f"/api/orgs/{test_organization}/archive")
        assert res.status_code == 403
        assert res.get_json()["error"] == "Permission denied."

    def test_toggle_archive_organization_not_found(self, client):
        """POST returns 404 if the organization ID does not exist."""
        res = client.post("/api/orgs/999999/archive")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Organization not found."
