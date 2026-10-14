"""Database models. Import every model here so migrations can find it."""

from models.activity import Activity
from models.friend_request import FriendRequest
from models.organization import Organization
from models.trip import Trip
from models.trip_invitation import TripInvitation
from models.trip_participant import TripParticipant
from models.user import User
from models.wishlist_item import WishlistItem

__all__ = [
    "Activity",
    "FriendRequest",
    "Organization",
    "Trip",
    "TripInvitation",
    "TripParticipant",
    "User",
    "WishlistItem",
]
