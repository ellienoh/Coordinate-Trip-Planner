"""Tests for notifications"""


class TestCreateNotif:
    def test_create_notif_success(self, client, test_user):
        """Creates a new notification for the client with code 201"""
        res = client.post(
            "/api/notifs",
            json={
                "message": "This is a test notification!",
            },
        )
        assert res.status_code == 201
        data = res.get_json()

        assert data["message"] == "This is a test notification!"
        assert data["is_read"] is False
        assert data["created_at"] is not None
        assert data["user_id"] == test_user["id"]

    def test_create_notif_logged_out(self, logged_out_client):
        """Returns 401 if user is not logged in"""
        res = logged_out_client.post(
            "/api/notifs",
            json={
                "message": "This is a test notification!",
            },
        )
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_create_notif_missing_message(self, client):
        """Returns 400 if no message for the notif was given"""
        res = client.post(
            "/api/notifs",
            json={},
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "No notification message was given"


class TestDeleteNotif:
    def test_delete_notif_success(self, client, test_notif):
        """Return 200 and successfully delete the notification"""
        res = client.delete(f"/api/notifs/{test_notif}")
        assert res.status_code == 200
        data = res.get_json()
        assert data["success"] is True
        res = client.delete(f"/api/notifs/{test_notif}")
        assert res.status_code == 404

    def test_delete_notif_logged_out(self, logged_out_client, test_notif):
        """Return 401 if user not logged in"""
        res = logged_out_client.delete(f"/api/notifs/{test_notif}")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_delete_notif_not_found(self, client):
        """Return 404 when notification doesn't exist"""
        res = client.delete("/api/notifs/999999")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Notification not found"

    def test_delete_notif_not_same_user(self, diff_client, test_notif):
        """Return 403 if the current user does not own the notification"""
        res = diff_client.delete(f"/api/notifs/{test_notif}")
        assert res.status_code == 403
        assert res.get_json()["error"] == "Permission denied"


class TestToggleReadNotif:
    def test_toggle_read_notif_success(self, client, test_notif):
        """Return 200 and change the status of is_read"""
        res = client.put(f"/api/notifs/{test_notif}/toggle_read")
        assert res.status_code == 200
        data = res.get_json()
        assert data["success"] is True

    def test_toggle_read_notif_logged_out(self, logged_out_client, test_notif):
        """Return 401 if user not logged out"""
        res = logged_out_client.put(f"/api/notifs/{test_notif}/toggle_read")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_toggle_read_notif_not_same_user(self, diff_client, test_notif):
        """Return 403 if user does not own the notification"""
        res = diff_client.put(f"/api/notifs/{test_notif}/toggle_read")
        assert res.status_code == 403
        assert res.get_json()["error"] == "Permission denied"

    def test_toggle_read_notif_not_found(self, client):
        """Return 404 if notification doesn't exist"""
        res = client.put("/api/notifs/999999/toggle_read")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Notification not found"


class TestListMyNotifs:
    def test_list_my_notifs_success(self, client, test_notif):
        """Return 200 and the user's notifications"""
        res = client.get("/api/notifs")
        assert res.status_code == 200
        data = res.get_json()
        assert "read" in data and "not_read" in data
        read = [n["id"] for n in data["read"]]
        not_read = [n["id"] for n in data["not_read"]]
        assert test_notif in read or test_notif in not_read

    def test_list_my_notifs_logged_out(self, logged_out_client):
        """Return 401 if not logged in"""
        res = logged_out_client.get("/api/notifs")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_list_my_notifs_no_notifs(self, diff_client):
        """Return 200 for success and no notifs in read or not_read lists"""
        res = diff_client.get("/api/notifs")
        assert res.status_code == 200
        data = res.get_json()
        assert data["read"] == []
        assert data["not_read"] == []
