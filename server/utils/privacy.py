"""Blocking and direct-message privacy checks."""

from sqlalchemy import and_, or_, select

from extensions import db
from models import FriendRequest, UserBlock

# The choices for "who can send me direct messages"
DM_OPTIONS = ("anyone", "mutual_friends", "friends", "nobody")

# The choices for "who can see my friends list"
FRIENDS_LIST_VISIBILITY_OPTIONS = ("everyone", "friends", "nobody")

BLOCKED_BY_THEM_MESSAGE = "You have been blocked by this user."
YOU_BLOCKED_MESSAGE = "You have blocked this user. Unblock them to interact."


def _has_blocked(blocker_id, blocked_id):
    """Return True if blocker_id has blocked blocked_id."""
    row = db.session.execute(
        select(UserBlock.id).where(
            UserBlock.blocker_id == blocker_id,
            UserBlock.blocked_id == blocked_id,
        )
    ).first()
    return row is not None


def is_blocked_between(id_a, id_b):
    """Return True if either of the two users has blocked the other."""
    return _has_blocked(id_a, id_b) or _has_blocked(id_b, id_a)


def get_block_message(my_id, other_id):
    """Return the error message to show me if a block stops us, else None."""
    if _has_blocked(other_id, my_id):
        return BLOCKED_BY_THEM_MESSAGE
    if _has_blocked(my_id, other_id):
        return YOU_BLOCKED_MESSAGE
    return None


def get_friend_usernames(username):
    """Return the set of usernames this user is friends with."""
    rows = (
        db.session.execute(
            select(FriendRequest).where(
                FriendRequest.status == "accepted",
                or_(
                    FriendRequest.requester_username == username,
                    FriendRequest.requestee_username == username,
                ),
            )
        )
        .scalars()
        .all()
    )
    return {
        r.requestee_username
        if r.requester_username == username
        else r.requester_username
        for r in rows
    }


def are_friends(user_a, user_b):
    """Return True if the two users have an accepted friend request either way."""
    a, b = user_a.username, user_b.username
    row = db.session.execute(
        select(FriendRequest.id).where(
            FriendRequest.status == "accepted",
            or_(
                and_(
                    FriendRequest.requester_username == a,
                    FriendRequest.requestee_username == b,
                ),
                and_(
                    FriendRequest.requester_username == b,
                    FriendRequest.requestee_username == a,
                ),
            ),
        )
    ).first()
    return row is not None


def can_send_message(sender, recipient):
    """Decide if sender may message recipient. Returns (allowed, reason)."""
    if sender.id == recipient.id:
        return False, "You can't message yourself."

    # A block always wins, whatever the privacy setting says
    block_message = get_block_message(sender.id, recipient.id)
    if block_message:
        return False, block_message

    setting = recipient.dm_privacy
    if setting == "anyone":
        return True, ""
    if setting == "nobody":
        return False, "This user is not accepting messages."

    if are_friends(sender, recipient):
        return True, ""

    if setting == "mutual_friends":
        # Not friends, but allowed if they share at least one friend
        sender_friends = get_friend_usernames(sender.username)
        recipient_friends = get_friend_usernames(recipient.username)
        if sender_friends & recipient_friends:
            return True, ""
        return False, "This user only accepts messages from friends and mutual friends."

    return False, "This user only accepts messages from friends."
