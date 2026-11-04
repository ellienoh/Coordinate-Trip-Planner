"""Tests for blocking users and direct-message privacy."""

import pytest
from sqlalchemy import delete, or_

from extensions import db as _db
from models.friend_request import FriendRequest

OWNER = "s7_owner"
DIFF = "s7_diff"
THIRD = "s7_invitee_c"


@pytest.fixture(autouse=True)
def clean_friend_requests(app):
    """Friend requests are stored by username, so clear them around each test."""
    names = [OWNER, DIFF, THIRD]

    def clear():
        with app.app_context():
            _db.session.execute(
                delete(FriendRequest).where(
                    or_(
                        FriendRequest.requester_username.in_(names),
                        FriendRequest.requestee_username.in_(names),
                    )
                )
            )
            _db.session.commit()

    clear()
    yield
    clear()


def _block(c, username):
    return c.post("/api/blocks", json={"username": username})


def _befriend(asker, other, other_username):
    """Send a friend request from asker to other, and accept it."""
    res = asker.post(
        "/api/friend-requests", json={"requestee_username": other_username}
    )
    assert res.status_code == 201, res.get_json()
    request_id = res.get_json()["id"]
    res = other.patch(f"/api/friend-requests/{request_id}", json={"action": "accept"})
    assert res.status_code == 200, res.get_json()


def _set_dm(c, value):
    res = c.patch("/api/profile", json={"dm_privacy": value})
    assert res.status_code == 200, res.get_json()


def _can_message(sender, recipient_username):
    res = sender.get(f"/api/users/{recipient_username}/can-message")
    assert res.status_code == 200, res.get_json()
    return res.get_json()["allowed"]


# ---------------------------------------------------------------------------
# Blocking and unblocking
# ---------------------------------------------------------------------------


def test_blocking_requires_login(logged_out_client):
    assert _block(logged_out_client, DIFF).status_code == 401
    assert logged_out_client.get("/api/blocks").status_code == 401


def test_block_adds_user_to_list(client, diff_client):
    assert _block(client, DIFF).status_code == 201
    blocked = client.get("/api/blocks").get_json()["blocked"]
    assert [u["username"] for u in blocked] == [DIFF]


def test_block_twice_is_fine(client, diff_client):
    assert _block(client, DIFF).status_code == 201
    assert _block(client, DIFF).status_code == 200
    assert len(client.get("/api/blocks").get_json()["blocked"]) == 1


def test_cannot_block_yourself(client):
    assert _block(client, OWNER).status_code == 400


def test_block_unknown_user(client):
    assert _block(client, "no_such_user_xyz").status_code == 404


def test_block_needs_username(client):
    assert client.post("/api/blocks", json={}).status_code == 400


def test_unblock_removes_user_from_list(client, diff_client):
    _block(client, DIFF)
    assert client.delete(f"/api/blocks/{DIFF}").status_code == 200
    assert client.get("/api/blocks").get_json()["blocked"] == []


def test_unblock_when_not_blocked(client, diff_client):
    assert client.delete(f"/api/blocks/{DIFF}").status_code == 404


def test_block_list_is_private_to_each_user(client, diff_client):
    _block(client, DIFF)
    assert diff_client.get("/api/blocks").get_json()["blocked"] == []


def test_blocking_removes_friendship(client, diff_client):
    _befriend(client, diff_client, DIFF)
    assert len(client.get("/api/friends").get_json()["friends"]) == 1
    _block(client, DIFF)
    assert client.get("/api/friends").get_json()["friends"] == []


# ---------------------------------------------------------------------------
# Blocked users cannot send friend requests or trip invitations
# ---------------------------------------------------------------------------


def test_blocked_user_cannot_send_friend_request(client, diff_client):
    _block(client, DIFF)
    res = diff_client.post("/api/friend-requests", json={"requestee_username": OWNER})
    assert res.status_code == 403


def test_blocker_cannot_send_friend_request_either(client, diff_client):
    _block(client, DIFF)
    res = client.post("/api/friend-requests", json={"requestee_username": DIFF})
    assert res.status_code == 403


def test_blocked_user_sees_blocked_by_message(client, diff_client):
    _block(client, DIFF)
    res = diff_client.post("/api/friend-requests", json={"requestee_username": OWNER})
    assert res.get_json()["error"] == "You have been blocked by this user."


def test_blocker_sees_you_blocked_message(client, diff_client):
    _block(client, DIFF)
    res = client.post("/api/friend-requests", json={"requestee_username": DIFF})
    assert "You have blocked this user" in res.get_json()["error"]


def test_friend_request_works_again_after_unblock(client, diff_client):
    _block(client, DIFF)
    client.delete(f"/api/blocks/{DIFF}")
    res = diff_client.post("/api/friend-requests", json={"requestee_username": OWNER})
    assert res.status_code == 201


