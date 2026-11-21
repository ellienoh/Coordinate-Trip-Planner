import os
from functools import lru_cache

import click
from flask import Blueprint, current_app, g, jsonify
from stream_chat import StreamChat

from auth_utils import login_required, organizer_required
from extensions import db
from models import Organization, User
from utils.privacy import can_send_message

chat_bp = Blueprint("chat", __name__, url_prefix="/api/chat")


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


@chat_bp.post("/org_chat/<int:org_id>")
@login_required
@organizer_required
def start_org_chat(org_id):
    """Get or create a group chat for the current organization's members."""
    me = g.current_user
    organization = db.session.get(Organization, org_id)
    if organization is None:
        return jsonify(error="Organization not found."), 404

    for member in organization.all_members:
        get_chat().upsert_user({"id": str(member.id), "name": member.display_name})

    channel = get_chat().channel(
        "messaging",
        f"org-{organization.id}",
        data={
            "name": organization.title,
            "members": [str(member.id) for member in organization.all_members],
        },
    )
    resp = channel.create(str(me.id))
    channel.update({"name": organization.title})
    return jsonify(channel_id=resp["channel"]["id"], cid=resp["channel"]["cid"]), 200


def _existing_org_chat_channel(org_id):
    channel_id = f"org-{org_id}"
    response = get_chat().query_channels(
        {"type": "messaging", "id": channel_id}, limit=1
    )
    if not response["channels"]:
        return None
    return get_chat().channel("messaging", channel_id)


def add_member_to_org_chat(org_id, user):
    """Add an organization member to its chat if that chat already exists."""
    channel = _existing_org_chat_channel(org_id)
    if channel is None:
        return False

    get_chat().upsert_user({"id": str(user.id), "name": user.display_name})
    channel.add_members([str(user.id)])
    return True


def remove_member_from_org_chat(org_id, user_id):
    """Remove a user from an existing organization chat."""
    channel = _existing_org_chat_channel(org_id)
    if channel is None:
        return False

    channel.remove_members([str(user_id)])
    return True


def delete_existing_org_chat(org_id):
    """Delete an organization chat"""
    channel = _existing_org_chat_channel(org_id)
    if channel is None:
        return False
    channel.delete(hard=True)
    return True


@chat_bp.post("/org_chat/<int:org_id>/members/<int:user_id>")
@login_required
@organizer_required
def add_org_chat_member(org_id, user_id):
    """Add an organization member to its chat."""
    organization = db.session.get(Organization, org_id)
    user = db.session.get(User, user_id)
    if user is None:
        return jsonify(error="User not found."), 404
    if user not in organization.all_members:
        return jsonify(error="User is not a member of this organization."), 400
    if not add_member_to_org_chat(org_id, user):
        return jsonify(error="Organization chat not found."), 404
    return jsonify(success=True), 200


@chat_bp.delete("/org_chat/<int:org_id>/members/<int:user_id>")
@login_required
@organizer_required
def remove_org_chat_member(org_id, user_id):
    """Remove a user from an organization chat without changing org membership."""
    user = db.session.get(User, user_id)
    if user is None:
        return jsonify(error="User not found."), 404
    if not remove_member_from_org_chat(org_id, user_id):
        return jsonify(error="Organization chat not found."), 404
    return jsonify(success=True), 200


@chat_bp.delete("/org_chat/<int:org_id>")
@login_required
@organizer_required
def delete_org_chat(org_id):
    """Permanently delete an organization's chat for all of its members."""
    channel = _existing_org_chat_channel(org_id)
    if channel is None:
        return jsonify(error="Organization chat not found."), 404
    channel.delete(hard=True)
    return jsonify(success=True), 200


@chat_bp.cli.command("setup-permissions")
def setup_permissions():
    """Restrict Stream so only the backend can create DMs or change members."""
    remove = {"create-channel", "update-channel-members-owner"}
    ct = get_chat().get_channel_type("messaging")
    grants = [p for p in ct["grants"]["user"] if p not in remove]
    get_chat().update_channel_type("messaging", grants={"user": grants})
    click.echo("Stream messaging permissions updated.")
