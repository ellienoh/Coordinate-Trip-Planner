"""Tests for Story 36a: chat tokens, starting direct messages, and freezing on block.

Stream is never called. The `stream` fixture swaps the Stream client for a mock,
and `freeze_calls` records what the block routes ask set_dm_frozen to do.
"""

from unittest.mock import MagicMock

import pytest
from sqlalchemy import delete, or_

from extensions import db as _db
from models import FriendRequest
from tests.conftest import _delete_test_user, _signup_test_user

SENDER = "s36_sender"
RECIPIENT = "s36_recipient"


def _delete_chat_user(app, username):
    """Delete a test user plus their friend requests, which are keyed by username."""
    with app.app_context():
        _db.session.execute(
            delete(FriendRequest).where(
                or_(
                    FriendRequest.requester_username == username,
                    FriendRequest.requestee_username == username,
                )
            )
        )
        _db.session.commit()
    _delete_test_user(app, username)


def _make_friends(app, username_a, username_b):
    """Insert an accepted friendship between two users."""
    with app.app_context():
        _db.session.add(
            FriendRequest(
                requester_username=username_a,
                requestee_username=username_b,
                status="accepted",
            )
        )
        _db.session.commit()


def _set_dm_privacy(client, value):
    res = client.patch("/api/profile", json={"dm_privacy": value})
    assert res.status_code == 200, res.get_json()


# ===========================================================================
# Fixtures
# ===========================================================================


@pytest.fixture()
def stream(monkeypatch):
    """Replace the Stream client with a mock so no real API calls are made."""
    fake = MagicMock()
    fake.create_token.return_value = "fake-token"
    fake.query_channels.return_value = {"channels": []}
    fake.channel.return_value.create.return_value = {
        "channel": {"id": "dm123", "cid": "messaging:dm123"}
    }
    monkeypatch.setattr("routes.chat.get_chat", lambda: fake)
    monkeypatch.setenv("STREAM_API_KEY", "test-key")
    return fake


@pytest.fixture()
def freeze_calls(monkeypatch):
    """Record every set_dm_frozen call made by the block routes."""
    calls = []
    monkeypatch.setattr(
        "routes.blocks.set_dm_frozen",
        lambda a, b, frozen: calls.append((a, b, frozen)),
    )
    return calls


@pytest.fixture()
def sender(app):
    """Logged-in user who starts conversations. Yields (client, user dict)."""
    _delete_chat_user(app, SENDER)
    c = app.test_client()
    data = _signup_test_user(c, SENDER, "s36sender@coord.test", "S36 Sender")
    yield c, data
    _delete_chat_user(app, SENDER)


@pytest.fixture()
def recipient(app):
    """Logged-in user who receives messages. Yields (client, user dict)."""
    _delete_chat_user(app, RECIPIENT)
    c = app.test_client()
    data = _signup_test_user(c, RECIPIENT, "s36recipient@coord.test", "S36 Recipient")
    yield c, data
    _delete_chat_user(app, RECIPIENT)


# ===========================================================================
# Chat token
# ===========================================================================


class TestChatToken:
    def test_token_logged_out(self, logged_out_client, stream):
        """GET /api/chat/token returns 401 if the user is not logged in."""
        res = logged_out_client.get("/api/chat/token")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"
        stream.create_token.assert_not_called()

    def test_token_success(self, sender, stream):
        """Returns the API key, a token, and the user's Stream identity."""
        c, me = sender
        res = c.get("/api/chat/token")
        assert res.status_code == 200
        data = res.get_json()
        assert data["api_key"] == "test-key"
        assert data["token"] == "fake-token"
        assert data["user_id"] == str(me["id"])
        assert data["name"] == me["display_name"]

    def test_token_syncs_user_to_stream(self, sender, stream):
        """The logged-in user is upserted to Stream with their id and display name."""
        c, me = sender
        c.get("/api/chat/token")
        stream.upsert_user.assert_called_once_with(
            {"id": str(me["id"]), "name": me["display_name"]}
        )
        stream.create_token.assert_called_once_with(str(me["id"]))


