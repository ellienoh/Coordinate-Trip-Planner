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


class TestInviteToOrganization:
    def test_invite_to_organization_success(
        self, client, member_client, private_organization
    ):
        """POST /api/organizations/<id>/invite sends an invitation to a user."""
        invite_res = client.post(
            f"/api/orgs/{private_organization}/invitations",
            json={"username": member_client.get("/api/profile").get_json()["username"]},
        )
        assert invite_res.status_code == 201
        data = invite_res.get_json()
        assert data["id"] is not None
        assert (
            data["username"] == member_client.get("/api/profile").get_json()["username"]
        )

    def test_invite_to_organization_logged_out(
        self, logged_out_client, private_organization
    ):
        """POST returns 401 if user is not logged in."""
        res = logged_out_client.post(
            f"/api/orgs/{private_organization}/invitations",
            json={"username": "some_user"},
        )
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_invite_to_organization_organization_not_found(self, client):
        """POST returns 404 if the organization ID does not exist."""
        res = client.post(
            "/api/orgs/999999/invitations", json={"username": "some_user"}
        )
        assert res.status_code == 404
        assert res.get_json()["error"] == "Organization not found"

    def test_invite_to_organization_not_organizer(
        self, client, member_client, diff_client, private_organization
    ):
        """POST returns 403 if user is not the owner of the organization."""
        res = client.post(
            f"/api/orgs/{private_organization}/invitations",
            json={"username": member_client.get("/api/profile").get_json()["username"]},
        )
        assert res.status_code == 201
        join_res = member_client.patch(
            f"/api/orgs/invitations/{res.get_json()['id']}",
            json={"status": "accepted"},
        )
        assert join_res.status_code == 200

        invite_res = member_client.post(
            f"/api/orgs/{private_organization}/invitations",
            json={"username": diff_client.get("/api/profile").get_json()["username"]},
        )
        assert invite_res.status_code == 403
        assert (
            invite_res.get_json()["error"] == "Only organizers or owner have permission"
        )

    def test_invite_to_organization_missing_username(
        self, client, private_organization
    ):
        """POST returns 400 if username is missing."""
        res = client.post(f"/api/orgs/{private_organization}/invitations", json={})
        assert res.status_code == 400
        assert res.get_json()["error"] == "Username is required"

    def test_invite_to_organization_user_not_found(self, client, private_organization):
        """POST returns 404 if the user to invite does not exist."""
        res = client.post(
            f"/api/orgs/{private_organization}/invitations",
            json={"username": "nonexistent_user"},
        )
        assert res.status_code == 404
        assert res.get_json()["error"] == "No user with that name exists"

    def test_invite_to_organization_already_member(self, client, private_organization):
        """POST returns 400 if the user is already a member of the organization."""
        invite_res = client.post(
            f"/api/orgs/{private_organization}/invitations",
            json={"username": client.get("/api/profile").get_json()["username"]},
        )
        assert invite_res.status_code == 409
        assert (
            invite_res.get_json()["error"]
            == "This user is already a member of the organization"
        )

    def test_invite_to_public_organization_rejected(self, client, test_organization):
        """POST returns 400 if the organization is publicly accessible."""
        res = client.post(
            f"/api/orgs/{test_organization}/invitations",
            json={"username": "s7_member"},
        )
        assert res.status_code == 400

    def test_invite_duplicate_pending(
        self, client, member_client, private_organization
    ):
        """POST returns 409 if the user already has a pending invitation."""
        username = member_client.get("/api/profile").get_json()["username"]
        endpoint = f"/api/orgs/{private_organization}/invitations"
        assert client.post(endpoint, json={"username": username}).status_code == 201
        res = client.post(endpoint, json={"username": username})
        assert res.status_code == 409


class TestOrganizationInvitations:
    def test_pending_list_and_accept(self, client, member_client, private_organization):
        """User can see pending invitations and accept one."""
        username = member_client.get("/api/profile").get_json()["username"]
        created = client.post(
            f"/api/orgs/{private_organization}/invitations",
            json={"username": username},
        ).get_json()
        pending = member_client.get("/api/orgs/invitations/pending")
        assert pending.status_code == 200
        assert (
            pending.get_json()["invitations"][0]["organization_id"]
            == private_organization
        )

        response = member_client.patch(
            f"/api/orgs/invitations/{created['id']}",
            json={"status": "accepted"},
        )
        assert response.status_code == 200
        assert member_client.get(f"/api/orgs/{private_organization}").status_code == 200

    def test_decline_invitation(self, client, member_client, private_organization):
        """User can decline an invitation to join an organization."""
        username = member_client.get("/api/profile").get_json()["username"]
        created = client.post(
            f"/api/orgs/{private_organization}/invitations",
            json={"username": username},
        ).get_json()
        response = member_client.patch(
            f"/api/orgs/invitations/{created['id']}",
            json={"status": "declined"},
        )
        assert response.status_code == 200

    def test_invitation_errors(
        self, client, diff_client, member_client, private_organization
    ):
        """Test various error cases for organization invitations."""
        assert client.get("/api/orgs/invitations/pending").status_code == 200
        assert (
            client.patch(
                "/api/orgs/invitations/999999", json={"status": "accepted"}
            ).status_code
            == 404
        )

        username = member_client.get("/api/profile").get_json()["username"]
        created = client.post(
            f"/api/orgs/{private_organization}/invitations",
            json={"username": username},
        ).get_json()
        assert (
            diff_client.patch(
                f"/api/orgs/invitations/{created['id']}", json={"status": "accepted"}
            ).status_code
            == 403
        )
        assert (
            member_client.patch(
                f"/api/orgs/invitations/{created['id']}", json={"status": "invalid"}
            ).status_code
            == 400
        )
        assert (
            member_client.patch(
                f"/api/orgs/invitations/{created['id']}", json={"status": "accepted"}
            ).status_code
            == 200
        )
        assert (
            member_client.patch(
                f"/api/orgs/invitations/{created['id']}", json={"status": "declined"}
            ).status_code
            == 409
        )

    def test_accept_invitation_when_full(
        self, client, member_client, diff_client, private_organization
    ):
        """Test that accepting an invitation fails if the organization is full."""
        member_username = member_client.get("/api/profile").get_json()["username"]
        first = client.post(
            f"/api/orgs/{private_organization}/invitations",
            json={"username": member_username},
        ).get_json()
        assert (
            member_client.patch(
                f"/api/orgs/invitations/{first['id']}", json={"status": "accepted"}
            ).status_code
            == 200
        )

        diff_username = diff_client.get("/api/profile").get_json()["username"]
        second = client.post(
            f"/api/orgs/{private_organization}/invitations",
            json={"username": diff_username},
        ).get_json()
        assert (
            diff_client.patch(
                f"/api/orgs/invitations/{second['id']}", json={"status": "accepted"}
            ).status_code
            == 409
        )
