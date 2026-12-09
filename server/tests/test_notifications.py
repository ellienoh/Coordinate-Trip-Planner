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


class TestReadNotif:
    def test_read_notif_success(self, client, test_notif):
        """Return 200 and change the status of is_read"""
        res = client.put(f"/api/notifs/{test_notif}/read")
        assert res.status_code == 200
        data = res.get_json()
        assert data["is_read"] is True

    def test_read_notif_logged_out(self, logged_out_client, test_notif):
        """Return 401 if user not logged out"""
        res = logged_out_client.put(f"/api/notifs/{test_notif}/read")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_read_notif_not_same_user(self, diff_client, test_notif):
        """Return 403 if user does not own the notification"""
        res = diff_client.put(f"/api/notifs/{test_notif}/read")
        assert res.status_code == 403
        assert res.get_json()["error"] == "Permission denied"

    def test_read_notif_not_found(self, client):
        """Return 404 if notification doesn't exist"""
        res = client.put("/api/notifs/999999/read")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Notification not found"

    def test_read_notif_already_read(self, client, test_notif):
        """Return 400 if notication already read"""
        res = client.put(f"/api/notifs/{test_notif}/read")
        assert res.status_code == 200
        res = client.put(f"/api/notifs/{test_notif}/read")
        assert res.status_code == 400
        assert res.get_json()["error"] == "Already read"


class TestGetNotif:
    def test_get_notif_success(self, client, test_notif):
        """Return 200 and the specified notification"""
        res = client.get(f"/api/notifs/{test_notif}")
        assert res.status_code == 200
        data = res.get_json()
        assert data["id"] == test_notif

    def test_get_notif_logged_out(self, logged_out_client, test_notif):
        """Return 401 if logged out"""
        res = logged_out_client.get(f"/api/notifs/{test_notif}")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_get_notif_not_found(self, client):
        """Return 404 if notification doesn't exist"""
        res = client.get("/api/notifs/999999")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Notification not found"

    def test_get_notif_not_same_user(self, diff_client, test_notif):
        """Return 403 if user doesn't own the notification"""
        res = diff_client.get(f"/api/notifs/{test_notif}")
        assert res.status_code == 403
        assert res.get_json()["error"] == "Permission denied"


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

    def test_list_my_notifs_descending_order(self, client, app):
        """not_read and read lists are each returned newest-first."""
        from datetime import datetime, timezone

        from extensions import db as _db
        from models import Notification

        user_id = client.get("/api/auth/me").get_json()["id"]
        timestamps = [
            datetime(2020, 1, 1, tzinfo=timezone.utc),
            datetime(2021, 6, 15, tzinfo=timezone.utc),
            datetime(2022, 12, 31, tzinfo=timezone.utc),
        ]
        with app.app_context():
            for t in timestamps:
                _db.session.add(
                    Notification(
                        user_id=user_id,
                        message=f"notif-{t.year}",
                        is_read=False,
                        created_at=t,
                    )
                )
            _db.session.commit()

        data = client.get("/api/notifs").get_json()
        # Parse Flask's RFC-2822 / HTTP-date strings before comparing chronologically
        from email.utils import parsedate_to_datetime

        returned = [parsedate_to_datetime(n["created_at"]) for n in data["not_read"]]
        assert returned == sorted(returned, reverse=True)


class TestDeleteAllMyNotifs:
    def test_delete_all_my_notifs_success(self, client):
        """Return 200 and successfully delete all notifications from user"""
        res = client.delete("/api/notifs")
        assert res.status_code == 200
        data = res.get_json()
        assert data["success"] is True
        res = client.get("/api/notifs")
        assert res.status_code == 200
        data = res.get_json()
        assert data["read"] == []
        assert data["not_read"] == []

    def test_delete_all_my_notifs_logged_out(self, logged_out_client):
        """Return 401 if logged out"""
        res = logged_out_client.delete("/api/notifs")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"


class TestReadAllMyNotifs:
    def test_read_all_my_notifs_success(self, client):
        """Return 200 and all user's notifications are read"""
        res = client.put("/api/notifs/read_all")
        assert res.status_code == 200
        assert res.get_json()["success"] is True
        res = client.get("/api/notifs")
        assert res.status_code == 200
        data = res.get_json()
        assert data["not_read"] == []

    def test_read_all_my_notifs_logged_out(self, logged_out_client):
        """Return 401 if logged out"""
        res = logged_out_client.put("/api/notifs/read_all")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"
