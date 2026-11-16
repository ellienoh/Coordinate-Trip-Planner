"""Tests for joining organizations."""


class TestRequestToJoinOrganization:
    def test_request_to_join_organization_success(self, diff_client, test_organization):
        """POST allows a user to request to join an organization."""
        res = diff_client.post(f"/api/orgs/{test_organization}/request_to_join")
        assert res.status_code == 200
        data = res.get_json()
        assert data["success"] is True

    def test_request_to_join_organization_logged_out(
        self, logged_out_client, test_organization
    ):
        """POST returns 401 if user is not logged in."""
        res = logged_out_client.post(f"/api/orgs/{test_organization}/request_to_join")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_request_to_join_organization_not_found(self, diff_client):
        """POST returns 404 if the organization ID does not exist."""
        res = diff_client.post("/api/orgs/999999/request_to_join")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Organization not found"

    def test_request_to_join_organization_invalid_org_id(self, diff_client):
        """POST returns 404 if the organization ID is invalid."""
        res = diff_client.post("/api/orgs/invalid/request_to_join")
        assert res.status_code == 404

    def test_request_to_join_organization_already_requested(
        self, diff_client, test_organization
    ):
        """POST returns 400 if the user has already sent a join request."""
        # First request attempt should succeed
        res1 = diff_client.post(f"/api/orgs/{test_organization}/request_to_join")
        assert res1.status_code == 200

        # Second request attempt should fail
        res2 = diff_client.post(f"/api/orgs/{test_organization}/request_to_join")
        assert res2.status_code == 400
        assert (
            res2.get_json()["error"]
            == "User has already requested to join this organization"
        )

    def test_request_to_join_organization_already_member(
        self, client, member_client, test_organization
    ):
        """POST returns 400 if the user is already a member of the organization."""
        res1 = member_client.post(f"/api/orgs/{test_organization}/request_to_join")
        assert res1.status_code == 200
        user_id = member_client.get("/api/auth/me").get_json()["id"]
        res2 = client.post(f"/api/orgs/{test_organization}/accept_request/{user_id}")
        assert res2.status_code == 200
        res3 = member_client.post(f"/api/orgs/{test_organization}/request_to_join")
        assert res3.status_code == 400
        assert (
            res3.get_json()["error"] == "User is already a member of this organization"
        )

    def test_request_to_join_organization_private(self, client, member_client):
        """POST returns 403 if the organization is private."""
        res = client.post(
            "/api/orgs",
            json={
                "title": "Private",
                "about": "About",
                "is_public": False,
                "request_to_join": True,
                "member_limit": 3,
            },
        )
        org_id = res.get_json()["id"]
        res = member_client.post(f"/api/orgs/{org_id}/request_to_join")
        assert res.status_code == 403
        assert (
            res.get_json()["error"] == "This organization does not accept join requests"
        )

    def test_request_to_join_organization_no_approval_needed(
        self, member_client, open_organization
    ):
        """POST returns 403 if the organization lets people join without approval."""
        res = member_client.post(f"/api/orgs/{open_organization}/request_to_join")
        assert res.status_code == 403
        assert (
            res.get_json()["error"] == "This organization does not accept join requests"
        )

    def test_request_to_join_organization_owner_cannot_request(
        self, client, test_organization
    ):
        """POST returns 400 if owner tries to request to join their own organization."""
        res = client.post(f"/api/orgs/{test_organization}/request_to_join")
        assert res.status_code == 400
        assert (
            res.get_json()["error"]
            == "Owner cannot request to join their own organization"
        )


class TestCancelRequestToJoinOrganization:
    def test_cancel_request_to_join_organization_success(
        self, diff_client, test_organization
    ):
        """POST allows a user to cancel their request to join an organization."""
        diff_client.post(f"/api/orgs/{test_organization}/request_to_join")
        res = diff_client.post(f"/api/orgs/{test_organization}/cancel_request")
        assert res.status_code == 200
        data = res.get_json()
        assert data["success"] is True

    def test_cancel_request_to_join_organization_logged_out(
        self, logged_out_client, test_organization
    ):
        """POST returns 401 if user is not logged in."""
        res = logged_out_client.post(f"/api/orgs/{test_organization}/cancel_request")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_cancel_request_to_join_organization_not_found(self, diff_client):
        """POST returns 404 if the organization ID does not exist."""
        res = diff_client.post("/api/orgs/999999/cancel_request")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Organization not found"

    def test_cancel_request_to_join_organization_invalid_org_id(self, diff_client):
        """POST returns 404 if the organization ID is invalid."""
        res = diff_client.post("/api/orgs/invalid/cancel_request")
        assert res.status_code == 404

    def test_cancel_request_to_join_organization_no_request(
        self, diff_client, test_organization
    ):
        """POST returns 400 if the user has not sent a join request."""
        res = diff_client.post(f"/api/orgs/{test_organization}/cancel_request")
        assert res.status_code == 400
        assert (
            res.get_json()["error"]
            == "User has not requested to join this organization"
        )


class TestListOrgJoinRequests:
    def test_list_org_join_requests_success_owner(self, client, test_organization):
        """GET returns a list of join requests."""
        res = client.get(f"/api/orgs/{test_organization}/join_requests")
        assert res.status_code == 200
        data = res.get_json()
        assert isinstance(data, dict)

    def test_list_org_join_requests_success_organizer(
        self, client, diff_client, open_organization
    ):
        """GET returns a list of join requests for an organizer."""
        res = diff_client.post(f"/api/orgs/{open_organization}/join")
        assert res.status_code == 200
        res = client.post(
            f"/api/orgs/{open_organization}/promote/{diff_client.get('/api/auth/me').get_json()['id']}"
        )
        assert res.status_code == 200
        res = diff_client.get(f"/api/orgs/{open_organization}/join_requests")
        assert res.status_code == 200
        data = res.get_json()
        assert isinstance(data, dict)

    def test_list_org_join_requests_logged_out(
        self, logged_out_client, test_organization
    ):
        """GET_requests returns 401 if not logged in."""
        res = logged_out_client.get(f"/api/orgs/{test_organization}/join_requests")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_list_org_join_requests_not_organizer(self, diff_client, test_organization):
        """GET returns 403 if not an organizer."""
        res = diff_client.get(f"/api/orgs/{test_organization}/join_requests")
        assert res.status_code == 403
        assert res.get_json()["error"] == "Only organizers or owner have permission"

    def test_list_org_join_requests_not_found(self, client):
        """GET returns 404 if the organization does not exist."""
        res = client.get("/api/orgs/999999/join_requests")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Organization not found"


