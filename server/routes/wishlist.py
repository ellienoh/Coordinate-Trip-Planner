"""Wish-list routes: the logged-in user's saved travel destinations."""

from flask import Blueprint, g, jsonify, request
from sqlalchemy import func, select

from auth_utils import login_required
from extensions import db
from models import WishlistItem

wishlist_bp = Blueprint("wishlist", __name__, url_prefix="/api/wishlist")

MAX_DESTINATION_LENGTH = 500
MAX_ITEMS_PER_USER = 50


def item_to_dict(item: WishlistItem) -> dict:
    """Return a wish-list item as a JSON-friendly dictionary."""
    return {
        "id": item.id,
        "destination": item.destination,
        "created_at": item.created_at.isoformat(),
    }


@wishlist_bp.get("")
@login_required
def list_wishlist():
    """Return the logged-in user's wish-list, oldest first."""
    items = (
        db.session.execute(
            select(WishlistItem)
            .where(WishlistItem.user_id == g.current_user.id)
            .order_by(WishlistItem.created_at, WishlistItem.id)
        )
        .scalars()
        .all()
    )
    return jsonify(items=[item_to_dict(item) for item in items]), 200


@wishlist_bp.post("")
@login_required
def add_wishlist_item():
    """Add a destination to the logged-in user's wish-list."""
    data = request.get_json(silent=True)
    raw = data.get("destination") if isinstance(data, dict) else None
    destination = " ".join(raw.split()) if isinstance(raw, str) else ""

    if not 1 <= len(destination) <= MAX_DESTINATION_LENGTH:
        return (
            jsonify(
                error=f"Destination must be 1-{MAX_DESTINATION_LENGTH} characters."
            ),
            400,
        )

    user_id = g.current_user.id
    count = db.session.execute(
        select(func.count())
        .select_from(WishlistItem)
        .where(WishlistItem.user_id == user_id)
    ).scalar_one()
    if count >= MAX_ITEMS_PER_USER:
        return (
            jsonify(error=f"Wish-list is full ({MAX_ITEMS_PER_USER} destinations)."),
            400,
        )

    duplicate = db.session.execute(
        select(WishlistItem.id).where(
            WishlistItem.user_id == user_id,
            func.lower(WishlistItem.destination) == destination.lower(),
        )
    ).first()
    if duplicate:
        return jsonify(error="That destination is already on your wish-list."), 409

    item = WishlistItem(user_id=user_id, destination=destination)
    db.session.add(item)
    db.session.commit()
    return jsonify(item_to_dict(item)), 201


@wishlist_bp.delete("/<int:item_id>")
@login_required
def remove_wishlist_item(item_id):
    """Remove one of the logged-in user's wish-list destinations."""
    item = db.session.execute(
        select(WishlistItem).where(
            WishlistItem.id == item_id,
            WishlistItem.user_id == g.current_user.id,
        )
    ).scalar()
    if item is None:
        return jsonify(error="Wish-list item not found."), 404

    db.session.delete(item)
    db.session.commit()
    return jsonify(message="Removed."), 200
