import os
import uuid
from functools import lru_cache
from uuid import uuid4

import click
from flask import Blueprint, abort, current_app, g, jsonify, request
from sqlalchemy import select
from stream_chat import StreamChat
from stream_chat.base.exceptions import StreamAPIException

from auth_utils import login_required, membership_required, organizer_required
from extensions import db
from models import Notification, Organization, Trip, User
from utils.notifications import notify_mention, notify_shared_itinerary
from utils.permissions import is_trip_participant
from utils.privacy import are_friends, can_send_message, is_blocked_between

chat_bp = Blueprint("chat", __name__, url_prefix="/api/chat")

GROUP_TYPE = "group"
SHAREABLE_TYPES = ("messaging", GROUP_TYPE)

MAX_GROUP_NAME_LENGTH = 50
MENTION_SNIPPET_LENGTH = 80

# Channel management that should only happen through the backend
GROUP_BACKEND_ONLY = {
    "create-channel",
    "update-channel",
    "update-channel-owner",
    "update-channel-members",
    "update-channel-members-owner",
    "delete-channel",
    "delete-channel-owner",
    "truncate-channel-owner",
    "recreate-channel-owner",
    "remove-own-channel-membership",
    "remove-own-channel-membership-owner",
}
DM_BACKEND_ONLY = {"create-channel", "update-channel-members-owner"}
CLIENT_ROLES = ("user", "channel_member")


def _strip(perms, remove):
    return [p for p in perms if p not in remove]


def get_group(channel_id):
    """Return the group's channel data and members, or None if it doesn't exist."""
    resp = get_chat().query_channels({"type": GROUP_TYPE, "id": channel_id}, limit=1)
    if not resp["channels"]:
        return None
    item = resp["channels"][0]
    return {
        "channel": item["channel"],  # server API: custom fields are top level
        "owner_id": item["channel"].get("owner_id"),
        "members": item["members"],  # each has user_id and created_at
        "member_ids": {m["user_id"] for m in item["members"]},
    }


def load_group_as_member(channel_id, user_id):
    """
    Return (data, member_ids), or 404
    if the group doesn't exist or the user isn't in it.
    """
    group = get_group(channel_id)
    if group is None:
        abort(404)
    data = group["channel"]
    member_ids = {m["user_id"] for m in group["members"]}
    if str(user_id) not in member_ids:
        abort(404)
    return data, member_ids


def is_owner(data, user_id):
    return data.get("owner_id") == str(user_id)


@lru_cache(maxsize=1)
def get_chat() -> StreamChat:
    """Create the Stream client on first use, so the app runs without Stream keys."""
    return StreamChat(
        api_key=os.environ["STREAM_API_KEY"],
        api_secret=os.environ["STREAM_API_SECRET"],
    )


@chat_bp.get("/token")
@login_required
def chat_token():
    """Issue a Stream Chat token for the logged-in user."""
    user = g.current_user
    uid = str(user.id)
    get_chat().upsert_user({"id": uid, "name": user.display_name})
    return jsonify(
        api_key=os.environ["STREAM_API_KEY"],
        token=get_chat().create_token(uid),
        user_id=uid,
        name=user.display_name,
    ), 200


def refresh_all_dms_for(user):
    """Re-check every direct message this user is in. Best-effort, like set_dm_frozen.

    Runs when DM privacy changes. Cost grows with the user's number of DMs; at larger
    scale, Stream's Before Message Send Hook could check each message instead.
    """
    uid = str(user.id)
    offset = 0
    while True:
        try:
            resp = get_chat().query_channels(
                {"type": "messaging", "members": {"$in": [uid]}},
                limit=30,
                offset=offset,
            )
        except Exception:
            current_app.logger.exception("Could not list DMs for user %s", uid)
            return
        batch = resp["channels"]
        for item in batch:
            channel = item["channel"]
            try:
                member_ids = {m["user_id"] for m in item["members"]}
                # Only one-on-one DMs; org rooms are also "messaging" but carry org_id
                if channel.get("org_id") is not None or len(member_ids) != 2:
                    continue
                other_id = next(i for i in member_ids if i != uid)
                other = db.session.get(User, int(other_id))
                if other is None:
                    continue
                a_ok, _ = can_send_message(user, other)
                b_ok, _ = can_send_message(other, user)
                frozen = not (a_ok and b_ok)
                if bool(channel.get("frozen")) != frozen:
                    get_chat().channel("messaging", channel["id"]).update_partial(
                        to_set={"frozen": frozen}
                    )
            except Exception:
                current_app.logger.exception(
                    "Could not refresh DM %s for user %s", channel.get("id"), uid
                )
        if len(batch) < 30:
            break
        offset += 30