class TestListMyJoinRequests:
    def test_list_my_join_requests_success(self, diff_client):
        """GET returns a list of the user's join requests."""
        res = diff_client.get("/api/orgs/my_join_requests")
        assert res.status_code == 200
        data = res.get_json()
        assert isinstance(data, dict)

    def test_list_my_join_requests_logged_out(self, logged_out_client):
        """GET returns 401 if user is not logged in."""
        res = logged_out_client.get("/api/orgs/my_join_requests")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"


class TestAcceptJoinRequest:
    def test_accept_join_request_success(self, client, diff_client, test_organization):
        """POST approves a user's request to join an organization."""
        # First, the user sends a join request
        res1 = diff_client.post(f"/api/orgs/{test_organization}/request_to_join")
        assert res1.status_code == 200

        # Now, the owner approves the join request
        user_id = diff_client.get("/api/auth/me").get_json()["id"]
        res2 = client.post(f"/api/orgs/{test_organization}/accept_request/{user_id}")
        assert res2.status_code == 200
        data = res2.get_json()
        assert data["success"] is True

    def test_accept_join_request_logged_out(self, logged_out_client, test_organization):
        """POST returns 401 if user is not logged in."""
        res = logged_out_client.post(f"/api/orgs/{test_organization}/accept_request/1")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_accept_join_request_not_found(self, client):
        """POST returns 404 if the organization does not exist."""
        res = client.post("/api/orgs/999999/accept_request/1")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Organization not found"

    def test_accept_join_request_not_organizer(self, diff_client, test_organization):
        """POST returns 403 if user is not an organizer."""
        user_id = diff_client.get("/api/auth/me").get_json()["id"]
        res = diff_client.post(
            f"/api/orgs/{test_organization}/accept_request/{user_id}"
        )
        assert res.status_code == 403
        assert res.get_json()["error"] == "Only organizers or owner have permission"

    def test_accept_join_request_no_request(
        self, client, diff_client, test_organization
    ):
        """POST returns 400 if the user has not sent a join request."""
        user_id = diff_client.get("/api/auth/me").get_json()["id"]
        res = client.post(f"/api/orgs/{test_organization}/accept_request/{user_id}")
        assert res.status_code == 400
        assert (
            res.get_json()["error"]
            == "User has not requested to join this organization"
        )

    def test_accept_join_request_user_not_found(self, client, test_organization):
        """POST returns 404 if the user to accept does not exist."""
        user_id = 999999  # Assuming this user ID does not exist
        res = client.post(f"/api/orgs/{test_organization}/accept_request/{user_id}")
        assert res.status_code == 404
        assert res.get_json()["error"] == "User not found"

    def test_accept_join_request_already_member(
        self, client, member_client, test_organization
    ):
        """POST returns 400 if the user is already a member of the organization."""
        user_id = member_client.get("/api/auth/me").get_json()["id"]
        res1 = member_client.post(f"/api/orgs/{test_organization}/request_to_join")
        assert res1.status_code == 200
        res2 = client.post(f"/api/orgs/{test_organization}/accept_request/{user_id}")
        assert res2.status_code == 200

        # Attempt to accept again should fail
        res3 = client.post(f"/api/orgs/{test_organization}/accept_request/{user_id}")
        assert res3.status_code == 400
        assert (
            res3.get_json()["error"] == "User is already a member of this organization"
        )

    def test_accept_join_request_member_limit_reached(
        self, client, member_client, diff_client, test_organization
    ):
        """POST returns 400 if the organization has reached its member limit."""
        # First, fill the organization to its member limit
        res1 = member_client.post(f"/api/orgs/{test_organization}/request_to_join")
        assert res1.status_code == 200
        user_id = member_client.get("/api/auth/me").get_json()["id"]
        res2 = client.post(f"/api/orgs/{test_organization}/accept_request/{user_id}")
        assert res2.status_code == 200

        # Now, another user tries to join
        res3 = diff_client.post(f"/api/orgs/{test_organization}/request_to_join")
        assert res3.status_code == 200
        res4 = client.post(
            f"/api/orgs/{test_organization}/accept_request/{diff_client.get('/api/auth/me').get_json()['id']}"
        )
        assert res4.status_code == 400
        assert (
            res4.get_json()["error"] == "Cannot accept request. Member limit reached."
        )


class TestRejectJoinRequest:
    def test_reject_join_request_success(self, client, diff_client, test_organization):
        """POST rejects a user's request to join an organization."""
        res1 = diff_client.post(f"/api/orgs/{test_organization}/request_to_join")
        assert res1.status_code == 200
        user_id = diff_client.get("/api/auth/me").get_json()["id"]
        res2 = client.post(f"/api/orgs/{test_organization}/reject_request/{user_id}")
        assert res2.status_code == 200
        data = res2.get_json()
        assert data["success"] is True

    def test_reject_join_request_logged_out(self, logged_out_client, test_organization):
        """POST returns 401 if user is not logged in."""
        res = logged_out_client.post(f"/api/orgs/{test_organization}/reject_request/1")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_reject_join_request_not_found(self, client):
        """POST returns 404 if the organization does not exist."""
        res = client.post("/api/orgs/999999/reject_request/1")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Organization not found"

    def test_reject_join_request_user_not_found(self, client, test_organization):
        """POST returns 404 if the user to reject does not exist."""
        res = client.post(f"/api/orgs/{test_organization}/reject_request/999999")
        assert res.status_code == 404
        assert res.get_json()["error"] == "User not found"

    def test_reject_join_request_not_organizer(self, diff_client, test_organization):
        """POST returns 403 if user is not an organizer."""
        user_id = diff_client.get("/api/auth/me").get_json()["id"]
        res = diff_client.post(
            f"/api/orgs/{test_organization}/reject_request/{user_id}"
        )
        assert res.status_code == 403
        assert res.get_json()["error"] == "Only organizers or owner have permission"

    def test_reject_join_request_no_request(
        self, client, diff_client, test_organization
    ):
        """POST returns 400 if the user has not sent a join request."""
        user_id = diff_client.get("/api/auth/me").get_json()["id"]
        res = client.post(f"/api/orgs/{test_organization}/reject_request/{user_id}")
        assert res.status_code == 400
        assert (
            res.get_json()["error"]
            == "User has not requested to join this organization"
        )


