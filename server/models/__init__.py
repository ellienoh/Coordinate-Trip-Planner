"""Database models. Import every model here so migrations can find it."""

from models.friend_request import FriendRequest
from models.trip import Trip
from models.trip_invitation import TripInvitation
from models.user import User

__all__ = ["FriendRequest", "Trip", "TripInvitation", "User"]