def test_blocked_user_cannot_be_invited_to_trip(client, diff_client, test_trip):
    _block(diff_client, OWNER)
    res = client.post(f"/api/trips/{test_trip}/invitations", json={"username": DIFF})
    assert res.status_code == 403


def test_trip_invitation_works_again_after_unblock(client, diff_client, test_trip):
    _block(diff_client, OWNER)
    diff_client.delete(f"/api/blocks/{OWNER}")
    res = client.post(f"/api/trips/{test_trip}/invitations", json={"username": DIFF})
    assert res.status_code == 201


def _pending_invitations(c):
    return c.get("/api/trips/invitations/pending").get_json()["invitations"]


def test_blocking_cancels_invitation_you_received(client, diff_client, test_trip):
    # The owner invites diff, then diff blocks the owner
    client.post(f"/api/trips/{test_trip}/invitations", json={"username": DIFF})
    assert len(_pending_invitations(diff_client)) == 1
    _block(diff_client, OWNER)
    assert _pending_invitations(diff_client) == []


def test_blocking_cancels_invitation_you_sent(client, diff_client, test_trip):
    # The owner invites diff, then the owner blocks diff
    client.post(f"/api/trips/{test_trip}/invitations", json={"username": DIFF})
    _block(client, DIFF)
    assert _pending_invitations(diff_client) == []


# ---------------------------------------------------------------------------
# Direct-message privacy setting
# ---------------------------------------------------------------------------


def test_dm_privacy_defaults_to_anyone(client):
    assert client.get("/api/profile").get_json()["dm_privacy"] == "anyone"


def test_dm_privacy_is_saved(client):
    _set_dm(client, "friends")
    assert client.get("/api/profile").get_json()["dm_privacy"] == "friends"


def test_dm_privacy_rejects_bad_value(client):
    res = client.patch("/api/profile", json={"dm_privacy": "everyone"})
    assert res.status_code == 400


# ---------------------------------------------------------------------------
# Who may send a direct message
# ---------------------------------------------------------------------------


def test_anyone_can_message_when_set_to_anyone(client, diff_client):
    _set_dm(client, "anyone")
    assert _can_message(diff_client, OWNER) is True


def test_nobody_can_message_when_set_to_nobody(client, diff_client):
    _set_dm(client, "nobody")
    assert _can_message(diff_client, OWNER) is False


def test_friends_setting_only_allows_friends(client, diff_client):
    _set_dm(client, "friends")
    assert _can_message(diff_client, OWNER) is False
    _befriend(client, diff_client, DIFF)
    assert _can_message(diff_client, OWNER) is True


def test_mutual_friends_setting_allows_friends_of_friends(
    client, diff_client, invitee_client
):
    third_client, _ = invitee_client
    _set_dm(client, "mutual_friends")
    # Strangers are not allowed
    assert _can_message(diff_client, OWNER) is False
    # The third user is friends with both, so they share a friend
    _befriend(client, third_client, THIRD)
    _befriend(diff_client, third_client, THIRD)
    assert _can_message(diff_client, OWNER) is True


def test_mutual_friends_setting_allows_direct_friends(client, diff_client):
    _set_dm(client, "mutual_friends")
    _befriend(client, diff_client, DIFF)
    assert _can_message(diff_client, OWNER) is True


def test_block_beats_anyone_setting(client, diff_client):
    _set_dm(client, "anyone")
    _block(client, DIFF)
    assert _can_message(diff_client, OWNER) is False


def test_message_allowed_again_after_unblock(client, diff_client):
    _set_dm(client, "anyone")
    _block(client, DIFF)
    client.delete(f"/api/blocks/{DIFF}")
    assert _can_message(diff_client, OWNER) is True


def test_can_message_unknown_user(client):
    assert client.get("/api/users/no_such_user_xyz/can-message").status_code == 404


def test_cannot_invite_blocked_user_to_org(client, diff_client, test_organization):
    _block(client, DIFF)
    res = client.post(f"/api/orgs/{test_organization}/invite", json={"username": DIFF})
    assert res.status_code == 403


def test_cannot_invite_user_who_blocked_you_to_org(
    client, diff_client, test_organization
):
    _block(diff_client, OWNER)
    res = client.post(f"/api/orgs/{test_organization}/invite", json={"username": DIFF})
    assert res.status_code == 403
    assert "blocked" in res.get_json()["error"].lower()


def test_blocking_removes_pending_org_invitation(
    client, diff_client, test_organization
):
    client.post(f"/api/orgs/{test_organization}/invite", json={"username": DIFF})
    _block(diff_client, OWNER)
    assert diff_client.get("/api/orgs/my_invitations").get_json()["invitations"] == []
    res = diff_client.post(f"/api/orgs/{test_organization}/accept_invite")
    assert res.status_code == 400
