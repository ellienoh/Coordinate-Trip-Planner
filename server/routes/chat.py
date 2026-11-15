import os

import click
from flask import Blueprint, g, jsonify
from stream_chat import StreamChat

from auth_utils import login_required
from extensions import db
from models import User
from utils.privacy import can_send_message

chat_bp = Blueprint("chat", __name__, url_prefix="/api/chat")

STREAM_API_KEY = os.environ["STREAM_API_KEY"]
chat = StreamChat(api_key=STREAM_API_KEY, api_secret=os.environ["STREAM_API_SECRET"])


@chat_bp.get("/token")
@login_required
def chat_token():
    """Issue a Stream Chat token for the logged-in user."""
    user = g.current_user
    uid = str(user.id)
    chat.upsert_user({"id": uid, "name": user.display_name})
    return jsonify(api_key=STREAM_API_KEY, token=chat.create_token(uid)), 200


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

    chat.upsert_user({"id": str(other.id), "name": other.display_name})
    channel = chat.channel("messaging", data={"members": [str(me.id), str(other.id)]})
    resp = channel.create(str(me.id))
    return jsonify(channel_id=resp["channel"]["id"], cid=resp["channel"]["cid"]), 200


@chat_bp.cli.command("setup-permissions")
def setup_permissions():
    """Restrict Stream so only the backend can create DMs or change members."""
    remove = {"create-channel", "update-channel-members-owner"}
    ct = chat.get_channel_type("messaging")
    grants = [p for p in ct["grants"]["user"] if p not in remove]
    chat.update_channel_type("messaging", grants={"user": grants})
    click.echo("Stream messaging permissions updated.")
