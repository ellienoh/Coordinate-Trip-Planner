"""Database models. Import every model here so migrations can find it."""

from models.activity import Activity
from models.bug_report import BugReport
from models.expense import TripExpense
from models.friend_request import FriendRequest
from models.notification import Notification
from models.organization import Organization
from models.organization_announcement import OrganizationAnnouncement
from models.organization_invitation import OrganizationInvitation
from models.profile_picture import ProfilePicture
from models.trip import Trip
from models.trip_access import TripAccess
from models.trip_availability import TripAvailability
from models.trip_invitation import TripInvitation
from models.trip_participant import TripParticipant
from models.trip_suggestion import TripSuggestion
from models.user import User
from models.user_block import UserBlock
from models.wishlist_item import WishlistItem

__all__ = [
    "Activity",
    "BugReport",
    "FriendRequest",
    "Notification",
    "Organization",
    "OrganizationAnnouncement",
    "OrganizationInvitation",
    "ProfilePicture",
    "Trip",
    "TripAccess",
    "TripAvailability",
    "TripExpense",
    "TripInvitation",
    "TripParticipant",
    "TripSuggestion",
    "User",
    "UserBlock",
    "WishlistItem",
]