def refresh_dm_frozen(user_a, user_b):
    """Freeze the DM between two users unless both may currently message each other."""
    a_ok, _ = can_send_message(user_a, user_b)
    b_ok, _ = can_send_message(user_b, user_a)
    set_dm_frozen(user_a.id, user_b.id, not (a_ok and b_ok))


def set_dm_frozen(user_a_id, user_b_id, frozen):
    """Freeze or unfreeze the direct conversation between two users, if one exists."""
    a, b = str(user_a_id), str(user_b_id)
    try:
        resp = get_chat().query_channels(
            {"type": "messaging", "members": {"$in": [a]}}, limit=30
        )
        found = 0
        for item in resp["channels"]:
            member_ids = {m["user_id"] for m in item["members"]}
            if member_ids == {a, b}:
                get_chat().channel("messaging", item["channel"]["id"]).update_partial(
                    to_set={"frozen": frozen}
                )
                found += 1
        current_app.logger.info(
            "DM freeze=%s for %s/%s: updated %d channel(s)", frozen, a, b, found
        )
    except Exception:
        current_app.logger.exception(
            "Could not update DM freeze for users %s and %s", a, b
        )


@chat_bp.post("/dm/<int:user_id>")
@login_required
def start_dm(user_id):
    """Get or create a direct conversation between the current user and another user."""
    me = g.current_user
    other = db.session.get(User, user_id)
    if other is None:
        return jsonify(error="User not found."), 404

    allowed, reason = can_send_message(me, other)
    if not allowed:
        return jsonify(error=reason), 403

    get_chat().upsert_user({"id": str(other.id), "name": other.display_name})
    channel = get_chat().channel(
        "messaging", data={"members": [str(me.id), str(other.id)]}
    )
    resp = channel.create(str(me.id))
    return jsonify(channel_id=resp["channel"]["id"], cid=resp["channel"]["cid"]), 200


def _default_chat_id(org_id):
    return f"org-{org_id}"


def _staff_ids(organization):
    ids = {str(organization.owner_id)}
    ids.update(str(o.id) for o in organization.organizers)
    return ids


def _upsert_users(users):
    for u in users:
        get_chat().upsert_user({"id": str(u.id), "name": u.display_name})


# --- Organization Chat Management ---


def _org_channels(org_id):
    """All Stream channels (as query results) belonging to an organization."""
    results, offset = [], 0
    while True:
        resp = get_chat().query_channels(
            {"type": "messaging", "org_id": org_id}, limit=30, offset=offset
        )
        batch = resp["channels"]
        results.extend(batch)
        if len(batch) < 30:
            return results
        offset += 30


def _get_org_channel(org_id, channel_id):
    resp = get_chat().query_channels(
        {"type": "messaging", "id": channel_id, "org_id": org_id}, limit=1
    )
    if not resp["channels"]:
        return None
    return get_chat().channel("messaging", channel_id)


def _get_org_channel_item(org_id, channel_id):
    """The org room's query result (channel + members), or None."""
    resp = get_chat().query_channels(
        {"type": "messaging", "id": channel_id, "org_id": org_id}, limit=1
    )
    return resp["channels"][0] if resp["channels"] else None


def create_org_chat(organization, creator_id, name, member_ids=None, is_default=False):
    """Create a chat. Staff are always members and moderators."""
    staff = _staff_ids(organization)
    if is_default:
        members = {str(m.id) for m in organization.all_members}
    else:
        members = {str(i) for i in (member_ids or [])}
    members |= staff

    _upsert_users(m for m in organization.all_members if str(m.id) in members)

    channel_id = (
        _default_chat_id(organization.id)
        if is_default
        else f"org-{organization.id}-{uuid.uuid4().hex[:12]}"
    )
    channel = get_chat().channel(
        "messaging",
        channel_id,
        data={
            "name": name,
            "members": sorted(members),
            "org_id": organization.id,
            "is_default": is_default,
        },
    )
    channel.create(str(creator_id))
    channel.add_moderators(sorted(staff))
    return channel


