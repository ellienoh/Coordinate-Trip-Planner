"""
Tests for Story 36b: group chats (create, rename, add/remove, leave) and trip sharing.

Stream is never called. The `stream` fixture swaps the Stream client for a mock;
`group` tells the mock which group exists and who is in it.
"""

from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import delete, or_, select

from extensions import db as _db
from models import FriendRequest, Notification
from routes.chat import MAX_GROUP_NAME_LENGTH
from tests.conftest import _delete_test_user, _signup_test_user

OWNER = "s36b_owner"
ALICE = "s36b_alice"
BOB = "s36b_bob"
CAROL = "s36b_carol"  # owner's friend who is NOT in the group
OUTSIDER = "s36b_outsider"  # nobody's friend, not in the group

GROUP_ID = "group-test-123"


# ===========================================================================
# Helpers
# ===========================================================================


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


def _group_item(
    owner_id, member_ids, channel_id=GROUP_ID, channel_type="group", **extra
):
    """A query_channels result item shaped like Stream's server response."""
    return {
        "channel": {
            "id": channel_id,
            "cid": f"{channel_type}:{channel_id}",
            "type": channel_type,
            "name": "Test Group",
            "owner_id": str(owner_id),
            **extra,
        },
        "members": [
            {"user_id": str(m), "created_at": f"2026-01-01T00:00:{i:02d}Z"}
            for i, m in enumerate(member_ids)
        ],
    }


def _user_fixture(app, username):
    """Sign up a user with their own client. Returns (client, user dict)."""
    _delete_chat_user(app, username)
    c = app.test_client()
    data = _signup_test_user(c, username, f"{username}@coord.test", username)
    return c, data


# ===========================================================================
# Fixtures
# ===========================================================================


@pytest.fixture()
def stream(monkeypatch):
    """Replace the Stream client with a mock so no real API calls are made."""
    fake = MagicMock()
    fake.query_channels.return_value = {"channels": []}
    fake.channel.return_value.create.return_value = {
        "channel": {"id": GROUP_ID, "cid": f"group:{GROUP_ID}"}
    }
    fake.channel.return_value.send_message.return_value = {"message": {"id": "msg-1"}}
    monkeypatch.setattr("routes.chat.get_chat", lambda: fake)
    monkeypatch.setenv("STREAM_API_KEY", "test-key")
    return fake


@pytest.fixture()
def owner(app):
    c, data = _user_fixture(app, OWNER)
    yield c, data
    _delete_chat_user(app, OWNER)


@pytest.fixture()
def alice(app, owner):
    c, data = _user_fixture(app, ALICE)
    _make_friends(app, OWNER, ALICE)
    yield c, data
    _delete_chat_user(app, ALICE)


@pytest.fixture()
def bob(app, owner):
    c, data = _user_fixture(app, BOB)
    _make_friends(app, OWNER, BOB)
    yield c, data
    _delete_chat_user(app, BOB)


@pytest.fixture()
def carol(app, owner):
    c, data = _user_fixture(app, CAROL)
    _make_friends(app, OWNER, CAROL)
    yield c, data
    _delete_chat_user(app, CAROL)


@pytest.fixture()
def outsider(app):
    c, data = _user_fixture(app, OUTSIDER)
    yield c, data
    _delete_chat_user(app, OUTSIDER)


@pytest.fixture()
def group(stream, owner, alice, bob):
    """An existing group: owner + alice + bob. Returns the member ids."""
    ids = {"owner": owner[1]["id"], "alice": alice[1]["id"], "bob": bob[1]["id"]}
    stream.query_channels.return_value = {
        "channels": [_group_item(ids["owner"], ids.values())]
    }
    return ids


