"""Tests for Story 36a: chat tokens, starting direct messages, and freezing on block.

Stream is never called. The `stream` fixture swaps the Stream client for a mock,
and `freeze_calls` records what the block routes ask set_dm_frozen to do.
"""

from unittest.mock import MagicMock

import pytest
from flask import g
from sqlalchemy import delete, or_

from extensions import db as _db
from models import FriendRequest, Organization, User
from routes.chat import (
    add_member_to_org_chat,
    create_extra_org_chat,
    default_org_chat,
    delete_existing_org_chat,
    get_chat,
    remove_member_from_org_chat,
    set_dm_frozen,
    sync_org_chat_role,
)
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
        "routes.chat.set_dm_frozen",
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
# Organization chat rooms
# ===========================================================================


def _channel_item(channel_id, name, member_ids, is_default=False):
    return {
        "channel": {
            "id": channel_id,
            "cid": f"messaging:{channel_id}",
            "name": name,
            "is_default": is_default,
        },
        "members": [{"user_id": member_id} for member_id in member_ids],
    }


class TestCreateExtraOrgChat:
    def test_list_chats_requires_membership(
        self, diff_client, open_organization, stream
    ):
        """Cannot open an org chat if you are not a member"""
        res = diff_client.get(f"/api/chat/org/{open_organization}/chats")
        assert res.status_code == 403
        stream.query_channels.assert_not_called()

    def test_member_lists_only_chats_they_belong_to(
        self, client, member_client, open_organization, stream
    ):
        """Can only view org chat you are a part of"""
        member_client.post(f"/api/orgs/{open_organization}/join")
        owner_id = client.get("/api/auth/me").get_json()["id"]
        member_id = member_client.get("/api/auth/me").get_json()["id"]
        stream.query_channels.return_value = {
            "channels": [
                _channel_item(
                    f"org-{open_organization}",
                    "General",
                    [str(owner_id), str(member_id)],
                    is_default=True,
                ),
                _channel_item(
                    "staff-room",
                    "Staff",
                    [str(owner_id)],
                ),
            ]
        }

        res = member_client.get(f"/api/chat/org/{open_organization}/chats")

        assert res.status_code == 200
        assert [chat["name"] for chat in res.get_json()["chats"]] == ["General"]

    def test_owner_lists_all_organization_chats(
        self, client, member_client, open_organization, stream
    ):
        """List all organization chats"""
        member_client.post(f"/api/orgs/{open_organization}/join")
        owner_id = client.get("/api/auth/me").get_json()["id"]
        member_id = member_client.get("/api/auth/me").get_json()["id"]
        stream.query_channels.return_value = {
            "channels": [
                _channel_item(
                    f"org-{open_organization}",
                    "General",
                    [str(owner_id), str(member_id)],
                    is_default=True,
                ),
                _channel_item("staff-room", "Staff", [str(owner_id)]),
            ]
        }

        res = client.get(f"/api/chat/org/{open_organization}/chats")

        assert res.status_code == 200
        assert [chat["name"] for chat in res.get_json()["chats"]] == [
            "General",
            "Staff",
        ]

    def test_create_chat_is_available_to_staff_only(
        self, client, open_organization, stream
    ):
        """"""
        owner_id = client.get("/api/auth/me").get_json()["id"]
        stream.channel.return_value.id = "org-new-room"

        res = client.post(
            f"/api/chat/org/{open_organization}/chats",
            json={"name": "Planning"},
        )

        assert res.status_code == 201
        assert res.get_json() == {
            "channel_id": "org-new-room",
            "cid": "messaging:org-new-room",
        }
        channel_data = stream.channel.call_args.kwargs["data"]
        assert set(channel_data["members"]) == {str(owner_id)}

    def test_non_staff_cannot_create_chat(
        self, member_client, open_organization, stream
    ):
        """Test non staff cannot create chat."""
        res = member_client.post(
            f"/api/chat/org/{open_organization}/chats",
            json={"name": "Planning"},
        )
        assert res.status_code == 403
        stream.channel.assert_not_called()

    def test_default_chat_cannot_be_deleted(self, client, open_organization, stream):
        """Test default chat cannot be deleted."""
        res = client.delete(
            f"/api/chat/org/{open_organization}/chats/org-{open_organization}"
        )
        assert res.status_code == 400
        stream.query_channels.assert_not_called()

    def test_non_default_chat_can_be_deleted(self, client, open_organization, stream):
        """Test non default chat can be deleted."""
        stream.query_channels.return_value = {
            "channels": [_channel_item("staff-room", "Staff", [])]
        }

        res = client.delete(f"/api/chat/org/{open_organization}/chats/staff-room")

        assert res.status_code == 200
        stream.channel.return_value.delete.assert_called_once_with(hard=True)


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


