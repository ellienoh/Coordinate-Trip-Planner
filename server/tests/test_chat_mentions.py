"""Tests for Story 36c: notifications for @mentions.

Stream is never called. `stream.get_message` returns the message the endpoint
re-reads, and `stream.query_channels` returns the channel and its members.
"""

from unittest.mock import MagicMock

import pytest
from sqlalchemy import select

from extensions import db as _db
from models import Notification
from tests.test_chat_groups import (
    GROUP_ID,
    _delete_chat_user,
    _group_item,
    _user_fixture,
)

SENDER = "s36c_sender"
ALICE = "s36c_alice"
BOB = "s36c_bob"
OUTSIDER = "s36c_outsider"

MESSAGE_ID = "msg-1"
MENTIONS_URL = f"/api/chat/group/{GROUP_ID}/messages/{MESSAGE_ID}/mentions"
LINK = f"/messages?c={GROUP_ID}&m={MESSAGE_ID}"


# ===========================================================================
# Helpers
# ===========================================================================


def _message(sender_id, mentioned_ids, cid=f"group:{GROUP_ID}", text="hey @you"):
    """What Stream's get_message returns for the sent message."""
    return {
        "message": {
            "id": MESSAGE_ID,
            "cid": cid,
            "user": {"id": str(sender_id)},
            "text": text,
            "mentioned_users": [{"id": str(i)} for i in mentioned_ids],
        }
    }


def _notifications_for(app, user_id):
    """(message, link, is_read) for every notification a user has."""
    with app.app_context():
        rows = _db.session.execute(
            select(Notification).where(Notification.user_id == user_id)
        ).scalars()
        return [(n.message, n.link, n.is_read) for n in rows]


# ===========================================================================
# Fixtures
# ===========================================================================


@pytest.fixture()
def stream(monkeypatch):
    """Replace the Stream client with a mock so no real API calls are made."""
    fake = MagicMock()
    fake.query_channels.return_value = {"channels": []}
    monkeypatch.setattr("routes.chat.get_chat", lambda: fake)
    monkeypatch.setenv("STREAM_API_KEY", "test-key")
    return fake


@pytest.fixture()
def sender(app):
    c, data = _user_fixture(app, SENDER)
    yield c, data
    _delete_chat_user(app, SENDER)


@pytest.fixture()
def alice(app):
    c, data = _user_fixture(app, ALICE)
    yield c, data
    _delete_chat_user(app, ALICE)


@pytest.fixture()
def bob(app):
    c, data = _user_fixture(app, BOB)
    yield c, data
    _delete_chat_user(app, BOB)


@pytest.fixture()
def outsider(app):
    c, data = _user_fixture(app, OUTSIDER)
    yield c, data
    _delete_chat_user(app, OUTSIDER)


@pytest.fixture()
def group(stream, sender, alice, bob):
    """A group with sender, alice and bob. Returns their ids."""
    ids = {"sender": sender[1]["id"], "alice": alice[1]["id"], "bob": bob[1]["id"]}
    stream.query_channels.return_value = {
        "channels": [_group_item(ids["sender"], ids.values())]
    }
    return ids


# ===========================================================================
# Creating notifications (AC 5)
# ===========================================================================


class TestMentionNotifications:
    def test_logged_out(self, logged_out_client, stream):
        res = logged_out_client.post(MENTIONS_URL)
        assert res.status_code == 401
        stream.get_message.assert_not_called()

    def test_mention_creates_notification(self, app, sender, group, stream):
        c, _ = sender
        stream.get_message.return_value = _message(
            group["sender"], [group["alice"]], text="see you there @s36c_alice"
        )

        res = c.post(MENTIONS_URL)

        assert res.status_code == 201
        assert res.get_json() == {"notified": [group["alice"]]}
        notifs = _notifications_for(app, group["alice"])
        assert len(notifs) == 1
        message, link, is_read = notifs[0]
        assert link == LINK
        assert is_read is False
        assert message.startswith(f"{SENDER} mentioned you in Test Group:")
        assert "see you there @s36c_alice" in message

    def test_mention_multiple_members(self, app, sender, group, stream):
        c, _ = sender
        stream.get_message.return_value = _message(
            group["sender"], [group["alice"], group["bob"]]
        )

        res = c.post(MENTIONS_URL)

        assert res.status_code == 201
        assert sorted(res.get_json()["notified"]) == sorted(
            [group["alice"], group["bob"]]
        )
        assert len(_notifications_for(app, group["alice"])) == 1
        assert len(_notifications_for(app, group["bob"])) == 1

    def test_no_mentions_creates_nothing(self, app, sender, group, stream):
        """AC 5: messages without a mention don't create notification entries."""
        c, _ = sender
        stream.get_message.return_value = _message(group["sender"], [])

        res = c.post(MENTIONS_URL)

        assert res.status_code == 201
        assert res.get_json() == {"notified": []}
        assert _notifications_for(app, group["alice"]) == []
        assert _notifications_for(app, group["bob"]) == []

    def test_self_mention_is_ignored(self, app, sender, group, stream):
        c, _ = sender
        stream.get_message.return_value = _message(group["sender"], [group["sender"]])

        res = c.post(MENTIONS_URL)

        assert res.get_json() == {"notified": []}
        assert _notifications_for(app, group["sender"]) == []

    def test_non_member_mention_is_ignored(self, app, sender, outsider, group, stream):
        """Mentioning someone who isn't in the chat doesn't notify them."""
        c, _ = sender
        out_id = outsider[1]["id"]
        stream.get_message.return_value = _message(group["sender"], [out_id])

        res = c.post(MENTIONS_URL)

        assert res.get_json() == {"notified": []}
        assert _notifications_for(app, out_id) == []

    def test_calling_twice_does_not_duplicate(self, app, sender, group, stream):
        c, _ = sender
        stream.get_message.return_value = _message(group["sender"], [group["alice"]])

        c.post(MENTIONS_URL)
        res = c.post(MENTIONS_URL)

        assert res.get_json() == {"notified": []}
        assert len(_notifications_for(app, group["alice"])) == 1

    def test_blocked_user_is_not_notified(self, app, sender, alice, group, stream):
        c, _ = sender
        alice_c, _ = alice
        res = alice_c.post("/api/blocks", json={"username": SENDER})
        assert res.status_code == 201
        stream.get_message.return_value = _message(group["sender"], [group["alice"]])

        res = c.post(MENTIONS_URL)

        assert res.get_json() == {"notified": []}
        assert _notifications_for(app, group["alice"]) == []