class TestJoinOrganization:
    def test_join_organization_success(self, member_client, open_organization):
        """POST /api/organizations/<id>/join allows a user to join an organization."""
        res = member_client.post(f"/api/orgs/{open_organization}/join")
        assert res.status_code == 200
        data = res.get_json()
        assert data["success"] is True
        assert (
            member_client.get(f"/api/orgs/{open_organization}").get_json()["id"]
            == open_organization
        )

    def test_join_organization_private(self, client, member_client):
        """POST returns 403 and does not add the user if the organization is private."""
        res = client.post(
            "/api/orgs",
            json={
                "title": "Private",
                "about": "About",
                "is_public": False,
                "request_to_join": False,
                "member_limit": 3,
            },
        )
        org_id = res.get_json()["id"]
        res = member_client.post(f"/api/orgs/{org_id}/join")
        assert res.status_code == 403
        assert res.get_json()["error"] == "This organization cannot be joined directly"
        assert client.get(f"/api/orgs/{org_id}").get_json()["members"] == []

    def test_join_organization_needs_approval(self, member_client, test_organization):
        """POST returns 403 if the organization needs approval to join."""
        res = member_client.post(f"/api/orgs/{test_organization}/join")
        assert res.status_code == 403
        assert res.get_json()["error"] == "This organization cannot be joined directly"

    def test_join_organization_logged_out(self, logged_out_client, open_organization):
        """POST /api/organizations/<id>/join returns 401 if user is not logged in."""
        res = logged_out_client.post(f"/api/orgs/{open_organization}/join")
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

    def test_join_organization_owner_cannot_join(self, client, open_organization):
        """POST returns 400 if the owner tries to join their own organization."""
        res = client.post(f"/api/orgs/{open_organization}/join")
        assert res.status_code == 400
        assert res.get_json()["error"] == "Owner cannot join their own organization"

    def test_join_organization_already_member(self, member_client, open_organization):
        """POST returns 400 if the user is already a member of the organization."""
        # First join attempt should succeed
        res1 = member_client.post(f"/api/orgs/{open_organization}/join")
        assert res1.status_code == 200

        # Second join attempt should fail
        res2 = member_client.post(f"/api/orgs/{open_organization}/join")
        assert res2.status_code == 400
        assert (
            res2.get_json()["error"] == "User is already a member of this organization"
        )

    def test_join_organization_member_limit_reached(
        self, member_client, diff_client, open_organization
    ):
        """POST returns 400 if the organization has reached its member limit."""
        res = member_client.post(f"/api/orgs/{open_organization}/join")
        assert res.status_code == 200

        res = diff_client.post(f"/api/orgs/{open_organization}/join")
        assert res.status_code == 400
        assert (
            res.get_json()["error"] == "Cannot join organization. Member limit reached."
        )


class TestLeaveOrganization:
    def test_leave_organization_success(self, member_client, open_organization):
        """POST /api/organizations/<id>/leave allows a user to leave an organization."""
        # First join the organization
        join_res = member_client.post(f"/api/orgs/{open_organization}/join")
        assert join_res.status_code == 200

        # Now leave the organization
        leave_res = member_client.post(f"/api/orgs/{open_organization}/leave")
        assert leave_res.status_code == 200
        data = leave_res.get_json()
        assert data["success"] is True
        assert member_client.get(f"/api/orgs/{open_organization}").status_code == 403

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

    def test_leave_organization_owner_cannot_leave(self, client, test_organization):
        """POST returns 400 if the owner tries to leave their own organization."""
        res = client.post(f"/api/orgs/{test_organization}/leave")
        assert res.status_code == 400
        assert res.get_json()["error"] == "Owner cannot leave their own organization"