def default_org_chat(organization):
    """Idempotent and best-effort: never breaks the caller if Stream is down/unset."""
    try:
        channel = create_org_chat(
            organization,
            organization.owner_id,
            f"{organization.title}-General",
            is_default=True,
        )
        channel.update_partial(to_set={"org_id": organization.id, "is_default": True})
        return True
    except Exception:
        current_app.logger.exception(
            "Could not create default chat for org %s", organization.id
        )
        return False


def add_member_to_org_chat(org_id, user):
    """New org members join the default chat only."""
    channel = _get_org_channel(org_id, _default_chat_id(org_id))
    if channel is None:
        return False
    get_chat().upsert_user({"id": str(user.id), "name": user.display_name})
    channel.add_members([str(user.id)])
    return True


def remove_member_from_org_chat(org_id, user_id):
    """Remove a user from every chat in the organization."""
    removed = False
    for item in _org_channels(org_id):
        get_chat().channel("messaging", item["channel"]["id"]).remove_members(
            [str(user_id)]
        )
        removed = True
    return removed


def sync_org_chat_role(org_id, user, is_staff):
    """Call after promote/demote/transfer. Staff join and moderate every chat."""
    uid = str(user.id)
    get_chat().upsert_user({"id": uid, "name": user.display_name})
    for item in _org_channels(org_id):
        data = item["channel"]
        channel = get_chat().channel("messaging", data["id"])
        if is_staff:
            channel.add_members([uid])
            channel.add_moderators([uid])
        elif data.get("is_default"):
            channel.demote_moderators([uid])
        else:
            channel.remove_members([uid])


def delete_existing_org_chat(org_id):
    """Delete every chat of an organization."""
    items = _org_channels(org_id)
    for item in items:
        get_chat().channel("messaging", item["channel"]["id"]).delete(hard=True)
    return bool(items)


@chat_bp.post("/org/<int:org_id>/chats/<channel_id>/moderators/<int:user_id>")
@login_required
@organizer_required
def add_room_moderator(org_id, channel_id, user_id):
    """Organizer makes a room member a moderator of that room."""
    item = _get_org_channel_item(org_id, channel_id)
    if item is None:
        return jsonify(error="Chat not found"), 404
    if str(user_id) not in {m["user_id"] for m in item["members"]}:
        return jsonify(error="User is not a member of this chat"), 400
    get_chat().channel("messaging", channel_id).add_moderators([str(user_id)])
    return jsonify(success=True), 200


@chat_bp.delete("/org/<int:org_id>/chats/<channel_id>/moderators/<int:user_id>")
@login_required
@organizer_required
def remove_room_moderator(org_id, channel_id, user_id):
    """Organizer removes a member's moderator role in a room (staff stay moderators)."""
    organization = db.session.get(Organization, org_id)
    if str(user_id) in _staff_ids(organization):
        return jsonify(error="Owner and organizers are always moderators"), 400
    if _get_org_channel_item(org_id, channel_id) is None:
        return jsonify(error="Chat not found"), 404
    get_chat().channel("messaging", channel_id).demote_moderators([str(user_id)])
    return jsonify(success=True), 200


@chat_bp.get("/org/<int:org_id>/chats")
@login_required
@membership_required
def list_org_chats(org_id):
    """List every chat in the organization."""
    organization = db.session.get(Organization, org_id)
    is_staff = g.current_user.id == organization.owner_id or (
        g.current_user in organization.organizers
    )
    user_id = str(g.current_user.id)
    chats = []
    for chat in _org_channels(org_id):
        channel = chat["channel"]
        member_ids = [member["user_id"] for member in chat["members"]]
        moderator_ids = [
            member["user_id"]
            for member in chat["members"]
            if member.get("is_moderator")
            or member.get("channel_role") == "channel_moderator"
        ]
        if not is_staff and user_id not in member_ids:
            continue
        custom_data = channel.get("custom")
        if not isinstance(custom_data, dict):
            custom_data = {}
        chats.append(
            {
                "channel_id": channel["id"],
                "cid": channel["cid"],
                "name": channel.get("name") or custom_data.get("name"),
                "is_default": bool(
                    channel.get("is_default", custom_data.get("is_default", False))
                ),
                "member_ids": member_ids,
                "moderator_ids": moderator_ids,
            }
        )
    return jsonify(chats=chats), 200


