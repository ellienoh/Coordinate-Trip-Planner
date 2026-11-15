import os

import click
from flask import Blueprint, g, jsonify
from stream_chat import StreamChat

from auth_utils import login_required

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


@chat_bp.cli.command("setup-permissions")
def setup_permissions():
    """Restrict Stream so only the backend can create DMs or change members."""
    remove = {"create-channel", "update-channel-members-owner"}
    ct = chat.get_channel_type("messaging")
    grants = [p for p in ct["grants"]["user"] if p not in remove]
    chat.update_channel_type("messaging", grants={"user": grants})
    click.echo("Stream messaging permissions updated.")