# ===========================================================================
# Starting a direct conversation
# ===========================================================================


class TestStartDirectMessage:
    def test_dm_logged_out(self, logged_out_client, recipient, stream):
        """POST /api/chat/dm/<id> returns 401 if the user is not logged in."""
        _, other = recipient
        res = logged_out_client.post(f"/api/chat/dm/{other['id']}")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"

    def test_dm_user_not_found(self, sender, stream):
        """Messaging a user id that doesn't exist returns 404."""
        c, _ = sender
        res = c.post("/api/chat/dm/999999999")
        assert res.status_code == 404
        assert res.get_json()["error"] == "User not found."
        stream.channel.assert_not_called()

    def test_dm_invalid_id(self, sender, stream):
        """A non-integer user id returns 404."""
        c, _ = sender
        res = c.post("/api/chat/dm/abc")
        assert res.status_code == 404

    def test_dm_self(self, sender, stream):
        """Users cannot start a conversation with themselves."""
        c, me = sender
        res = c.post(f"/api/chat/dm/{me['id']}")
        assert res.status_code == 403
        assert res.get_json()["error"] == "You can't message yourself."
        stream.channel.assert_not_called()

    def test_dm_success(self, sender, recipient, stream):
        """An allowed DM returns the channel id and cid with 200."""
        c, _ = sender
        other_c, other = recipient
        _set_dm_privacy(other_c, "anyone")

        res = c.post(f"/api/chat/dm/{other['id']}")
        assert res.status_code == 200
        assert res.get_json() == {"channel_id": "dm123", "cid": "messaging:dm123"}

    def test_dm_channel_has_exactly_both_members(self, sender, recipient, stream):
        """The Stream channel is created server-side with only the two users."""
        c, me = sender
        other_c, other = recipient
        _set_dm_privacy(other_c, "anyone")

        c.post(f"/api/chat/dm/{other['id']}")

        _, kwargs = stream.channel.call_args
        assert sorted(kwargs["data"]["members"]) == sorted(
            [str(me["id"]), str(other["id"])]
        )
        stream.channel.return_value.create.assert_called_once_with(str(me["id"]))

    def test_dm_recipient_accepts_nobody(self, sender, recipient, stream):
        """A recipient with dm_privacy 'nobody' cannot be messaged."""
        c, _ = sender
        other_c, other = recipient
        _set_dm_privacy(other_c, "nobody")

        res = c.post(f"/api/chat/dm/{other['id']}")
        assert res.status_code == 403
        assert res.get_json()["error"] == "This user is not accepting messages."
        stream.channel.assert_not_called()

    def test_dm_friends_only_rejects_non_friend(self, sender, recipient, stream):
        """A friends-only recipient rejects users who aren't their friend."""
        c, _ = sender
        other_c, other = recipient
        _set_dm_privacy(other_c, "friends")

        res = c.post(f"/api/chat/dm/{other['id']}")
        assert res.status_code == 403
        assert (
            res.get_json()["error"] == "This user only accepts messages from friends."
        )

    def test_dm_friends_only_allows_friend(self, app, sender, recipient, stream):
        """A friends-only recipient accepts messages from a friend."""
        c, _ = sender
        other_c, other = recipient
        _set_dm_privacy(other_c, "friends")
        _make_friends(app, SENDER, RECIPIENT)

        res = c.post(f"/api/chat/dm/{other['id']}")
        assert res.status_code == 200

    def test_dm_blocked_by_recipient(self, sender, recipient, stream, freeze_calls):
        """A user cannot message someone who has blocked them."""
        c, _ = sender
        other_c, other = recipient
        _set_dm_privacy(other_c, "anyone")
        other_c.post("/api/blocks", json={"username": SENDER})

        res = c.post(f"/api/chat/dm/{other['id']}")
        assert res.status_code == 403
        assert res.get_json()["error"] == "You have been blocked by this user."
        stream.channel.assert_not_called()

    def test_dm_recipient_blocked_by_sender(
        self, sender, recipient, stream, freeze_calls
    ):
        """A user cannot message someone they have blocked."""
        c, _ = sender
        other_c, other = recipient
        _set_dm_privacy(other_c, "anyone")
        c.post("/api/blocks", json={"username": RECIPIENT})

        res = c.post(f"/api/chat/dm/{other['id']}")
        assert res.status_code == 403
        assert res.get_json()["error"] == (
            "You have blocked this user. Unblock them to interact."
        )
        stream.channel.assert_not_called()