@chat_bp.post("/org/<int:org_id>/chats")
@login_required
@organizer_required
def create_extra_org_chat(org_id):
    organization = db.session.get(Organization, org_id)
    if organization is None:
        return jsonify(error="Organization not found"), 404
    if organization.is_archived:
        return jsonify(error="Archived organizations are view-only"), 403

    data = request.get_json(silent=True) or {}
    name = data.get("name")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
        return jsonify(error="name is required (max 100 characters)"), 400

    valid_ids = {m.id for m in organization.all_members}
    member_ids = data.get("member_ids", [])
    if not isinstance(member_ids, list) or not all(
        isinstance(i, int) and i in valid_ids for i in member_ids
    ):
        return jsonify(error="member_ids must all be members of this organization"), 400

    channel = create_org_chat(organization, g.current_user.id, name.strip(), member_ids)
    return jsonify(channel_id=channel.id, cid=f"messaging:{channel.id}"), 201


@chat_bp.patch("/org/<int:org_id>/chats/<channel_id>")
@login_required
@organizer_required
def rename_org_chat(org_id, channel_id):
    channel = _get_org_channel(org_id, channel_id)
    if channel is None:
        return jsonify(error="Chat not found"), 404
    name = (request.get_json(silent=True) or {}).get("name")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
        return jsonify(error="name is required (max 100 characters)"), 400
    channel.update_partial(to_set={"name": name.strip()})
    return jsonify(success=True), 200


@chat_bp.delete("/org/<int:org_id>/chats/<channel_id>")
@login_required
@organizer_required
def delete_org_chat(org_id, channel_id):
    if channel_id == _default_chat_id(org_id):
        return jsonify(error="The default chat can't be deleted"), 400
    channel = _get_org_channel(org_id, channel_id)
    if channel is None:
        return jsonify(error="Chat not found."), 404
    channel.delete(hard=True)
    return jsonify(success=True), 200


@chat_bp.post("/org/<int:org_id>/chats/<channel_id>/members/<int:user_id>")
@login_required
@organizer_required
def add_chat_member(org_id, channel_id, user_id):
    organization = db.session.get(Organization, org_id)
    user = db.session.get(User, user_id)
    if user is None or user not in organization.all_members:
        return jsonify(error="User is not a member of this organization"), 400
    channel = _get_org_channel(org_id, channel_id)
    if channel is None:
        return jsonify(error="Chat not found"), 404
    get_chat().upsert_user({"id": str(user.id), "name": user.display_name})
    channel.add_members([str(user.id)])
    return jsonify(success=True), 200


@chat_bp.delete("/org/<int:org_id>/chats/<channel_id>/members/<int:user_id>")
@login_required
@organizer_required
def remove_chat_member(org_id, channel_id, user_id):
    if channel_id == _default_chat_id(org_id):
        return jsonify(
            error="Remove user from the organization to remove from the default chat"
        ), 400
    organization = db.session.get(Organization, org_id)
    if user_id in {int(i) for i in _staff_ids(organization)}:
        return jsonify(error="Owner and organizers can't be removed from chats"), 400
    channel = _get_org_channel(org_id, channel_id)
    if channel is None:
        return jsonify(error="Chat not found"), 404
    channel.remove_members([str(user_id)])
    return jsonify(success=True), 200


@chat_bp.delete("/org/<int:org_id>/chats/<channel_id>/messages/<message_id>")
@login_required
@membership_required
def delete_org_chat_message(org_id, channel_id, message_id):
    """Staff or a room moderator deletes any message in an org chat."""
    item = _get_org_channel_item(org_id, channel_id)
    if item is None:
        return jsonify(error="Chat not found."), 404

    uid = str(g.current_user.id)
    organization = db.session.get(Organization, org_id)
    member = next((m for m in item["members"] if m["user_id"] == uid), None)
    is_room_moderator = member is not None and (
        member.get("is_moderator") or member.get("channel_role") == "channel_moderator"
    )
    if uid not in _staff_ids(organization) and not is_room_moderator:
        return jsonify(error="Only moderators can delete messages"), 403

    try:
        msg = get_chat().get_message(message_id)["message"]
    except Exception:
        return jsonify(error="Message not found."), 404

    # Make sure the message really belongs to this org's channel
    if msg.get("cid") != f"messaging:{channel_id}":
        return jsonify(error="Message not found."), 404

    get_chat().delete_message(message_id)  # soft delete: shows as deleted for everyone
    current_app.logger.info(
        "User %s deleted message %s in %s", g.current_user.id, message_id, channel_id
    )
    return jsonify(success=True), 200


