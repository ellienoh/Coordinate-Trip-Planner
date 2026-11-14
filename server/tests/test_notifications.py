"""Tests for notifications"""


class TestCreateNotif:
    def test_create_notif_success(self, client, test_user):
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