@pytest.fixture()
def trip_id(owner):
    """A trip owned by the group owner. Deleted with the owner."""
    c, _ = owner
    res = c.post(
        "/api/trips",
        json={
            "title": "S36b Trip",
            "start_date": "2027-03-01",
            "end_date": "2027-03-05",
        },
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()["id"]


# ===========================================================================
# Create (AC 1)
# ===========================================================================


class TestCreateGroup:
    def test_create_logged_out(self, logged_out_client, stream):
        res = logged_out_client.post(
            "/api/chat/groups", json={"name": "Trip crew", "member_ids": [1, 2]}
        )
        assert res.status_code == 401
        stream.channel.assert_not_called()

    def test_create_success(self, owner, alice, bob, stream):
        """Creates a Stream group with every selected friend and stores the owner."""
        c, me = owner
        res = c.post(
            "/api/chat/groups",
            json={"name": "Trip crew", "member_ids": [alice[1]["id"], bob[1]["id"]]},
        )
        assert res.status_code == 201, res.get_json()

        args, kwargs = stream.channel.call_args
        assert args[0] == "group"
        data = kwargs["data"]
        assert data["name"] == "Trip crew"
        assert data["owner_id"] == str(me["id"])
        assert set(data["members"]) == {
            str(me["id"]),
            str(alice[1]["id"]),
            str(bob[1]["id"]),
        }
        stream.channel.return_value.create.assert_called_once_with(str(me["id"]))

    def test_create_needs_two_friends(self, owner, alice, stream):
        c, _ = owner
        res = c.post(
            "/api/chat/groups",
            json={"name": "Too small", "member_ids": [alice[1]["id"]]},
        )
        assert res.status_code == 400
        stream.channel.assert_not_called()

    @pytest.mark.parametrize("name", ["", "   ", "x" * (MAX_GROUP_NAME_LENGTH + 1)])
    def test_create_rejects_bad_name(self, owner, alice, bob, stream, name):
        c, _ = owner
        res = c.post(
            "/api/chat/groups",
            json={"name": name, "member_ids": [alice[1]["id"], bob[1]["id"]]},
        )
        assert res.status_code == 400
        stream.channel.assert_not_called()

    def test_create_rejects_user_who_only_accepts_friends(
        self, owner, alice, outsider, stream
    ):
        """A non-friend with friends-only DMs can't be put in a group."""
        c, _ = owner
        out_c, out = outsider
        res = out_c.patch("/api/profile", json={"dm_privacy": "friends"})
        assert res.status_code == 200

        res = c.post(
            "/api/chat/groups",
            json={"name": "Crew", "member_ids": [alice[1]["id"], out["id"]]},
        )
        assert res.status_code in (400, 403)
        stream.channel.assert_not_called()

    def test_create_rejects_user_who_blocked_owner(self, owner, alice, bob, stream):
        """AC 5: someone who blocked the owner can't be added at creation."""
        c, _ = owner
        bob_c, _ = bob
        bob_c.post("/api/blocks", json={"username": OWNER})

        res = c.post(
            "/api/chat/groups",
            json={"name": "Crew", "member_ids": [alice[1]["id"], bob[1]["id"]]},
        )
        assert res.status_code in (400, 403)
        stream.channel.assert_not_called()


# ===========================================================================
# Rename (AC 2)
# ===========================================================================


class TestRenameGroup:
    def test_owner_renames(self, owner, group, stream):
        c, _ = owner
        res = c.patch(f"/api/chat/groups/{GROUP_ID}", json={"name": "  New name  "})
        assert res.status_code == 200
        stream.channel.return_value.update_partial.assert_called_once_with(
            to_set={"name": "New name"}
        )

    def test_member_cannot_rename(self, alice, group, stream):
        c, _ = alice
        res = c.patch(f"/api/chat/groups/{GROUP_ID}", json={"name": "Mine now"})
        assert res.status_code == 403
        stream.channel.return_value.update_partial.assert_not_called()

    @pytest.mark.parametrize(
        "payload",
        [
            {},
            {"name": ""},
            {"name": "   "},
            {"name": "x" * (MAX_GROUP_NAME_LENGTH + 1)},
        ],
    )
    def test_rename_rejects_bad_name(self, owner, group, stream, payload):
        c, _ = owner
        res = c.patch(f"/api/chat/groups/{GROUP_ID}", json=payload)
        assert res.status_code == 400
        stream.channel.return_value.update_partial.assert_not_called()

    def test_rename_missing_group(self, owner, stream):
        c, _ = owner
        stream.query_channels.return_value = {"channels": []}
        res = c.patch("/api/chat/groups/group-missing", json={"name": "Hi"})
        assert res.status_code == 404


# ===========================================================================
# Add members (AC 2, AC 5)
# ===========================================================================


class TestAddMembers:
    def test_owner_adds_friend(self, owner, carol, group, stream):
        c, _ = owner
        res = c.post(
            f"/api/chat/groups/{GROUP_ID}/members", json={"user_ids": [carol[1]["id"]]}
        )
        assert res.status_code == 200
        assert res.get_json()["added"] == [carol[1]["id"]]
        stream.channel.return_value.add_members.assert_called_once_with(
            [str(carol[1]["id"])]
        )

    def test_existing_member_is_skipped(self, owner, group, stream):
        c, _ = owner
        res = c.post(
            f"/api/chat/groups/{GROUP_ID}/members", json={"user_ids": [group["alice"]]}
        )
        assert res.status_code == 200
        assert res.get_json()["added"] == []
        stream.channel.return_value.add_members.assert_not_called()

    def test_member_cannot_add(self, alice, carol, group, stream):
        c, _ = alice
        res = c.post(
            f"/api/chat/groups/{GROUP_ID}/members", json={"user_ids": [carol[1]["id"]]}
        )
        assert res.status_code == 403
        stream.channel.return_value.add_members.assert_not_called()

    def test_cannot_add_non_friend(self, owner, outsider, group, stream):
        c, _ = owner
        res = c.post(
            f"/api/chat/groups/{GROUP_ID}/members",
            json={"user_ids": [outsider[1]["id"]]},
        )
        assert res.status_code == 400
        stream.channel.return_value.add_members.assert_not_called()

    def test_cannot_add_user_who_blocked_owner(self, owner, carol, group, stream):
        """Blocking removes the friendship, so the add is rejected."""
        c, _ = owner
        carol_c, carol_data = carol
        carol_c.post("/api/blocks", json={"username": OWNER})

        res = c.post(
            f"/api/chat/groups/{GROUP_ID}/members",
            json={"user_ids": [carol_data["id"]]},
        )
        assert res.status_code in (400, 403)
        stream.channel.return_value.add_members.assert_not_called()

    def test_cannot_add_missing_user(self, owner, group, stream):
        c, _ = owner
        res = c.post(
            f"/api/chat/groups/{GROUP_ID}/members", json={"user_ids": [999999999]}
        )
        assert res.status_code == 404
        stream.channel.return_value.add_members.assert_not_called()

    @pytest.mark.parametrize("payload", [{}, {"user_ids": "bad"}, {"user_ids": ["1"]}])
    def test_rejects_bad_user_ids(self, owner, group, stream, payload):
        c, _ = owner
        res = c.post(f"/api/chat/groups/{GROUP_ID}/members", json=payload)
        assert res.status_code == 400


# ===========================================================================
# Remove members (AC 2)
# ===========================================================================


class TestRemoveMember:
    def test_owner_removes_member(self, owner, group, stream):
        c, _ = owner
        res = c.delete(f"/api/chat/groups/{GROUP_ID}/members/{group['alice']}")
        assert res.status_code == 204
        stream.channel.return_value.remove_members.assert_called_once_with(
            [str(group["alice"])]
        )

    def test_member_cannot_remove(self, alice, group, stream):
        c, _ = alice
        res = c.delete(f"/api/chat/groups/{GROUP_ID}/members/{group['bob']}")
        assert res.status_code == 403
        stream.channel.return_value.remove_members.assert_not_called()

    def test_owner_cannot_remove_self(self, owner, group, stream):
        c, _ = owner
        res = c.delete(f"/api/chat/groups/{GROUP_ID}/members/{group['owner']}")
        assert res.status_code == 400
        stream.channel.return_value.remove_members.assert_not_called()

    def test_remove_non_member(self, owner, carol, group, stream):
        c, _ = owner
        res = c.delete(f"/api/chat/groups/{GROUP_ID}/members/{carol[1]['id']}")
        assert res.status_code == 404
        stream.channel.return_value.remove_members.assert_not_called()


# ===========================================================================
# Leave
# ===========================================================================


class TestLeaveGroup:
    def test_member_leaves(self, alice, group, stream):
        c, _ = alice
        res = c.post(f"/api/chat/groups/{GROUP_ID}/leave")
        assert res.status_code == 200
        assert res.get_json()["deleted"] is False

        remove = stream.channel.return_value.remove_members
        remove.assert_called_once()
        assert remove.call_args.args == ([str(group["alice"])],)
        assert "left the group" in remove.call_args.kwargs["message"]["text"]
        stream.channel.return_value.delete.assert_not_called()

    def test_owner_leaving_hands_off_ownership(self, owner, group, stream):
        c, _ = owner
        res = c.post(f"/api/chat/groups/{GROUP_ID}/leave")
        assert res.status_code == 200
        assert res.get_json()["deleted"] is False

        to_set = stream.channel.return_value.update_partial.call_args.kwargs["to_set"]
        assert to_set["owner_id"] in {str(group["alice"]), str(group["bob"])}
        assert to_set["owner_id"] == str(group["alice"])

    def test_last_member_deletes_group(self, owner, stream):
        c, me = owner
        stream.query_channels.return_value = {
            "channels": [_group_item(me["id"], [me["id"]])]
        }
        res = c.post(f"/api/chat/groups/{GROUP_ID}/leave")
        assert res.status_code == 200
        assert res.get_json()["deleted"] is True
        stream.channel.return_value.delete.assert_called_once()


# ===========================================================================
# Non-members are denied (AC 5)
# ===========================================================================


class TestNonMemberAccess:
    def test_outsider_cannot_manage_group(self, outsider, group, stream):
        c, _ = outsider
        assert (
            c.patch(f"/api/chat/groups/{GROUP_ID}", json={"name": "x"}).status_code
            == 404
        )
        assert (
            c.post(
                f"/api/chat/groups/{GROUP_ID}/members",
                json={"user_ids": [group["alice"]]},
            ).status_code
            == 404
        )
        assert (
            c.delete(
                f"/api/chat/groups/{GROUP_ID}/members/{group['alice']}"
            ).status_code
            == 404
        )
        stream.channel.return_value.update_partial.assert_not_called()
        stream.channel.return_value.add_members.assert_not_called()
        stream.channel.return_value.remove_members.assert_not_called()


# ===========================================================================
# Share trip (AC 4, AC 5)
# ===========================================================================


class TestShareTrip:
    def _share(self, client, trip_id, channel_type="group", channel_id=GROUP_ID):
        return client.post(
            f"/api/chat/{channel_type}/{channel_id}/share-trip",
            json={"trip_id": trip_id},
        )

    def test_owner_shares_trip(self, owner, group, trip_id, stream):
        c, me = owner
        res = self._share(c, trip_id)
        assert res.status_code == 201
        assert res.get_json() == {"message_id": "msg-1"}

        message, user_id = stream.channel.return_value.send_message.call_args.args
        assert user_id == str(me["id"])
        assert message["shared_trip"]["id"] == trip_id
        assert message["shared_trip"]["name"] == "S36b Trip"
        assert message["shared_trip"]["start_date"] == "2027-03-01"
        assert message["shared_trip"]["end_date"] == "2027-03-05"

    def test_participant_shares_trip(self, owner, alice, group, trip_id, stream):
        """A non-owner trip participant can share too."""
        owner_c, _ = owner
        res = owner_c.post(
            f"/api/trips/{trip_id}/participants", json={"username": ALICE}
        )
        assert res.status_code == 201

        res = self._share(alice[0], trip_id)
        assert res.status_code == 201
        stream.channel.return_value.send_message.assert_called_once()

    def test_non_participant_cannot_share(self, alice, group, trip_id, stream):
        """Alice is in the chat but not on the trip."""
        res = self._share(alice[0], trip_id)
        assert res.status_code == 404
        stream.channel.return_value.send_message.assert_not_called()

    def test_non_member_cannot_share(self, owner, trip_id, stream):
        """The owner is on the trip but not in this chat."""
        c, _ = owner
        stream.query_channels.return_value = {
            "channels": [_group_item(999, [999, 998])]
        }
        res = self._share(c, trip_id)
        assert res.status_code == 404
        stream.channel.return_value.send_message.assert_not_called()

    def test_share_into_dm(self, owner, alice, trip_id, stream):
        """AC 4 covers direct chats too."""
        c, me = owner
        stream.query_channels.return_value = {
            "channels": [
                _group_item(me["id"], [me["id"], alice[1]["id"]], "dm1", "messaging")
            ]
        }
        res = self._share(c, trip_id, "messaging", "dm1")
        assert res.status_code == 201
        stream.channel.assert_called_with("messaging", "dm1")

    def test_cannot_share_into_frozen_dm(self, owner, alice, trip_id, stream):
        """Blocked DMs are frozen, so sharing is refused."""
        c, me = owner
        stream.query_channels.return_value = {
            "channels": [
                _group_item(
                    me["id"],
                    [me["id"], alice[1]["id"]],
                    "dm1",
                    "messaging",
                    frozen=True,
                )
            ]
        }
        res = self._share(c, trip_id, "messaging", "dm1")
        assert res.status_code == 403
        stream.channel.return_value.send_message.assert_not_called()

    def test_unsupported_channel_type(self, owner, trip_id, stream):
        c, _ = owner
        res = self._share(c, trip_id, "livestream", "x")
        assert res.status_code == 404
        stream.query_channels.assert_not_called()

    @pytest.mark.parametrize("payload", [{}, {"trip_id": "1"}, {"trip_id": None}])
    def test_rejects_bad_trip_id(self, owner, group, stream, payload):
        c, _ = owner
        res = c.post(f"/api/chat/group/{GROUP_ID}/share-trip", json=payload)
        assert res.status_code == 400

    def test_missing_trip(self, owner, group, stream):
        c, _ = owner
        res = self._share(c, 999999999)
        assert res.status_code == 404
        stream.channel.return_value.send_message.assert_not_called()

    def test_share_logged_out(self, logged_out_client, stream):
        res = self._share(logged_out_client, 1)
        assert res.status_code == 401


# ===========================================================================
# Share-trip notifications (Story #40+41 AC 2)
# ===========================================================================


class TestShareTripNotifications:
    """Verify that sharing a trip itinerary dispatches notifications correctly."""

    def _share(self, client, trip_id, channel_type="group", channel_id=GROUP_ID):
        return client.post(
            f"/api/chat/{channel_type}/{channel_id}/share-trip",
            json={"trip_id": trip_id},
        )

    def _notif_messages(self, app, user_id):
        with app.app_context():
            rows = (
                _db.session.execute(
                    select(Notification).where(
                        Notification.user_id == user_id, ~Notification.is_silent
                    )
                )
                .scalars()
                .all()
            )
            return [n.message for n in rows]

    def test_group_members_receive_notification(
        self, app, owner, alice, bob, group, trip_id, stream
    ):
        """All group members except the sender receive a Notification row."""
        c, me = owner
        res = self._share(c, trip_id)
        assert res.status_code == 201

        alice_id = alice[1]["id"]
        bob_id = bob[1]["id"]
        msgs_alice = self._notif_messages(app, alice_id)
        msgs_bob = self._notif_messages(app, bob_id)
        assert any("S36b Trip" in m for m in msgs_alice)
        assert any("S36b Trip" in m for m in msgs_bob)

    def test_sender_excluded_from_notifications(
        self, app, owner, alice, bob, group, trip_id, stream
    ):
        """The user who shared the trip must NOT receive a notification."""
        c, me = owner
        res = self._share(c, trip_id)
        assert res.status_code == 201

        msgs = self._notif_messages(app, me["id"])
        assert not any("S36b Trip" in m for m in msgs)

    def test_dm_recipient_receives_notification(
        self, app, owner, alice, trip_id, stream
    ):
        """A DM recipient (channel_type=messaging) also receives a notification."""
        c, me = owner
        stream.query_channels.return_value = {
            "channels": [
                _group_item(
                    me["id"], [me["id"], alice[1]["id"]], "dm-notif-1", "messaging"
                )
            ]
        }
        res = self._share(c, trip_id, "messaging", "dm-notif-1")
        assert res.status_code == 201

        msgs = self._notif_messages(app, alice[1]["id"])
        assert any("S36b Trip" in m for m in msgs)

    def test_notification_text_contains_trip_title(
        self, app, owner, alice, bob, group, trip_id, stream
    ):
        """Notification message mentions the trip title and sharer's name."""
        c, me = owner
        self._share(c, trip_id)

        alice_id = alice[1]["id"]
        msgs = self._notif_messages(app, alice_id)
        assert any("S36b Trip" in m and me["display_name"] in m for m in msgs)

    def test_site_pref_creates_notification_row(
        self, app, owner, alice, bob, group, trip_id, stream
    ):
        """Alice's default 'site' preference → Notification row in DB."""
        c, me = owner
        res = self._share(c, trip_id)
        assert res.status_code == 201

        msgs = self._notif_messages(app, alice[1]["id"])
        assert any("S36b Trip" in m for m in msgs)

    def test_email_pref_queues_email_no_site_row(
        self, app, owner, alice, bob, group, trip_id, stream
    ):
        """Alice with 'email' pref → no visible Notification row, send_email called."""
        alice_c, alice_data = alice
        alice_c.patch("/api/profile", json={"notif_preference": "email"})

        with patch("utils.notifications.send_email") as mock_email:
            c, _ = owner
            res = self._share(c, trip_id)
            assert res.status_code == 201
            mock_email.assert_called()
            call_args = [
                str(a) for call in mock_email.call_args_list for a in call.args
            ]
            assert any("S36b Trip" in arg for arg in call_args)

        msgs = self._notif_messages(app, alice_data["id"])
        assert not any("S36b Trip" in m for m in msgs)

    def test_both_pref_creates_row_and_queues_email(
        self, app, owner, alice, bob, group, trip_id, stream
    ):
        """Alice with 'both' pref → Notification row created AND send_email called."""
        alice_c, alice_data = alice
        alice_c.patch("/api/profile", json={"notif_preference": "both"})

        with patch("utils.notifications.send_email") as mock_email:
            c, _ = owner
            res = self._share(c, trip_id)
            assert res.status_code == 201
            mock_email.assert_called()

        msgs = self._notif_messages(app, alice_data["id"])
        assert any("S36b Trip" in m for m in msgs)

    def test_no_notification_on_failed_auth(self, app, alice, group, trip_id, stream):
        """Non-trip-participant attempting share → 404, zero notifications created."""
        with app.app_context():
            before = _db.session.execute(select(Notification)).scalars().all()
            count_before = len(before)

        res = alice[0].post(
            f"/api/chat/group/{GROUP_ID}/share-trip", json={"trip_id": trip_id}
        )
        assert res.status_code == 404

        with app.app_context():
            after = _db.session.execute(select(Notification)).scalars().all()
            assert len(after) == count_before

    def test_no_notification_on_stream_error(
        self, app, owner, alice, bob, group, trip_id, stream
    ):
        """If Stream send_message raises, no notification is persisted."""
        from stream_chat.base.exceptions import StreamAPIException

        stream.channel.return_value.send_message.side_effect = StreamAPIException(
            "stream down", 500
        )

        with app.app_context():
            rows = _db.session.execute(select(Notification)).scalars().all()
            count_before = len(rows)

        # Flask test client re-raises unhandled exceptions; catch it
        with pytest.raises(StreamAPIException):
            self._share(owner[0], trip_id)

        with app.app_context():
            count_after = len(_db.session.execute(select(Notification)).scalars().all())
            assert count_after == count_before