# ===========================================================================
# Starting an organization group conversation
# ===========================================================================


class TestStartOrganizationChat:
    def test_org_chat_logged_out(self, logged_out_client, open_organization, stream):
        res = logged_out_client.post(f"/api/chat/org_chat/{open_organization}")
        assert res.status_code == 401
        assert res.get_json()["error"] == "Authentication required"
        stream.channel.assert_not_called()

    def test_org_chat_requires_membership(
        self, member_client, open_organization, stream
    ):
        res = member_client.post(f"/api/chat/org_chat/{open_organization}")
        assert res.status_code == 403
        assert res.get_json()["error"] == "Only organizers or owner have permission"
        stream.channel.assert_not_called()

    def test_org_chat_success_includes_all_members(
        self, client, member_client, open_organization, stream
    ):
        joined = member_client.post(f"/api/orgs/{open_organization}/join")
        assert joined.status_code == 200, joined.get_json()
        owner = client.get("/api/auth/me").get_json()
        member = member_client.get("/api/auth/me").get_json()

        res = client.post(f"/api/chat/org_chat/{open_organization}")

        assert res.status_code == 200
        assert res.get_json() == {
            "channel_id": "dm123",
            "cid": "messaging:dm123",
        }
        channel_type, channel_id = stream.channel.call_args.args
        channel_data = stream.channel.call_args.kwargs["data"]
        assert channel_type == "messaging"
        assert channel_id == f"org-{open_organization}"
        assert channel_data["name"] == "Story7 Test Organization"
        assert set(channel_data["members"]) == {str(owner["id"]), str(member["id"])}
        stream.channel.return_value.create.assert_called_once_with(str(owner["id"]))
        stream.channel.return_value.update.assert_called_once_with(
            {"name": "Story7 Test Organization"}
        )
        assert {call.args[0]["id"] for call in stream.upsert_user.call_args_list} == {
            str(owner["id"]),
            str(member["id"]),
        }


class TestOrganizationChatMembership:
    def test_add_member_requires_organization_membership(
        self, client, diff_client, open_organization, stream
    ):
        user = diff_client.get("/api/auth/me").get_json()

        res = client.post(
            f"/api/chat/org_chat/{open_organization}/members/{user['id']}"
        )

        assert res.status_code == 400
        assert res.get_json()["error"] == "User is not a member of this organization."
        stream.query_channels.assert_not_called()

    def test_add_member_to_org_chat(
        self, client, member_client, open_organization, stream
    ):
        member_client.post(f"/api/orgs/{open_organization}/join")
        member = member_client.get("/api/auth/me").get_json()
        stream.query_channels.return_value = {
            "channels": [{"channel": {"id": f"org-{open_organization}"}}]
        }

        res = client.post(
            f"/api/chat/org_chat/{open_organization}/members/{member['id']}"
        )

        assert res.status_code == 200
        stream.channel.return_value.add_members.assert_called_once_with(
            [str(member["id"])]
        )

    def test_remove_member_from_org_chat(
        self, client, member_client, open_organization, stream
    ):
        member_client.post(f"/api/orgs/{open_organization}/join")
        member = member_client.get("/api/auth/me").get_json()
        stream.query_channels.return_value = {
            "channels": [{"channel": {"id": f"org-{open_organization}"}}]
        }

        res = client.delete(
            f"/api/chat/org_chat/{open_organization}/members/{member['id']}"
        )

        assert res.status_code == 200
        stream.channel.return_value.remove_members.assert_called_once_with(
            [str(member["id"])]
        )
        organization = client.get(f"/api/orgs/{open_organization}").get_json()
        member_usernames = [item["username"] for item in organization["members"]]
        assert member["username"] in member_usernames

    def test_organization_chat_membership_syncs_on_join_and_leave(
        self, member_client, open_organization, monkeypatch
    ):
        synced = []
        monkeypatch.setattr(
            "routes.organizations.add_member_to_org_chat",
            lambda org_id, user: synced.append(("add", org_id, user.id)),
        )
        monkeypatch.setattr(
            "routes.organizations.remove_member_from_org_chat",
            lambda org_id, user_id: synced.append(("remove", org_id, user_id)),
        )
        member_id = member_client.get("/api/auth/me").get_json()["id"]

        joined = member_client.post(f"/api/orgs/{open_organization}/join")
        left = member_client.post(f"/api/orgs/{open_organization}/leave")

        assert joined.status_code == 200
        assert left.status_code == 200
        assert synced == [
            ("add", open_organization, member_id),
            ("remove", open_organization, member_id),
        ]


