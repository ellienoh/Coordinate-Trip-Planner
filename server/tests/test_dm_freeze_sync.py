"""Regression tests for DM freeze synchronisation.

Verifies that the backend calls refresh_all_dms_for and refresh_dm_frozen at
the right moments.  Each test patches those functions at their call site so
that Stream is never contacted, and asserts the call was (or was not) made.
"""

from unittest.mock import patch

OWNER = "s7_owner"
DIFF = "s7_diff"


# ---------------------------------------------------------------------------
# Multi-field PATCH integrity
# ---------------------------------------------------------------------------


def test_multi_field_patch_saves_all_fields(client):
    """PATCH with dm_privacy must also persist notif_preference and
    friends_list_visibility."""
    with patch("routes.profile.refresh_all_dms_for"):
        res = client.patch(
            "/api/profile",
            json={
                "dm_privacy": "friends",
                "notif_preference": "email",
                "friends_list_visibility": "nobody",
            },
        )
    assert res.status_code == 200
    body = res.get_json()
    assert body["dm_privacy"] == "friends"
    assert body["notif_preference"] == "email"
    assert body["friends_list_visibility"] == "nobody"


# ---------------------------------------------------------------------------
# refresh_all_dms_for is called only when dm_privacy actually changes
# ---------------------------------------------------------------------------


def test_dm_privacy_change_calls_refresh_all_dms(client):
    """Changing dm_privacy must trigger a scan of existing DM channels."""
    with patch("routes.profile.refresh_all_dms_for") as mock_refresh:
        res = client.patch("/api/profile", json={"dm_privacy": "friends"})
    assert res.status_code == 200
    mock_refresh.assert_called_once()


def test_dm_privacy_no_change_skips_refresh(client):
    """Setting dm_privacy to its current value must not trigger a DM scan."""
    # Default is "anyone"; patching the same value should not call refresh.
    with patch("routes.profile.refresh_all_dms_for") as mock_refresh:
        res = client.patch("/api/profile", json={"dm_privacy": "anyone"})
    assert res.status_code == 200
    mock_refresh.assert_not_called()


# ---------------------------------------------------------------------------
# refresh_dm_frozen is called when blocking and unblocking
# ---------------------------------------------------------------------------


def test_blocking_calls_refresh_dm_frozen(client, diff_client):
    """Blocking a user must trigger a re-check of the shared DM channel."""
    with patch("routes.blocks.refresh_dm_frozen") as mock_refresh:
        res = client.post("/api/blocks", json={"username": DIFF})
    assert res.status_code == 201
    mock_refresh.assert_called_once()


def test_unblocking_calls_refresh_dm_frozen(client, diff_client):
    """Unblocking a user must trigger a re-check of the shared DM channel."""
    with patch("routes.blocks.refresh_dm_frozen"):
        client.post("/api/blocks", json={"username": DIFF})

    with patch("routes.blocks.refresh_dm_frozen") as mock_refresh:
        res = client.delete(f"/api/blocks/{DIFF}")
    assert res.status_code == 200
    mock_refresh.assert_called_once()


def test_unblock_restores_messaging_when_no_restrictions(client, diff_client):
    """After unblocking, can_send_message must return True when dm_privacy allows it."""
    with patch("routes.blocks.refresh_dm_frozen"):
        client.post("/api/blocks", json={"username": DIFF})
        assert (
            client.get(f"/api/users/{DIFF}/can-message").get_json()["allowed"] is False
        )
        client.delete(f"/api/blocks/{DIFF}")

    # With the default "anyone" dm_privacy and no active block, messaging is permitted.
    assert client.get(f"/api/users/{DIFF}/can-message").get_json()["allowed"] is True