# ===========================================================================
# List organization chats
# ===========================================================================


class TestListOrganizationChats:
    def test_list_chats_logged_out(self, logged_out_client, open_organization, stream):
        """Test list chats logged out."""
        res = logged_out_client.get(f"/api/chat/org/{open_organization}/chats")
        assert res.status_code == 401

    def test_list_chats_org_not_found(self, client, stream):
        """Test list chats org not found."""
        res = client.get("/api/chat/org/999999999/chats")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Organization not found"

    def test_member_sees_custom_name_and_default_flag(
        self, client, member_client, open_organization, stream
    ):
        """Test member sees custom name and default flag."""
        member_client.post(f"/api/orgs/{open_organization}/join")
        owner_id = client.get("/api/auth/me").get_json()["id"]
        member_id = member_client.get("/api/auth/me").get_json()["id"]
        stream.query_channels.return_value = {
            "channels": [
                {
                    "channel": {
                        "id": f"org-{open_organization}",
                        "cid": f"messaging:org-{open_organization}",
                        "custom": {"name": "Custom General", "is_default": True},
                    },
                    "members": [
                        {"user_id": str(owner_id)},
                        {"user_id": str(member_id)},
                    ],
                }
            ]
        }

        res = member_client.get(f"/api/chat/org/{open_organization}/chats")

        assert res.status_code == 200
        assert res.get_json()["chats"] == [
            {
                "channel_id": f"org-{open_organization}",
                "cid": f"messaging:org-{open_organization}",
                "name": "Custom General",
                "is_default": True,
                "member_ids": [str(owner_id), str(member_id)],
                "moderator_ids": [],
            }
        ]

    def test_channel_with_missing_custom_data_gets_empty_custom(
        self, client, open_organization, stream
    ):
        """Test channel with missing custom data gets empty custom."""
        owner_id = client.get("/api/auth/me").get_json()["id"]
        stream.query_channels.return_value = {
            "channels": [
                {
                    "channel": {
                        "id": f"org-{open_organization}",
                        "cid": f"messaging:org-{open_organization}",
                        "custom": "invalid",
                    },
                    "members": [{"user_id": str(owner_id)}],
                }
            ]
        }

        res = client.get(f"/api/chat/org/{open_organization}/chats")

        assert res.status_code == 200
        assert res.get_json()["chats"][0]["name"] is None
        assert res.get_json()["chats"][0]["is_default"] is False

    def _make_full_page(self, org_id):
        return [_channel_item(f"room-{i}", f"Room {i}", ["1"]) for i in range(30)]

    def test_list_paginates_all_channel_results(
        self, client, open_organization, stream
    ):
        """Test list paginates all channel results."""
        stream.query_channels.side_effect = [
            {"channels": self._make_full_page(open_organization)},
            {"channels": []},
        ]

        res = client.get(f"/api/chat/org/{open_organization}/chats")

        assert res.status_code == 200
        assert stream.query_channels.call_count == 2
        assert stream.query_channels.call_args_list[1].kwargs["offset"] == 30


# ===========================================================================
# Create organization chats
# ===========================================================================