# ===========================================================================
# The message must really be the caller's, in that channel
# ===========================================================================


class TestMentionValidation:
    def test_message_not_found(self, app, sender, group, stream):
        c, _ = sender
        stream.get_message.side_effect = Exception("missing")

        res = c.post(MENTIONS_URL)

        assert res.status_code == 404
        assert _notifications_for(app, group["alice"]) == []

    def test_message_from_someone_else(self, app, sender, group, stream):
        """Can't trigger notifications for a message you didn't send."""
        c, _ = sender
        stream.get_message.return_value = _message(group["bob"], [group["alice"]])

        res = c.post(MENTIONS_URL)

        assert res.status_code == 404
        assert _notifications_for(app, group["alice"]) == []

    def test_message_from_another_channel(self, app, sender, group, stream):
        c, _ = sender
        stream.get_message.return_value = _message(
            group["sender"], [group["alice"]], cid="group:some-other-group"
        )

        res = c.post(MENTIONS_URL)

        assert res.status_code == 404
        assert _notifications_for(app, group["alice"]) == []

    def test_sender_not_in_channel(self, app, sender, alice, bob, stream):
        """E.g. the sender was removed from the group after sending."""
        c, me = sender
        stream.query_channels.return_value = {
            "channels": [_group_item(alice[1]["id"], [alice[1]["id"], bob[1]["id"]])]
        }
        stream.get_message.return_value = _message(me["id"], [alice[1]["id"]])

        res = c.post(MENTIONS_URL)

        assert res.status_code == 404
        assert _notifications_for(app, alice[1]["id"]) == []

    def test_conversation_missing(self, sender, stream):
        c, me = sender
        stream.query_channels.return_value = {"channels": []}
        stream.get_message.return_value = _message(me["id"], [])

        res = c.post(MENTIONS_URL)

        assert res.status_code == 404

    def test_unsupported_channel_type(self, sender, stream):
        c, _ = sender
        res = c.post(f"/api/chat/livestream/x/messages/{MESSAGE_ID}/mentions")
        assert res.status_code == 404
        stream.get_message.assert_not_called()


# ===========================================================================
# Notification text
# ===========================================================================


class TestMentionText:
    def test_direct_message_label(self, app, sender, alice, stream):
        c, me = sender
        alice_id = alice[1]["id"]
        stream.query_channels.return_value = {
            "channels": [
                _group_item(
                    me["id"], [me["id"], alice_id], "dm1", "messaging", name=None
                )
            ]
        }
        stream.get_message.return_value = _message(
            me["id"], [alice_id], cid="messaging:dm1"
        )

        res = c.post(f"/api/chat/messaging/dm1/messages/{MESSAGE_ID}/mentions")

        assert res.status_code == 201
        message, link, _ = _notifications_for(app, alice_id)[0]
        assert "mentioned you in a direct message" in message
        assert link == f"/messages?c=dm1&m={MESSAGE_ID}"

    def test_org_room_name_from_custom_data(self, app, sender, alice, stream):
        """Some org rooms keep their name under `custom`."""
        c, me = sender
        alice_id = alice[1]["id"]
        stream.query_channels.return_value = {
            "channels": [
                _group_item(
                    me["id"],
                    [me["id"], alice_id],
                    "org-1-room",
                    "messaging",
                    name=None,
                    custom={"name": "Planning"},
                )
            ]
        }
        stream.get_message.return_value = _message(
            me["id"], [alice_id], cid="messaging:org-1-room"
        )

        res = c.post(f"/api/chat/messaging/org-1-room/messages/{MESSAGE_ID}/mentions")

        assert res.status_code == 201
        message, _, _ = _notifications_for(app, alice_id)[0]
        assert "mentioned you in Planning" in message

    def test_long_message_is_truncated(self, app, sender, group, stream):
        c, _ = sender
        stream.get_message.return_value = _message(
            group["sender"], [group["alice"]], text="@s36c_alice " + "x" * 500
        )

        res = c.post(MENTIONS_URL)

        assert res.status_code == 201
        message, _, _ = _notifications_for(app, group["alice"])[0]
        assert "…" in message
        assert len(message) <= 255