# @chat_bp.cli.command("backfill-org-chats")
# def backfill_org_chats():
#     """Create default chats for existing orgs and tag old ones with org_id."""
#     for org in db.session.execute(db.select(Organization)).scalars():
#         ok = default_org_chat(org)
#         click.echo(f"org {org.id}: {'ok' if ok else 'FAILED'}")

# --- Group Chat Management ---


@chat_bp.post("/groups")
@login_required
def create_group():
    """Create a group chat with the current user and two or more friends."""
    me = g.current_user
    body = request.get_json(silent=True) or {}
    name = body.get("name")
    name = name.strip() if isinstance(name, str) else ""
    try:
        member_ids = {int(i) for i in body.get("member_ids", [])} - {me.id}
    except TypeError, ValueError:
        return jsonify(error="member_ids must be a list of user IDs."), 400

    if not name or len(name) > MAX_GROUP_NAME_LENGTH:
        return jsonify(
            error=(
                "Group name is required and must be at most "
                f"{MAX_GROUP_NAME_LENGTH} characters long."
            )
        ), 400
    if len(member_ids) < 2:
        return jsonify(error="Select at least two friends."), 400

    others = db.session.scalars(db.select(User).where(User.id.in_(member_ids))).all()
    if len(others) != len(member_ids):
        return jsonify(error="User not found."), 404
    for other in others:
        allowed, reason = can_send_message(me, other)
        if not allowed:
            return jsonify(error=f"{other.display_name}: {reason}"), 403

    everyone = [me, *others]
    get_chat().upsert_users(
        [{"id": str(u.id), "name": u.display_name} for u in everyone]
    )

    channel = get_chat().channel(
        GROUP_TYPE,
        f"group-{uuid4()}",
        data={
            "name": name,
            "members": [str(u.id) for u in everyone],
            "owner_id": str(me.id),
        },
    )
    resp = channel.create(str(me.id))

    return jsonify(
        channel_id=resp["channel"]["id"],
        cid=resp["channel"]["cid"],
        name=name,
        owner_id=me.id,
        member_ids=[u.id for u in everyone],
    ), 201


@chat_bp.post("/groups/<channel_id>/leave")
@login_required
def leave_group(channel_id):
    """
    Leave a group. Ownership passes on if the owner leaves;
    the last member deletes it.
    """
    me = g.current_user
    uid = str(me.id)
    group = get_group(channel_id)
    if group is None or uid not in group["member_ids"]:
        return jsonify(error="Group not found."), 404

    channel = get_chat().channel(GROUP_TYPE, channel_id)
    remaining = [m for m in group["members"] if m["user_id"] != uid]

    if not remaining:
        channel.delete(hard=True)
        return jsonify(left=True, deleted=True), 200

    if group["owner_id"] == uid:
        # Longest-standing member; user_id breaks ties for members added at creation
        new_owner = min(remaining, key=lambda m: (m["created_at"], int(m["user_id"])))
        channel.update_partial(to_set={"owner_id": new_owner["user_id"]})

    channel.remove_members(
        [uid], message={"text": f"{me.display_name} left the group", "user_id": uid}
    )
    return jsonify(left=True, deleted=False), 200


@chat_bp.post("/groups/<channel_id>/members")
@login_required
def add_group_members(channel_id):
    me = g.current_user
    uid = str(me.id)
    data, members = load_group_as_member(channel_id, uid)
    if not is_owner(data, uid):
        return {"error": "Only the group owner can add members"}, 403

    user_ids = (request.get_json(silent=True) or {}).get("user_ids")
    if not isinstance(user_ids, list) or not all(isinstance(u, int) for u in user_ids):
        return {"error": "user_ids must be a list of user ids"}, 400

    new_ids = [u for u in set(user_ids) if str(u) not in members]
    users = (
        db.session.execute(select(User).where(User.id.in_(new_ids))).scalars().all()
        if new_ids
        else []
    )
    if len(users) != len(new_ids):
        return {"error": "One or more users don't exist"}, 404

    not_friends = [u.id for u in users if not are_friends(me, u)]
    if not_friends:
        return {"error": "You can only add friends", "user_ids": not_friends}, 400

    if new_ids:
        get_chat().channel(GROUP_TYPE, channel_id).add_members(
            [str(u) for u in new_ids]
        )
    return {"added": new_ids}, 200