class TestCreateOrganizationChat:
    def test_create_org_not_found(self, client, stream):
        """Test create org not found."""
        res = client.post(
            "/api/chat/org/999999999/chats",
            json={"name": "Planning"},
        )
        assert res.status_code == 404

    def test_create_extra_org_chat_handles_missing_org_directly(
        self, app, client, stream
    ):
        """Test create extra org chat handles missing org directly."""
        with app.test_request_context(
            "/api/chat/org/999999999/chats",
            method="POST",
            json={"name": "Planning"},
        ):
            owner_id = client.get("/api/auth/me").get_json()["id"]
            g.current_user = _db.session.get(User, owner_id)
            original = create_extra_org_chat.__wrapped__.__wrapped__
            response, status = original(999999999)
            assert status == 404
            assert response.get_json()["error"] == "Organization not found"

    def test_create_chat_in_archived_org(self, app, client, open_organization, stream):
        """Test create chat in archived org."""
        with app.app_context():
            org = _db.session.get(Organization, open_organization)
            org.is_archived = True
            _db.session.commit()

        res = client.post(
            f"/api/chat/org/{open_organization}/chats",
            json={"name": "Planning"},
        )
        assert res.status_code == 403
        assert res.get_json()["error"] == "Archived organizations are view-only"
        stream.channel.assert_not_called()

    @pytest.mark.parametrize(
        "payload",
        [
            {},
            {"name": ""},
            {"name": "   "},
            {"name": "x" * 101},
        ],
    )
    def test_create_chat_rejects_invalid_name(
        self, client, open_organization, stream, payload
    ):
        """Test create chat rejects invalid name."""
        res = client.post(
            f"/api/chat/org/{open_organization}/chats",
            json=payload,
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "name is required (max 100 characters)"

    @pytest.mark.parametrize("payload", [{"member_ids": "bad"}, {"member_ids": [1]}])
    def test_create_chat_rejects_invalid_member_ids(
        self, client, open_organization, stream, payload
    ):
        """Test create chat rejects invalid member ids."""
        res = client.post(
            f"/api/chat/org/{open_organization}/chats",
            json={"name": "Planning", **payload},
        )
        assert res.status_code == 400
        assert (
            res.get_json()["error"]
            == "member_ids must all be members of this organization"
        )

    def test_create_chat_accepts_valid_member_ids(
        self, client, member_client, open_organization, stream
    ):
        """Test create chat accepts valid member ids."""
        member_client.post(f"/api/orgs/{open_organization}/join")
        member_id = member_client.get("/api/auth/me").get_json()["id"]
        owner_id = client.get("/api/auth/me").get_json()["id"]
        stream.channel.return_value.id = "org-selected-room"

        res = client.post(
            f"/api/chat/org/{open_organization}/chats",
            json={"name": "Planning", "member_ids": [member_id]},
        )

        assert res.status_code == 201
        data = stream.channel.call_args.kwargs["data"]
        assert set(data["members"]) == {str(owner_id), str(member_id)}

    def test_create_chat_default_member_ids_is_empty(
        self, client, open_organization, stream
    ):
        """Test create chat default member ids is empty."""
        owner_id = client.get("/api/auth/me").get_json()["id"]
        stream.channel.return_value.id = "org-owner-room"

        res = client.post(
            f"/api/chat/org/{open_organization}/chats",
            json={"name": "Planning"},
        )

        assert res.status_code == 201
        assert set(stream.channel.call_args.kwargs["data"]["members"]) == {
            str(owner_id)
        }


# ===========================================================================
# Rename organization chats
# ===========================================================================


class TestRenameOrganizationChat:
    def test_rename_chat_success(self, client, open_organization, stream):
        """Test rename chat success."""
        stream.query_channels.return_value = {
            "channels": [_channel_item("room-1", "Old Name", [])]
        }

        res = client.patch(
            f"/api/chat/org/{open_organization}/chats/room-1",
            json={"name": "New Name"},
        )

        assert res.status_code == 200
        assert res.get_json() == {"success": True}
        stream.channel.return_value.update_partial.assert_called_once_with(
            to_set={"name": "New Name"}
        )

    def test_rename_chat_not_found(self, client, open_organization, stream):
        """Test rename chat not found."""
        stream.query_channels.return_value = {"channels": []}
        res = client.patch(
            f"/api/chat/org/{open_organization}/chats/missing",
            json={"name": "New Name"},
        )
        assert res.status_code == 404
        assert res.get_json()["error"] == "Chat not found"

    @pytest.mark.parametrize(
        "payload",
        [{}, {"name": ""}, {"name": " "}, {"name": "x" * 101}],
    )
    def test_rename_chat_rejects_invalid_name(
        self, client, open_organization, stream, payload
    ):
        """Test rename chat rejects invalid name."""
        stream.query_channels.return_value = {
            "channels": [_channel_item("room-1", "Old Name", [])]
        }
        res = client.patch(
            f"/api/chat/org/{open_organization}/chats/room-1",
            json=payload,
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "name is required (max 100 characters)"


# ===========================================================================
# Delete organization chats
# ===========================================================================


class TestDeleteOrganizationChat:
    def test_delete_chat_not_found(self, client, open_organization, stream):
        """Test delete chat not found."""
        stream.query_channels.return_value = {"channels": []}
        res = client.delete(f"/api/chat/org/{open_organization}/chats/missing")
        assert res.status_code == 404
        assert res.get_json()["error"] == "Chat not found."

    def test_delete_chat_non_staff_forbidden(
        self, member_client, open_organization, stream
    ):
        """Test delete chat non staff forbidden."""
        member_client.post(f"/api/orgs/{open_organization}/join")
        res = member_client.delete(f"/api/chat/org/{open_organization}/chats/room-1")
        assert res.status_code == 403
        stream.query_channels.assert_not_called()


# ===========================================================================
# Add and remove organization chat members
# ===========================================================================


class TestOrganizationChatMembers:
    def test_add_member_success(self, client, member_client, open_organization, stream):
        """Test add member success."""
        member_client.post(f"/api/orgs/{open_organization}/join")
        member_id = member_client.get("/api/auth/me").get_json()["id"]
        stream.query_channels.return_value = {
            "channels": [_channel_item("room-1", "Planning", [])]
        }

        res = client.post(
            f"/api/chat/org/{open_organization}/chats/room-1/members/{member_id}"
        )

        assert res.status_code == 200
        assert res.get_json() == {"success": True}
        stream.upsert_user.assert_called_with(
            {"id": str(member_id), "name": "S7 Member"}
        )
        stream.channel.return_value.add_members.assert_called_once_with(
            [str(member_id)]
        )

    def test_add_member_user_not_found(self, client, open_organization, stream):
        """Test add member user not found."""
        res = client.post(
            f"/api/chat/org/{open_organization}/chats/room-1/members/999999999"
        )
        assert res.status_code == 400
        assert res.get_json()["error"] == "User is not a member of this organization"

    def test_add_member_non_member(
        self, client, diff_client, open_organization, stream
    ):
        """Test add member non member."""
        diff_id = diff_client.get("/api/auth/me").get_json()["id"]
        res = client.post(
            f"/api/chat/org/{open_organization}/chats/room-1/members/{diff_id}"
        )
        assert res.status_code == 400

    def test_add_member_chat_not_found(
        self, client, member_client, open_organization, stream
    ):
        """Test add member chat not found."""
        member_client.post(f"/api/orgs/{open_organization}/join")
        member_id = member_client.get("/api/auth/me").get_json()["id"]
        stream.query_channels.return_value = {"channels": []}

        res = client.post(
            f"/api/chat/org/{open_organization}/chats/missing/members/{member_id}"
        )
        assert res.status_code == 404
        assert res.get_json()["error"] == "Chat not found"

    def test_remove_member_success(
        self, client, member_client, open_organization, stream
    ):
        """Test remove member success."""
        member_client.post(f"/api/orgs/{open_organization}/join")
        member_id = member_client.get("/api/auth/me").get_json()["id"]
        stream.query_channels.return_value = {
            "channels": [_channel_item("room-1", "Planning", [])]
        }

        res = client.delete(
            f"/api/chat/org/{open_organization}/chats/room-1/members/{member_id}"
        )

        assert res.status_code == 200
        stream.channel.return_value.remove_members.assert_called_once_with(
            [str(member_id)]
        )

    def test_remove_member_from_default_chat_forbidden(
        self, client, open_organization, stream
    ):
        """Test remove member from default chat forbidden."""
        res = client.delete(
            f"/api/chat/org/{open_organization}/chats/"
            f"org-{open_organization}/members/123"
        )
        assert res.status_code == 400
        assert "Remove user from the organization" in res.get_json()["error"]

    def test_remove_owner_forbidden(self, client, open_organization, stream):
        """Test remove owner forbidden."""
        owner_id = client.get("/api/auth/me").get_json()["id"]
        res = client.delete(
            f"/api/chat/org/{open_organization}/chats/room-1/members/{owner_id}"
        )
        assert res.status_code == 400
        assert (
            res.get_json()["error"]
            == "Owner and organizers can't be removed from chats"
        )

    def test_remove_member_chat_not_found(
        self, client, member_client, open_organization, stream
    ):
        """Test remove member chat not found."""
        member_client.post(f"/api/orgs/{open_organization}/join")
        member_id = member_client.get("/api/auth/me").get_json()["id"]
        stream.query_channels.return_value = {"channels": []}

        res = client.delete(
            f"/api/chat/org/{open_organization}/chats/missing/members/{member_id}"
        )
        assert res.status_code == 404
        assert res.get_json()["error"] == "Chat not found"

    def test_remove_organizer_forbidden(
        self, client, member_client, open_organization, stream
    ):
        """Test remove organizer forbidden."""
        member_client.post(f"/api/orgs/{open_organization}/join")
        member_id = member_client.get("/api/auth/me").get_json()["id"]
        res = client.post(f"/api/orgs/{open_organization}/promote/{member_id}")
        assert res.status_code == 200

        res = client.delete(
            f"/api/chat/org/{open_organization}/chats/room-1/members/{member_id}"
        )
        assert res.status_code == 400


# ===========================================================================
# Delete organization chat messages
# ===========================================================================


class TestDeleteOrganizationChatMessage:
    def test_delete_message_success(self, client, open_organization, stream):
        """Test delete message success."""
        channel_id = "room-1"
        stream.query_channels.return_value = {
            "channels": [_channel_item(channel_id, "Planning", [])]
        }
        stream.get_message.return_value = {
            "message": {"cid": f"messaging:{channel_id}"}
        }

        res = client.delete(
            f"/api/chat/org/{open_organization}/chats/{channel_id}/messages/msg-1"
        )

        assert res.status_code == 200
        assert res.get_json() == {"success": True}
        stream.delete_message.assert_called_once_with("msg-1")

    def test_delete_message_chat_not_found(self, client, open_organization, stream):
        """Test delete message chat not found."""
        stream.query_channels.return_value = {"channels": []}
        res = client.delete(
            f"/api/chat/org/{open_organization}/chats/missing/messages/msg-1"
        )
        assert res.status_code == 404
        assert res.get_json()["error"] == "Chat not found."
        stream.get_message.assert_not_called()

    def test_delete_message_not_found(self, client, open_organization, stream):
        """Test delete message not found."""
        stream.query_channels.return_value = {
            "channels": [_channel_item("room-1", "Planning", [])]
        }
        stream.get_message.side_effect = Exception("missing")

        res = client.delete(
            f"/api/chat/org/{open_organization}/chats/room-1/messages/missing"
        )
        assert res.status_code == 404
        assert res.get_json()["error"] == "Message not found."

    def test_delete_message_from_another_channel(
        self, client, open_organization, stream
    ):
        """Test delete message from another channel."""
        stream.query_channels.return_value = {
            "channels": [_channel_item("room-1", "Planning", [])]
        }
        stream.get_message.return_value = {"message": {"cid": "messaging:another-room"}}

        res = client.delete(
            f"/api/chat/org/{open_organization}/chats/room-1/messages/msg-1"
        )
        assert res.status_code == 404
        assert res.get_json()["error"] == "Message not found."
        stream.delete_message.assert_not_called()

    def test_delete_message_non_staff_forbidden(
        self, member_client, open_organization, stream
    ):
        """Test delete message non staff forbidden."""
        member_client.post(f"/api/orgs/{open_organization}/join")
        member_id = member_client.get("/api/auth/me").get_json()["id"]
        stream.query_channels.return_value = {
            "channels": [_channel_item("room-1", "Planning", [str(member_id)])]
        }
        res = member_client.delete(
            f"/api/chat/org/{open_organization}/chats/room-1/messages/msg-1"
        )
        assert res.status_code == 403
        stream.delete_message.assert_not_called()


# ===========================================================================
# Direct-message freeze helper
# ===========================================================================


class TestDirectMessageFreezeHelper:
    def test_freeze_helper_updates_matching_channel(
        self, app, sender, recipient, stream
    ):
        """Test freeze helper updates matching channel."""
        c, me = sender
        _, other = recipient
        stream.query_channels.return_value = {
            "channels": [
                {
                    "channel": {"id": "dm123"},
                    "members": [
                        {"user_id": str(me["id"])},
                        {"user_id": str(other["id"])},
                    ],
                }
            ]
        }

        with app.app_context():
            set_dm_frozen(me["id"], other["id"], True)

        stream.channel.return_value.update_partial.assert_called_once_with(
            to_set={"frozen": True}
        )

    def test_freeze_helper_ignores_non_matching_channel(
        self, app, sender, recipient, stream
    ):
        """Test freeze helper ignores non matching channel."""
        c, me = sender
        _, other = recipient
        stream.query_channels.return_value = {
            "channels": [
                {
                    "channel": {"id": "dm123"},
                    "members": [{"user_id": str(me["id"])}, {"user_id": "999"}],
                }
            ]
        }

        with app.app_context():
            set_dm_frozen(me["id"], other["id"], False)

        stream.channel.return_value.update_partial.assert_not_called()

    def test_freeze_helper_handles_stream_failure(self, app, sender, recipient, stream):
        """Test freeze helper handles stream failure."""
        c, me = sender
        _, other = recipient
        stream.query_channels.side_effect = Exception("Stream unavailable")

        with app.app_context():
            set_dm_frozen(me["id"], other["id"], True)


# ===========================================================================
# Organization chat helper branches
# ===========================================================================


class TestOrganizationChatHelpers:
    def test_get_chat_client_builds_stream_client(self, monkeypatch):
        """Test get chat client builds stream client."""
        monkeypatch.setenv("STREAM_API_KEY", "test-key")
        monkeypatch.setenv("STREAM_API_SECRET", "test-secret")
        get_chat.cache_clear()
        client = get_chat()
        assert client is not None
        get_chat.cache_clear()

    def test_default_org_chat_success(self, app, client, open_organization, stream):
        """Test default org chat success."""
        stream.channel.return_value.id = f"org-{open_organization}"
        with app.app_context():
            org = _db.session.get(Organization, open_organization)
            assert default_org_chat(org) is True

        stream.channel.return_value.update_partial.assert_called_once()

    def test_default_org_chat_handles_stream_error(
        self, app, client, open_organization, stream
    ):
        """Test default org chat handles stream error."""
        stream.channel.side_effect = Exception("Stream unavailable")
        with app.app_context():
            org = _db.session.get(Organization, open_organization)
            assert default_org_chat(org) is False

    def test_add_member_to_org_chat_success(
        self, app, member_client, open_organization, stream
    ):
        """Test add member to org chat success."""
        member_client.post(f"/api/orgs/{open_organization}/join")
        member_id = member_client.get("/api/auth/me").get_json()["id"]
        stream.query_channels.return_value = {
            "channels": [_channel_item(f"org-{open_organization}", "General", [])]
        }
        with app.app_context():
            user = _db.session.get(User, member_id)
            assert add_member_to_org_chat(open_organization, user) is True

        stream.channel.return_value.add_members.assert_called_once_with(
            [str(member_id)]
        )

    def test_add_member_to_org_chat_missing_default(
        self, app, member_client, open_organization, stream
    ):
        """Test add member to org chat missing default."""
        stream.query_channels.return_value = {"channels": []}
        member_client.post(f"/api/orgs/{open_organization}/join")
        member_id = member_client.get("/api/auth/me").get_json()["id"]
        with app.app_context():
            user = _db.session.get(User, member_id)
            assert add_member_to_org_chat(open_organization, user) is False

    def test_remove_member_from_org_chat_success(self, open_organization, stream):
        """Test remove member from org chat success."""
        stream.query_channels.return_value = {
            "channels": [
                _channel_item("room-1", "Planning", ["123"]),
                _channel_item("room-2", "Other", ["123"]),
            ]
        }

        assert remove_member_from_org_chat(open_organization, 123) is True
        assert stream.channel.return_value.remove_members.call_count == 2

    def test_remove_member_from_org_chat_empty(self, open_organization, stream):
        """Test remove member from org chat empty."""
        stream.query_channels.return_value = {"channels": []}
        assert remove_member_from_org_chat(open_organization, 123) is False

    def test_sync_org_chat_role_promotes_staff(
        self, app, client, open_organization, stream
    ):
        """Test sync org chat role promotes staff."""
        owner_id = client.get("/api/auth/me").get_json()["id"]
        stream.query_channels.return_value = {
            "channels": [_channel_item("room-1", "Planning", [str(owner_id)])]
        }
        with app.app_context():
            user = _db.session.get(User, owner_id)
            sync_org_chat_role(open_organization, user, is_staff=True)

        stream.channel.return_value.add_members.assert_called_once()
        stream.channel.return_value.add_moderators.assert_called_once()

    def test_sync_org_chat_role_demotes_default_organizer(
        self, app, client, open_organization, stream
    ):
        """Test sync org chat role demotes default organizer."""
        owner_id = client.get("/api/auth/me").get_json()["id"]
        stream.query_channels.return_value = {
            "channels": [
                _channel_item(
                    f"org-{open_organization}",
                    "General",
                    [str(owner_id)],
                    is_default=True,
                )
            ]
        }
        with app.app_context():
            user = _db.session.get(User, owner_id)
            sync_org_chat_role(open_organization, user, is_staff=False)

        stream.channel.return_value.demote_moderators.assert_called_once()

    def test_sync_org_chat_role_removes_from_extra_chat(
        self, app, client, open_organization, stream
    ):
        """Test sync org chat role removes from extra chat."""
        owner_id = client.get("/api/auth/me").get_json()["id"]
        stream.query_channels.return_value = {
            "channels": [_channel_item("room-1", "Planning", [str(owner_id)])]
        }
        with app.app_context():
            user = _db.session.get(User, owner_id)
            sync_org_chat_role(open_organization, user, is_staff=False)

        stream.channel.return_value.remove_members.assert_called_once()

    def test_delete_existing_org_chat(self, open_organization, stream):
        """Test delete existing org chat."""
        stream.query_channels.return_value = {
            "channels": [
                _channel_item("room-1", "Planning", []),
                _channel_item("room-2", "Other", []),
            ]
        }
        assert delete_existing_org_chat(open_organization) is True
        assert stream.channel.return_value.delete.call_count == 2

    def test_delete_existing_org_chat_empty(self, open_organization, stream):
        """"""
        stream.query_channels.return_value = {"channels": []}
        assert delete_existing_org_chat(open_organization) is False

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