class TestDeleteOrganizationChat:
    def test_delete_organization_chat(self, client, open_organization, stream):
        stream.query_channels.return_value = {
            "channels": [{"channel": {"id": f"org-{open_organization}"}}]
        }

        res = client.delete(f"/api/chat/org_chat/{open_organization}")

        assert res.status_code == 200
        stream.channel.return_value.delete.assert_called_once_with(hard=True)

    def test_delete_organization_chat_requires_organizer(
        self, member_client, open_organization, stream
    ):
        res = member_client.delete(f"/api/chat/org_chat/{open_organization}")

        assert res.status_code == 403
        stream.query_channels.assert_not_called()


# ===========================================================================
# Freezing conversations on block / unblock
# ===========================================================================


class TestBlockFreezesDirectMessage:
    def test_block_freezes_dm(self, sender, recipient, stream, freeze_calls):
        """Blocking a user freezes the conversation between them."""
        c, me = sender
        _, other = recipient

        res = c.post("/api/blocks", json={"username": RECIPIENT})
        assert res.status_code == 201
        assert freeze_calls == [(me["id"], other["id"], True)]

    def test_block_twice_does_not_freeze_again(
        self, sender, recipient, stream, freeze_calls
    ):
        """Blocking an already-blocked user returns 200 and does nothing new."""
        c, _ = sender
        c.post("/api/blocks", json={"username": RECIPIENT})

        res = c.post("/api/blocks", json={"username": RECIPIENT})
        assert res.status_code == 200
        assert len(freeze_calls) == 1

    def test_unblock_unfreezes_when_allowed(
        self, sender, recipient, stream, freeze_calls
    ):
        """Unblocking reopens the conversation when both may message each other."""
        c, me = sender
        other_c, other = recipient
        _set_dm_privacy(c, "anyone")
        _set_dm_privacy(other_c, "anyone")
        c.post("/api/blocks", json={"username": RECIPIENT})

        res = c.delete(f"/api/blocks/{RECIPIENT}")
        assert res.status_code == 200
        assert freeze_calls[-1] == (me["id"], other["id"], False)

    def test_unblock_stays_frozen_when_friendship_was_required(
        self, app, sender, recipient, stream, freeze_calls
    ):
        """Blocking deletes the friendship, so a friends-only DM stays frozen."""
        c, _ = sender
        other_c, _ = recipient
        _set_dm_privacy(other_c, "friends")
        _make_friends(app, SENDER, RECIPIENT)
        c.post("/api/blocks", json={"username": RECIPIENT})

        c.delete(f"/api/blocks/{RECIPIENT}")
        assert all(frozen for _, _, frozen in freeze_calls)

    def test_unblock_stays_frozen_when_other_user_still_blocks(
        self, sender, recipient, stream, freeze_calls
    ):
        """If both users blocked each other, one unblock does not reopen the DM."""
        c, _ = sender
        other_c, _ = recipient
        _set_dm_privacy(c, "anyone")
        _set_dm_privacy(other_c, "anyone")
        c.post("/api/blocks", json={"username": RECIPIENT})
        other_c.post("/api/blocks", json={"username": SENDER})

        c.delete(f"/api/blocks/{RECIPIENT}")
        assert all(frozen for _, _, frozen in freeze_calls)