@chat_bp.delete("/groups/<channel_id>/members/<int:user_id>")
@login_required
def remove_group_member(channel_id, user_id):
    """Owner removes a member from a group chat."""
    me = g.current_user
    uid = str(me.id)
    data, members = load_group_as_member(channel_id, uid)
    if not is_owner(data, uid):
        return {"error": "Only the group owner can remove members"}, 403
    if user_id == me.id:
        return {"error": "Use leave to remove yourself"}, 400
    if str(user_id) not in members:
        return {"error": "That user isn't in this group"}, 404

    get_chat().channel(GROUP_TYPE, channel_id).remove_members([str(user_id)])
    return "", 204


@chat_bp.patch("/groups/<channel_id>")
@login_required
def rename_group(channel_id):
    """Owner renames a group chat."""
    me = g.current_user
    uid = str(me.id)
    data, _ = load_group_as_member(channel_id, uid)
    if not is_owner(data, uid):
        return {"error": "Only the group owner can rename the group"}, 403
    body = request.get_json(silent=True) or {}
    name = body.get("name")
    name = name.strip() if isinstance(name, str) else ""
    if not name:
        return {"error": "Group name can't be empty"}, 400
    if len(name) > MAX_GROUP_NAME_LENGTH:
        return {
            "error": f"Group name must be {MAX_GROUP_NAME_LENGTH} characters or fewer"
        }, 400

    get_chat().channel(GROUP_TYPE, channel_id).update_partial(to_set={"name": name})
    return {"name": name}, 200


@chat_bp.post("/<channel_type>/<channel_id>/share-trip")
@login_required
def share_trip(channel_type, channel_id):
    """Share a trip the user participates in to a DM or group chat they're in."""
    me = g.current_user
    uid = str(me.id)
    if channel_type not in SHAREABLE_TYPES:
        return {"error": "Can't share trips to this conversation"}, 404

    trip_id = (request.get_json(silent=True) or {}).get("trip_id")
    if not isinstance(trip_id, int):
        return {"error": "trip_id must be a trip id"}, 400

    # only trip participants can share. Same 404 either way, so trip ids aren't leaked.
    trip = db.session.get(Trip, trip_id)
    if trip is None or not (
        trip.owner_id == me.id or is_trip_participant(trip.id, me.id)
    ):
        return {"error": "Trip not found"}, 404

    # must be a member of the conversation
    resp = get_chat().query_channels({"type": channel_type, "id": channel_id}, limit=1)
    if not resp["channels"]:
        return {"error": "Conversation not found"}, 404
    item = resp["channels"][0]
    if uid not in {m["user_id"] for m in item["members"]}:
        return {"error": "Conversation not found"}, 404
    if item["channel"].get("frozen"):  # blocked DMs from 36a
        return {"error": "You can't send messages in this conversation."}, 403

    sent = (
        get_chat()
        .channel(channel_type, channel_id)
        .send_message(
            {
                "text": f"Shared a trip: {trip.title}",
                "shared_trip": {
                    "id": trip.id,
                    "name": trip.title,
                    "start_date": trip.start_date.isoformat()
                    if trip.start_date
                    else None,
                    "end_date": trip.end_date.isoformat() if trip.end_date else None,
                },
            },
            uid,
        )
    )
    recipient_ids = list({int(m["user_id"]) for m in item["members"]} - {me.id})
    if recipient_ids:
        notify_shared_itinerary(trip.id, me.display_name, recipient_ids)
        db.session.commit()
    return {"message_id": sent["message"]["id"]}, 201


