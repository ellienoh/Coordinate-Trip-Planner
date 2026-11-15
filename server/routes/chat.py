import os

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