class TestPromoteToOrganizer:
    def test_promote_to_organizer_success(
        self, client, member_client, open_organization
    ):
        """POST /api/organizations/<id>/promote promotes a member to organizer."""
        join_res = member_client.post(f"/api/orgs/{open_organization}/join")
        assert join_res.status_code == 200

        promote_res = client.post(
            f"/api/orgs/{open_organization}/promote/{member_client.get('/api/auth/me').get_json()['id']}"
        )
        assert promote_res.status_code == 200
        data = promote_res.get_json()
        assert data["success"] is True

    def test_promote_to_organizer_logged_out(
        self, logged_out_client, test_organization
    ):
        """POST returns 401 if user is not logged in."""
        res = logged_out_client.post(f"/api/orgs/{test_organization}/promote/1")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_promote_to_organizer_organization_not_found(self, client):
        """POST returns 404 if the organization is not found."""
        res = client.post("/api/orgs/999999/promote/1")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Organization not found"

    def test_promote_to_organizer_not_owner(self, member_client, open_organization):
        """POST returns 403 if user is not the owner of the organization."""
        join_res = member_client.post(f"/api/orgs/{open_organization}/join")
        assert join_res.status_code == 200

        promote_res = member_client.post(
            f"/api/orgs/{open_organization}/promote/{member_client.get('/api/profile').get_json()['id']}"
        )
        assert promote_res.status_code == 403
        assert promote_res.get_json()["error"] == "Only the owner has permission"

    def test_promote_to_organizer_not_a_member(self, client, test_organization):
        """POST returns 400 if the user to be promoted is not a member."""
        res = client.post(f"/api/orgs/{test_organization}/promote/999999")
        assert res.status_code == 400
        assert res.get_json()["error"] == "User is not a member of this organization"

    def test_promote_to_organizer_already_organizer(
        self, client, member_client, open_organization
    ):
        """POST returns 400 if the user to be promoted is already an organizer."""
        join_res = member_client.post(f"/api/orgs/{open_organization}/join")
        assert join_res.status_code == 200

        promote_res1 = client.post(
            f"/api/orgs/{open_organization}/promote/{member_client.get('/api/auth/me').get_json()['id']}"
        )
        assert promote_res1.status_code == 200

        promote_res2 = client.post(
            f"/api/orgs/{open_organization}/promote/{member_client.get('/api/auth/me').get_json()['id']}"
        )
        assert promote_res2.status_code == 400
        assert promote_res2.get_json()["error"] == "User is already an organizer"

    def test_promote_to_organizer_owner_cannot_promote_self(
        self, client, test_organization
    ):
        """POST returns 400 if the owner tries to promote themselves."""
        res = client.post(
            f"/api/orgs/{test_organization}/promote/{client.get('/api/auth/me').get_json()['id']}"
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "Owner cannot promote themselves"


class TestDemoteToMember:
    def test_demote_to_member_success(self, client, member_client, open_organization):
        """POST /api/organizations/<id>/demote demotes an organizer to member."""
        join_res = member_client.post(f"/api/orgs/{open_organization}/join")
        assert join_res.status_code == 200

        promote_res = client.post(
            f"/api/orgs/{open_organization}/promote/{member_client.get('/api/auth/me').get_json()['id']}"
        )
        assert promote_res.status_code == 200

        demote_res = client.post(
            f"/api/orgs/{open_organization}/demote/{member_client.get('/api/auth/me').get_json()['id']}"
        )
        assert demote_res.status_code == 200
        data = demote_res.get_json()
        assert data["success"] is True

    def test_demote_to_member_logged_out(self, logged_out_client, test_organization):
        """POST returns 401 if user is not logged in."""
        res = logged_out_client.post(f"/api/orgs/{test_organization}/demote/1")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_demote_to_member_organization_not_found(self, client):
        """POST returns 404 if the organization is not found."""
        res = client.post("/api/orgs/999999/demote/1")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Organization not found"

    def test_demote_to_member_not_owner(self, member_client, open_organization):
        """POST returns 403 if user is not the owner of the organization."""
        join_res = member_client.post(f"/api/orgs/{open_organization}/join")
        assert join_res.status_code == 200

        promote_res = member_client.post(
            f"/api/orgs/{open_organization}/promote/{member_client.get('/api/profile').get_json()['id']}"
        )
        assert promote_res.status_code == 403

        demote_res = member_client.post(
            f"/api/orgs/{open_organization}/demote/{member_client.get('/api/profile').get_json()['id']}"
        )
        assert demote_res.status_code == 403
        assert demote_res.get_json()["error"] == "Only the owner has permission"

    def test_demote_to_member_not_a_member(self, client, test_organization):
        """POST returns 400 if the user to be demoted is not a member."""
        res = client.post(f"/api/orgs/{test_organization}/demote/999999")
        assert res.status_code == 400
        assert res.get_json()["error"] == "User is not a member of this organization"

    def test_demote_to_member_already_member(
        self, client, member_client, open_organization
    ):
        """POST returns 400 if the user to be demoted is already a member."""
        join_res = member_client.post(f"/api/orgs/{open_organization}/join")
        assert join_res.status_code == 200

        demote_res = client.post(
            f"/api/orgs/{open_organization}/demote/{member_client.get('/api/auth/me').get_json()['id']}"
        )
        assert demote_res.status_code == 400
        assert demote_res.get_json()["error"] == "User is already a member"

    def test_demote_to_member_owner_cannot_demote_self(self, client, test_organization):
        """POST returns 400 if the owner tries to demote themselves."""
        res = client.post(
            f"/api/orgs/{test_organization}/demote/{client.get('/api/auth/me').get_json()['id']}"
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "Owner cannot demote themselves"


class TestTransferOwnership:
    def test_transfer_ownership_success(self, client, member_client, open_organization):
        """POST /api/organizations/<id>/transfer transfers ownership to a member."""
        join_res = member_client.post(f"/api/orgs/{open_organization}/join")
        assert join_res.status_code == 200

        transfer_res = client.post(
            f"/api/orgs/{open_organization}/transfer/{member_client.get('/api/profile').get_json()['id']}"
        )
        assert transfer_res.status_code == 200
        data = transfer_res.get_json()
        assert data["success"] is True

    def test_transfer_ownership_logged_out(self, logged_out_client, test_organization):
        """POST returns 401 if user is not logged in."""
        res = logged_out_client.post(f"/api/orgs/{test_organization}/transfer/1")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_transfer_ownership_organization_not_found(self, client):
        """POST returns 404 if the organization ID does not exist."""
        res = client.post("/api/orgs/999999/transfer/1")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Organization not found"

    def test_transfer_ownership_not_owner(self, member_client, open_organization):
        """POST returns 403 if user is not the owner of the organization."""
        join_res = member_client.post(f"/api/orgs/{open_organization}/join")
        assert join_res.status_code == 200

        transfer_res = member_client.post(
            f"/api/orgs/{open_organization}/transfer/{member_client.get('/api/profile').get_json()['id']}"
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


def _user_id(c):
    return c.get("/api/auth/me").get_json()["id"]


def _org(c, org_id):
    return c.get(f"/api/orgs/{org_id}").get_json()


def _new_org(c, limit=5):
    """Create a public org anyone can join, with room for `limit` people."""
    res = c.post(
        "/api/orgs",
        json={
            "title": "Story23 Org",
            "about": "About",
            "is_public": True,
            "request_to_join": False,
            "member_limit": limit,
        },
    )
    assert res.status_code == 201
    return res.get_json()["id"]


MEMBER = "s7_member"
DIFF = "s7_diff"


def _invite_and_accept(owner_client, invitee_client, org_id, username):
    """Invite a user and have them accept. Returns their user id."""
    res = owner_client.post(f"/api/orgs/{org_id}/invite", json={"username": username})
    assert res.status_code == 201
    assert invitee_client.post(f"/api/orgs/{org_id}/accept_invite").status_code == 200
    return _user_id(invitee_client)


class TestRemoveMember:
    def test_remove_member_success(self, client, member_client):
        """The owner can remove a member and the member count goes down."""
        org_id = _new_org(client)
        member_client.post(f"/api/orgs/{org_id}/join")
        assert _org(client, org_id)["member_count"] == 2

        res = client.post(f"/api/orgs/{org_id}/remove/{_user_id(member_client)}")
        assert res.status_code == 200
        data = _org(client, org_id)
        assert data["member_count"] == 1
        assert data["members"] == []
        assert member_client.get(f"/api/orgs/{org_id}").status_code == 403

    def test_remove_member_logged_out(self, logged_out_client, test_organization):
        """POST returns 401 if user is not logged in."""
        res = logged_out_client.post(f"/api/orgs/{test_organization}/remove/1")
        assert res.status_code == 401

    def test_remove_member_org_not_found(self, client):
        """POST returns 404 if the organization does not exist."""
        res = client.post("/api/orgs/999999/remove/1")
        assert res.status_code == 404

    def test_remove_member_not_organizer(self, client, member_client, diff_client):
        """POST returns 403 if a regular member tries to remove someone."""
        org_id = _new_org(client)
        member_client.post(f"/api/orgs/{org_id}/join")
        diff_client.post(f"/api/orgs/{org_id}/join")
        res = member_client.post(f"/api/orgs/{org_id}/remove/{_user_id(diff_client)}")
        assert res.status_code == 403

    def test_remove_member_cannot_remove_owner(self, client, member_client):
        """POST returns 400 if someone tries to remove the owner."""
        org_id = _new_org(client)
        member_client.post(f"/api/orgs/{org_id}/join")
        client.post(f"/api/orgs/{org_id}/promote/{_user_id(member_client)}")
        res = member_client.post(f"/api/orgs/{org_id}/remove/{_user_id(client)}")
        assert res.status_code == 400
        assert res.get_json()["error"] == "The owner cannot be removed"

    def test_remove_member_cannot_remove_self(self, client):
        """POST returns 400 if the owner tries to remove themselves."""
        org_id = _new_org(client)
        res = client.post(f"/api/orgs/{org_id}/remove/{_user_id(client)}")
        assert res.status_code == 400

    def test_remove_member_not_a_member(self, client, diff_client):
        """POST returns 400 if the user is not a member of the organization."""
        org_id = _new_org(client)
        res = client.post(f"/api/orgs/{org_id}/remove/{_user_id(diff_client)}")
        assert res.status_code == 400
        assert res.get_json()["error"] == "User is not a member of this organization"

    def test_remove_member_organizer_removes_member(
        self, client, member_client, diff_client
    ):
        """An organizer can remove a regular member."""
        org_id = _new_org(client)
        member_client.post(f"/api/orgs/{org_id}/join")
        diff_client.post(f"/api/orgs/{org_id}/join")
        client.post(f"/api/orgs/{org_id}/promote/{_user_id(member_client)}")

        res = member_client.post(f"/api/orgs/{org_id}/remove/{_user_id(diff_client)}")
        assert res.status_code == 200
        assert _org(client, org_id)["member_count"] == 2

    def test_remove_member_organizer_cannot_remove_organizer(
        self, client, member_client, diff_client
    ):
        """POST returns 403 if an organizer tries to remove another organizer."""
        org_id = _new_org(client)
        member_client.post(f"/api/orgs/{org_id}/join")
        diff_client.post(f"/api/orgs/{org_id}/join")
        client.post(f"/api/orgs/{org_id}/promote/{_user_id(member_client)}")
        client.post(f"/api/orgs/{org_id}/promote/{_user_id(diff_client)}")

        res = member_client.post(f"/api/orgs/{org_id}/remove/{_user_id(diff_client)}")
        assert res.status_code == 403
        assert res.get_json()["error"] == "Only the owner can remove an organizer"

    def test_remove_member_owner_removes_organizer(self, client, member_client):
        """The owner can remove an organizer."""
        org_id = _new_org(client)
        member_client.post(f"/api/orgs/{org_id}/join")
        member_id = _user_id(member_client)
        client.post(f"/api/orgs/{org_id}/promote/{member_id}")

        res = client.post(f"/api/orgs/{org_id}/remove/{member_id}")
        assert res.status_code == 200
        assert _org(client, org_id)["organizers"] == []

    def test_removed_member_can_be_invited_again(self, client, member_client):
        """After being removed, a user can be invited again."""
        org_id = _new_org(client)
        member_client.post(f"/api/orgs/{org_id}/join")
        client.post(f"/api/orgs/{org_id}/remove/{_user_id(member_client)}")
        res = client.post(f"/api/orgs/{org_id}/invite", json={"username": MEMBER})
        assert res.status_code == 201


class TestInviteUser:
    def test_invite_user_success(self, client, member_client, test_organization):
        """An organizer can invite a user, and it shows in both lists."""
        res = client.post(
            f"/api/orgs/{test_organization}/invite", json={"username": MEMBER}
        )
        assert res.status_code == 201
        assert res.get_json()["username"] == MEMBER

        sent = client.get(f"/api/orgs/{test_organization}/invitations").get_json()
        assert [i["username"] for i in sent["invitations"]] == [MEMBER]

        mine = member_client.get("/api/orgs/my_invitations").get_json()
        assert mine["invitations"][0]["organization_id"] == test_organization
        assert mine["invitations"][0]["inviter"] == "s7_owner"

    def test_invite_user_username_not_case_sensitive(
        self, client, member_client, test_organization
    ):
        """Usernames are matched in lower case, ignoring spaces around them."""
        res = client.post(
            f"/api/orgs/{test_organization}/invite", json={"username": " S7_Member "}
        )
        assert res.status_code == 201

    def test_invite_user_logged_out(self, logged_out_client, test_organization):
        """POST returns 401 if user is not logged in."""
        res = logged_out_client.post(
            f"/api/orgs/{test_organization}/invite", json={"username": MEMBER}
        )
        assert res.status_code == 401

    def test_invite_user_org_not_found(self, client):
        """POST returns 404 if the organization does not exist."""
        res = client.post("/api/orgs/999999/invite", json={"username": MEMBER})
        assert res.status_code == 404

    def test_invite_user_not_organizer(
        self, diff_client, member_client, test_organization
    ):
        """POST returns 403 if the user is not an organizer."""
        res = diff_client.post(
            f"/api/orgs/{test_organization}/invite", json={"username": MEMBER}
        )
        assert res.status_code == 403

    def test_invite_user_missing_username(self, client, test_organization):
        """POST returns 400 if the username is missing or not text."""
        for body in ({}, {"username": ""}, {"username": 5}):
            res = client.post(f"/api/orgs/{test_organization}/invite", json=body)
            assert res.status_code == 400

    def test_invite_user_unknown_user(self, client, test_organization):
        """POST returns 404 if the user does not exist."""
        res = client.post(
            f"/api/orgs/{test_organization}/invite", json={"username": "nobody_here"}
        )
        assert res.status_code == 404

    def test_invite_user_cannot_invite_self(self, client, test_organization):
        """POST returns 400 if the owner invites themselves."""
        res = client.post(
            f"/api/orgs/{test_organization}/invite", json={"username": "s7_owner"}
        )
        assert res.status_code == 400

    def test_invite_user_already_member(self, client, member_client):
        """POST returns 400 if the user is already a member."""
        org_id = _new_org(client)
        member_client.post(f"/api/orgs/{org_id}/join")
        res = client.post(f"/api/orgs/{org_id}/invite", json={"username": MEMBER})
        assert res.status_code == 400
        assert (
            res.get_json()["error"] == "User is already a member of this organization"
        )

    def test_invite_user_already_invited(
        self, client, member_client, test_organization
    ):
        """POST returns 400 if the user was already invited."""
        body = {"username": MEMBER}
        client.post(f"/api/orgs/{test_organization}/invite", json=body)
        res = client.post(f"/api/orgs/{test_organization}/invite", json=body)
        assert res.status_code == 400
        assert res.get_json()["error"] == "User has already been invited"

    def test_invite_user_member_limit_reached(
        self, client, member_client, diff_client, test_organization
    ):
        """POST returns 400 if the organization is full (the limit is 2)."""
        _invite_and_accept(client, member_client, test_organization, MEMBER)
        res = client.post(
            f"/api/orgs/{test_organization}/invite", json={"username": DIFF}
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "Cannot invite. Member limit reached."


class TestCancelInvite:
    def test_cancel_invite_success(self, client, member_client, test_organization):
        """An organizer can cancel a pending invitation."""
        client.post(f"/api/orgs/{test_organization}/invite", json={"username": MEMBER})
        res = client.post(
            f"/api/orgs/{test_organization}/cancel_invite/{_user_id(member_client)}"
        )
        assert res.status_code == 200
        mine = member_client.get("/api/orgs/my_invitations").get_json()
        assert mine["invitations"] == []

    def test_cancel_invite_not_invited(self, client, member_client, test_organization):
        """POST returns 400 if the user has no invitation."""
        res = client.post(
            f"/api/orgs/{test_organization}/cancel_invite/{_user_id(member_client)}"
        )
        assert res.status_code == 400

    def test_cancel_invite_not_organizer(
        self, client, member_client, diff_client, test_organization
    ):
        """POST returns 403 if the user is not an organizer."""
        client.post(f"/api/orgs/{test_organization}/invite", json={"username": MEMBER})
        res = diff_client.post(
            f"/api/orgs/{test_organization}/cancel_invite/{_user_id(member_client)}"
        )
        assert res.status_code == 403

    def test_list_invitations_not_organizer(self, diff_client, test_organization):
        """GET returns 403 if the user is not an organizer."""
        res = diff_client.get(f"/api/orgs/{test_organization}/invitations")
        assert res.status_code == 403


class TestMyInvitations:
    def test_my_invitations_logged_out(self, logged_out_client):
        """GET returns 401 if user is not logged in."""
        assert logged_out_client.get("/api/orgs/my_invitations").status_code == 401

    def test_my_invitations_empty(self, member_client):
        """GET returns an empty list if the user has no invitations."""
        res = member_client.get("/api/orgs/my_invitations")
        assert res.status_code == 200
        assert res.get_json()["invitations"] == []


class TestAcceptInvite:
    def test_accept_invite_success(self, client, member_client, test_organization):
        """Accepting makes the user a member and removes the invitation."""
        client.post(f"/api/orgs/{test_organization}/invite", json={"username": MEMBER})
        res = member_client.post(f"/api/orgs/{test_organization}/accept_invite")
        assert res.status_code == 200
        data = _org(client, test_organization)
        assert data["member_count"] == 2
        assert [m["username"] for m in data["members"]] == [MEMBER]
        sent = client.get(f"/api/orgs/{test_organization}/invitations").get_json()
        assert sent["invitations"] == []

    def test_accept_invite_clears_join_request(
        self, client, member_client, test_organization
    ):
        """If the user had asked to join, that request is removed."""
        member_client.post(f"/api/orgs/{test_organization}/request_to_join")
        client.post(f"/api/orgs/{test_organization}/invite", json={"username": MEMBER})
        member_client.post(f"/api/orgs/{test_organization}/accept_invite")
        assert _org(client, test_organization)["join_requests"] == []

    def test_accept_invite_no_invitation(self, member_client, test_organization):
        """POST returns 400 if the user has no invitation."""
        res = member_client.post(f"/api/orgs/{test_organization}/accept_invite")
        assert res.status_code == 400

    def test_accept_invite_org_not_found(self, member_client):
        """POST returns 404 if the organization does not exist."""
        assert member_client.post("/api/orgs/999999/accept_invite").status_code == 404

    def test_accept_invite_logged_out(self, logged_out_client, test_organization):
        """POST returns 401 if user is not logged in."""
        res = logged_out_client.post(f"/api/orgs/{test_organization}/accept_invite")
        assert res.status_code == 401

    def test_accept_invite_member_limit_reached(
        self, client, member_client, diff_client, test_organization
    ):
        """POST returns 400 if the organization filled up after the invite."""
        client.post(f"/api/orgs/{test_organization}/invite", json={"username": MEMBER})
        client.post(f"/api/orgs/{test_organization}/invite", json={"username": DIFF})
        res = diff_client.post(f"/api/orgs/{test_organization}/accept_invite")
        assert res.status_code == 200
        res = member_client.post(f"/api/orgs/{test_organization}/accept_invite")
        assert res.status_code == 400
        assert (
            res.get_json()["error"] == "Cannot join organization. Member limit reached."
        )

    def test_accept_invite_already_member(
        self, client, member_client, test_organization
    ):
        """POST returns 400 and removes the invitation if the user already joined."""
        client.post(f"/api/orgs/{test_organization}/invite", json={"username": MEMBER})
        member_client.post(f"/api/orgs/{test_organization}/request_to_join")
        member_id = _user_id(member_client)
        client.post(f"/api/orgs/{test_organization}/accept_request/{member_id}")

        res = member_client.post(f"/api/orgs/{test_organization}/accept_invite")
        assert res.status_code == 400
        mine = member_client.get("/api/orgs/my_invitations").get_json()
        assert mine["invitations"] == []


class TestDeclineInvite:
    def test_decline_invite_success(self, client, member_client, test_organization):
        """Declining removes the invitation and does not add the user."""
        client.post(f"/api/orgs/{test_organization}/invite", json={"username": MEMBER})
        res = member_client.post(f"/api/orgs/{test_organization}/decline_invite")
        assert res.status_code == 200
        mine = member_client.get("/api/orgs/my_invitations").get_json()
        assert mine["invitations"] == []
        assert _org(client, test_organization)["member_count"] == 1

    def test_decline_invite_no_invitation(self, member_client, test_organization):
        """POST returns 400 if the user has no invitation."""
        res = member_client.post(f"/api/orgs/{test_organization}/decline_invite")
        assert res.status_code == 400


class TestStaleInvitations:
    def test_joining_directly_removes_invitation(self, client, member_client):
        """Joining a public organization removes the user's pending invitation."""
        org_id = _new_org(client)
        client.post(f"/api/orgs/{org_id}/invite", json={"username": MEMBER})
        assert member_client.post(f"/api/orgs/{org_id}/join").status_code == 200

        mine = member_client.get("/api/orgs/my_invitations").get_json()
        assert mine["invitations"] == []
        sent = client.get(f"/api/orgs/{org_id}/invitations").get_json()
        assert sent["invitations"] == []

    def test_approving_join_request_removes_invitation(
        self, client, member_client, test_organization
    ):
        """Approving a join request removes the user's pending invitation."""
        member_client.post(f"/api/orgs/{test_organization}/request_to_join")
        client.post(f"/api/orgs/{test_organization}/invite", json={"username": MEMBER})
        member_id = _user_id(member_client)
        res = client.post(f"/api/orgs/{test_organization}/accept_request/{member_id}")
        assert res.status_code == 200

        mine = member_client.get("/api/orgs/my_invitations").get_json()
        assert mine["invitations"] == []


def _post_announcement(c, org_id, title="Meeting", message="We meet on Friday."):
    return c.post(
        f"/api/orgs/{org_id}/announcements",
        json={"title": title, "message": message},
    )


def _org_with_organizer(client, organizer_client):
    """Create an org where organizer_client has joined and been promoted."""
    org_id = _new_org(client)
    organizer_client.post(f"/api/orgs/{org_id}/join")
    res = client.post(f"/api/orgs/{org_id}/promote/{_user_id(organizer_client)}")
    assert res.status_code == 200
    return org_id


class TestCreateAnnouncement:
    def test_owner_can_post(self, client):
        """The owner can post an announcement with a title and message."""
        org_id = _new_org(client)
        res = _post_announcement(client, org_id)
        assert res.status_code == 201
        data = res.get_json()
        assert data["title"] == "Meeting"
        assert data["message"] == "We meet on Friday."
        assert data["author"]["id"] == _user_id(client)
        assert data["created_at"]
        assert data["updated_at"] is None

    def test_organizer_can_post(self, client, member_client):
        """An organizer can post an announcement."""
        org_id = _org_with_organizer(client, member_client)
        assert _post_announcement(member_client, org_id).status_code == 201

    def test_member_cannot_post(self, client, member_client):
        """A regular member cannot post an announcement."""
        org_id = _new_org(client)
        member_client.post(f"/api/orgs/{org_id}/join")
        res = _post_announcement(member_client, org_id)
        assert res.status_code == 403
        listed = client.get(f"/api/orgs/{org_id}/announcements").get_json()
        assert listed["announcements"] == []

    def test_non_member_cannot_post(self, client, diff_client):
        """A user outside the organization cannot post an announcement."""
        org_id = _new_org(client)
        assert _post_announcement(diff_client, org_id).status_code == 403

    def test_logged_out(self, client, logged_out_client):
        """POST returns 401 if the user is not logged in."""
        org_id = _new_org(client)
        assert _post_announcement(logged_out_client, org_id).status_code == 401

    def test_organization_not_found(self, client):
        """POST returns 404 if the organization does not exist."""
        assert _post_announcement(client, 999999).status_code == 404

    def test_title_and_message_required(self, client):
        """POST returns 400 if the title or message is missing or blank."""
        org_id = _new_org(client)
        assert _post_announcement(client, org_id, title="  ").status_code == 400
        assert _post_announcement(client, org_id, message="").status_code == 400
        res = client.post(f"/api/orgs/{org_id}/announcements", json={})
        assert res.status_code == 400

    def test_title_and_message_length_limits(self, client):
        """POST returns 400 if the title or message is too long."""
        org_id = _new_org(client)
        assert _post_announcement(client, org_id, title="a" * 201).status_code == 400
        assert _post_announcement(client, org_id, message="a" * 2001).status_code == 400

    def test_archived_organization_is_view_only(self, client):
        """POST returns 403 once the organization is archived."""
        org_id = _new_org(client)
        client.post(f"/api/orgs/{org_id}/archive")
        assert _post_announcement(client, org_id).status_code == 403


class TestListAnnouncements:
    def test_members_see_newest_first_with_author_and_date(self, client, member_client):
        """Members see announcements newest first, with the author and date."""
        org_id = _new_org(client)
        member_client.post(f"/api/orgs/{org_id}/join")
        _post_announcement(client, org_id, title="First")
        _post_announcement(client, org_id, title="Second")

        res = member_client.get(f"/api/orgs/{org_id}/announcements")
        assert res.status_code == 200
        data = res.get_json()
        assert [a["title"] for a in data["announcements"]] == ["Second", "First"]
        assert data["announcements"][0]["author"]["id"] == _user_id(client)
        assert data["announcements"][0]["created_at"]
        assert data["can_manage"] is False

    def test_organizer_can_manage_flag(self, client):
        """The owner's list response says they can manage announcements."""
        org_id = _new_org(client)
        res = client.get(f"/api/orgs/{org_id}/announcements")
        assert res.get_json()["can_manage"] is True

    def test_non_member_denied(self, client, diff_client):
        """A user outside the organization cannot read its announcements."""
        org_id = _new_org(client)
        _post_announcement(client, org_id)
        res = diff_client.get(f"/api/orgs/{org_id}/announcements")
        assert res.status_code == 403

    def test_logged_out(self, client, logged_out_client):
        """GET returns 401 if the user is not logged in."""
        org_id = _new_org(client)
        res = logged_out_client.get(f"/api/orgs/{org_id}/announcements")
        assert res.status_code == 401

    def test_removed_member_loses_access(self, client, member_client):
        """A member who is removed can no longer read announcements."""
        org_id = _new_org(client)
        member_client.post(f"/api/orgs/{org_id}/join")
        client.post(f"/api/orgs/{org_id}/remove/{_user_id(member_client)}")
        res = member_client.get(f"/api/orgs/{org_id}/announcements")
        assert res.status_code == 403

    def test_archived_organization_is_still_readable(self, client):
        """Members can still read announcements after the org is archived."""
        org_id = _new_org(client)
        _post_announcement(client, org_id)
        client.post(f"/api/orgs/{org_id}/archive")
        res = client.get(f"/api/orgs/{org_id}/announcements")
        assert res.status_code == 200
        data = res.get_json()
        assert len(data["announcements"]) == 1
        assert data["can_manage"] is False


class TestUpdateAnnouncement:
    def test_owner_can_edit(self, client):
        """The owner can edit an announcement and it records the edit time."""
        org_id = _new_org(client)
        ann_id = _post_announcement(client, org_id).get_json()["id"]
        res = client.patch(
            f"/api/orgs/{org_id}/announcements/{ann_id}",
            json={"title": "New title", "message": "New message"},
        )
        assert res.status_code == 200
        data = res.get_json()
        assert data["title"] == "New title"
        assert data["message"] == "New message"
        assert data["updated_at"] is not None

    def test_organizer_can_edit(self, client, member_client):
        """An organizer can edit an announcement posted by the owner."""
        org_id = _org_with_organizer(client, member_client)
        ann_id = _post_announcement(client, org_id).get_json()["id"]
        res = member_client.patch(
            f"/api/orgs/{org_id}/announcements/{ann_id}",
            json={"title": "Edited", "message": "Edited message"},
        )
        assert res.status_code == 200

    def test_member_cannot_edit(self, client, member_client):
        """A regular member cannot edit an announcement."""
        org_id = _new_org(client)
        member_client.post(f"/api/orgs/{org_id}/join")
        ann_id = _post_announcement(client, org_id).get_json()["id"]
        res = member_client.patch(
            f"/api/orgs/{org_id}/announcements/{ann_id}",
            json={"title": "Hacked", "message": "Hacked"},
        )
        assert res.status_code == 403
        listed = client.get(f"/api/orgs/{org_id}/announcements").get_json()
        assert listed["announcements"][0]["title"] == "Meeting"

    def test_not_found(self, client):
        """PATCH returns 404 if the announcement does not exist."""
        org_id = _new_org(client)
        res = client.patch(
            f"/api/orgs/{org_id}/announcements/999999",
            json={"title": "A", "message": "B"},
        )
        assert res.status_code == 404

    def test_announcement_of_another_org_not_found(self, client):
        """An announcement cannot be edited through a different organization."""
        org_id = _new_org(client)
        other_org_id = _new_org(client)
        ann_id = _post_announcement(client, org_id).get_json()["id"]
        res = client.patch(
            f"/api/orgs/{other_org_id}/announcements/{ann_id}",
            json={"title": "A", "message": "B"},
        )
        assert res.status_code == 404

    def test_invalid_values(self, client):
        """PATCH returns 400 if the new title or message is blank."""
        org_id = _new_org(client)
        ann_id = _post_announcement(client, org_id).get_json()["id"]
        res = client.patch(
            f"/api/orgs/{org_id}/announcements/{ann_id}",
            json={"title": " ", "message": "B"},
        )
        assert res.status_code == 400

    def test_archived_organization_is_view_only(self, client):
        """PATCH returns 403 once the organization is archived."""
        org_id = _new_org(client)
        ann_id = _post_announcement(client, org_id).get_json()["id"]
        client.post(f"/api/orgs/{org_id}/archive")
        res = client.patch(
            f"/api/orgs/{org_id}/announcements/{ann_id}",
            json={"title": "A", "message": "B"},
        )
        assert res.status_code == 403


class TestDeleteAnnouncement:
    def test_owner_can_delete(self, client):
        """The owner can delete an announcement."""
        org_id = _new_org(client)
        ann_id = _post_announcement(client, org_id).get_json()["id"]
        res = client.delete(f"/api/orgs/{org_id}/announcements/{ann_id}")
        assert res.status_code == 200
        listed = client.get(f"/api/orgs/{org_id}/announcements").get_json()
        assert listed["announcements"] == []

    def test_organizer_can_delete(self, client, member_client):
        """An organizer can delete an announcement."""
        org_id = _org_with_organizer(client, member_client)
        ann_id = _post_announcement(client, org_id).get_json()["id"]
        res = member_client.delete(f"/api/orgs/{org_id}/announcements/{ann_id}")
        assert res.status_code == 200

    def test_member_cannot_delete(self, client, member_client):
        """A regular member cannot delete an announcement."""
        org_id = _new_org(client)
        member_client.post(f"/api/orgs/{org_id}/join")
        ann_id = _post_announcement(client, org_id).get_json()["id"]
        res = member_client.delete(f"/api/orgs/{org_id}/announcements/{ann_id}")
        assert res.status_code == 403
        listed = client.get(f"/api/orgs/{org_id}/announcements").get_json()
        assert len(listed["announcements"]) == 1

    def test_not_found(self, client):
        """DELETE returns 404 if the announcement does not exist."""
        org_id = _new_org(client)
        res = client.delete(f"/api/orgs/{org_id}/announcements/999999")
        assert res.status_code == 404

    def test_deleting_organization_removes_announcements(self, client):
        """Announcements are removed along with their organization."""
        org_id = _new_org(client)
        _post_announcement(client, org_id)
        assert client.delete(f"/api/orgs/{org_id}").status_code == 200
        assert client.get(f"/api/orgs/{org_id}/announcements").status_code == 404