@chat_bp.post("/<channel_type>/<channel_id>/messages/<message_id>/mentions")
@login_required
def notify_mentions(channel_type, channel_id, message_id):
    """Notify users mentioned in a message the current user just sent.

    The message is re-read from Stream, so the client can't fake who it mentions.
    """
    me = g.current_user
    uid = str(me.id)
    if channel_type not in SHAREABLE_TYPES:
        return {"error": "Conversation not found"}, 404

    try:
        message = get_chat().get_message(message_id)["message"]
    except Exception:
        return {"error": "Message not found"}, 404
    if (
        message.get("cid") != f"{channel_type}:{channel_id}"
        or message.get("user", {}).get("id") != uid
    ):
        return {"error": "Message not found"}, 404

    resp = get_chat().query_channels({"type": channel_type, "id": channel_id}, limit=1)
    if not resp["channels"]:
        return {"error": "Conversation not found"}, 404
    item = resp["channels"][0]
    member_ids = {m["user_id"] for m in item["members"]}
    if uid not in member_ids:
        return {"error": "Conversation not found"}, 404

    # Only current members, never yourself
    mentioned_ids = {u["id"] for u in message.get("mentioned_users", [])} & member_ids
    mentioned_ids.discard(uid)

    link = f"/messages?c={channel_id}&m={message_id}"

    channel_data = item["channel"]
    custom = channel_data.get("custom")
    custom = custom if isinstance(custom, dict) else {}
    where = channel_data.get("name") or custom.get("name") or "a direct message"
    text = message.get("text", "")
    snippet = (
        text
        if len(text) <= MENTION_SNIPPET_LENGTH
        else text[:MENTION_SNIPPET_LENGTH] + "…"
    )
    notification_text = f'{me.display_name} mentioned you in {where}: "{snippet}"'[:255]

    # Build recipient list: exclude blocked users and those already notified for this
    # message. The Notification.link dedup covers site/both users; email-only users
    # have no Notification row so duplicate API calls could re-send their email, but
    # that is an unlikely client-side error that is out of scope for this sprint.
    candidate_ids = [
        int(i)
        for i in mentioned_ids
        if not is_blocked_between(me.id, int(i))
        and not db.session.execute(
            select(Notification.id).where(
                Notification.user_id == int(i), Notification.link == link
            )
        ).first()
    ]

    recipient_users = (
        db.session.execute(select(User).where(User.id.in_(candidate_ids)))
        .scalars()
        .all()
    )

    notified = []
    for recipient in recipient_users:
        notify_mention(recipient.id, notification_text, link=link)
        notified.append(recipient.id)

    db.session.commit()
    return {"notified": notified}, 201


@chat_bp.cli.command("setup-permissions")
@click.option(
    "--dry-run", is_flag=True, help="Print the grants without changing Stream."
)
def setup_permissions(dry_run):
    """
    Configure Stream so only the backend can create chats or change members.
    """
    chat = get_chat()
    messaging = chat.get_channel_type("messaging")["grants"]

    dm_grants = {"user": _strip(messaging["user"], DM_BACKEND_ONLY)}
    group_grants = {
        role: _strip(messaging.get(role, []), GROUP_BACKEND_ONLY)
        for role in CLIENT_ROLES
    }

    if dry_run:
        for label, grants in (("messaging", dm_grants), (GROUP_TYPE, group_grants)):
            for role, perms in grants.items():
                click.echo(f"[{label}] {role}: {', '.join(sorted(perms)) or '(none)'}")
        return

    chat.update_channel_type("messaging", grants=dm_grants)
    click.echo("Stream messaging permissions updated.")

    try:
        chat.get_channel_type(GROUP_TYPE)
        exists = True
    except StreamAPIException:
        exists = False

    group_config = {
        "grants": group_grants,
        "max_message_length": 2000,
        "read_events": True,
    }

    if exists:
        chat.update_channel_type(GROUP_TYPE, **group_config)
        click.echo(f"Stream '{GROUP_TYPE}' channel type updated.")
    else:
        chat.create_channel_type({"name": GROUP_TYPE, **group_config})
        click.echo(f"Stream '{GROUP_TYPE}' channel type created.")


@chat_bp.cli.command("reset-dev")
@click.confirmation_option(prompt="Delete ALL channels in this Stream app?")
def reset_dev():
    """Delete every DM and group channel. Run after wiping your local database."""
    chat = get_chat()
    click.echo(f"Stream app: {os.environ['STREAM_API_KEY']}")

    cids, offset = [], 0
    while True:
        resp = chat.query_channels(
            {"type": {"$in": ["messaging", GROUP_TYPE]}}, limit=30, offset=offset
        )
        batch = [c["channel"]["cid"] for c in resp["channels"]]
        if not batch:
            break
        cids += batch
        offset += len(batch)

    for i in range(0, len(cids), 100):  # Stream deletes up to 100 per call
        chat.delete_channels(cids[i : i + 100], hard_delete=True)
    click.echo(f"Deleted {len(cids)} channel(s).")
