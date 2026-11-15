"""Trip expense endpoints (Story #11)."""

from decimal import Decimal, InvalidOperation

from flask import Blueprint, g, jsonify, request
from sqlalchemy import select

from auth_utils import login_required
from extensions import db
from models import Trip, TripExpense
from utils.notifications import notify_over_budget
from utils.permissions import (
    can_edit_trip,
    is_org_member,
    is_organization_trip,
    is_trip_participant,
)

expenses_bp = Blueprint("expenses", __name__, url_prefix="/api/trips/<int:trip_id>")

_MAX_AMOUNT = Decimal("99999999.99")


def _expense_to_dict(expense: TripExpense) -> dict:
    return {
        "id": expense.id,
        "name": expense.name,
        "category": expense.category,
        "amount": str(expense.amount),
        "created_by_username": expense.creator.username,
        "created_at": expense.created_at.isoformat(),
    }


def _build_summary(expenses: list, trip: Trip) -> dict:
    """Compute running total, remaining amount, and over-budget flag."""
    total = sum((Decimal(str(e.amount)) for e in expenses), Decimal("0"))
    if trip.budget is not None:
        budget = Decimal(str(trip.budget))
        return {
            "total": str(total),
            "budget": str(budget),
            "remaining": str(budget - total),
            "is_over_budget": total > budget,
        }
    return {
        "total": str(total),
        "budget": None,
        "remaining": None,
        "is_over_budget": False,
    }


def _require_participant(trip_id: int):
    """Return (trip, None) if the current user is owner or accepted participant.

    Pending invitees and unrelated users are denied.
    Mirrors availability._require_member.
    """
    trip = db.session.get(Trip, trip_id)
    if trip is None:
        return None, (jsonify(error="Trip not found"), 404)
    user_id = g.current_user.id
    if user_id == trip.owner_id:
        return trip, None
    if is_organization_trip(trip):
        if trip.organization_id and is_org_member(trip.organization_id, user_id):
            return trip, None
        return None, (jsonify(error="Permission denied"), 403)
    if is_trip_participant(trip_id, user_id):
        return trip, None
    return None, (jsonify(error="Permission denied"), 403)


def _parse_amount(raw):
    """Return (Decimal, None) on success or (None, error_response) on failure."""
    if raw is None:
        return None, (jsonify(error="amount is required"), 400)
    try:
        value = Decimal(str(raw))
        if not value.is_finite():
            raise InvalidOperation
    except (InvalidOperation, ValueError, TypeError):  # fmt: skip
        return None, (jsonify(error="amount must be a valid number"), 400)
    if value <= 0:
        return None, (jsonify(error="amount must be a positive number"), 400)
    if value > _MAX_AMOUNT:
        return None, (jsonify(error="amount is too large"), 400)
    _, _, exp = value.as_tuple()
    if exp < -2:
        return None, (
            jsonify(error="amount cannot have more than 2 decimal places"),
            400,
        )
    return value, None


def _fetch_expenses(trip_id: int) -> list:
    return (
        db.session.execute(
            select(TripExpense)
            .where(TripExpense.trip_id == trip_id)
            .order_by(TripExpense.created_at)
        )
        .scalars()
        .all()
    )


@expenses_bp.get("/expenses")
@login_required
def get_expenses(trip_id):
    """Return all expenses, running total, and budget info.

    Owner and participants only.
    """
    trip, err = _require_participant(trip_id)
    if err:
        return err

    expenses = _fetch_expenses(trip_id)
    return jsonify(
        expenses=[_expense_to_dict(e) for e in expenses],
        **_build_summary(expenses, trip),
    ), 200


@expenses_bp.post("/expenses")
@login_required
def create_expense(trip_id):
    """Add an expense to a trip. Owner or participant with editing permission only."""
    trip, err = _require_participant(trip_id)
    if err:
        return err
    if not can_edit_trip(g.current_user.id, trip):
        return jsonify(error="Permission denied"), 403

    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    category = str(data.get("category", "")).strip()

    if not name:
        return jsonify(error="name is required"), 400
    if not category:
        return jsonify(error="category is required"), 400

    amount, err = _parse_amount(data.get("amount"))
    if err:
        return err

    was_over = _build_summary(_fetch_expenses(trip_id), trip)["is_over_budget"]

    expense = TripExpense(
        trip_id=trip_id,
        created_by=g.current_user.id,
        name=name,
        category=category,
        amount=amount,
    )
    db.session.add(expense)
    db.session.commit()

    expenses = _fetch_expenses(trip_id)
    summary = _build_summary(expenses, trip)
    if not was_over and summary["is_over_budget"]:
        notify_over_budget(trip_id, g.current_user.id)
    return jsonify(expense=_expense_to_dict(expense), **summary), 201


@expenses_bp.patch("/expenses/<int:expense_id>")
@login_required
def update_expense(trip_id, expense_id):
    """Update an expense. Owner or participant with editing permission only."""
    trip, err = _require_participant(trip_id)
    if err:
        return err
    if not can_edit_trip(g.current_user.id, trip):
        return jsonify(error="Permission denied"), 403

    expense = db.session.get(TripExpense, expense_id)
    if expense is None or expense.trip_id != trip_id:
        return jsonify(error="Expense not found"), 404

    was_over = _build_summary(_fetch_expenses(trip_id), trip)["is_over_budget"]

    data = request.get_json(silent=True) or {}

    if "name" in data:
        name = str(data["name"]).strip()
        if not name:
            return jsonify(error="name cannot be empty"), 400
        expense.name = name

    if "category" in data:
        category = str(data["category"]).strip()
        if not category:
            return jsonify(error="category cannot be empty"), 400
        expense.category = category

    if "amount" in data:
        amount, err = _parse_amount(data["amount"])
        if err:
            return err
        expense.amount = amount

    db.session.commit()

    expenses = _fetch_expenses(trip_id)
    summary = _build_summary(expenses, trip)
    if not was_over and summary["is_over_budget"]:
        notify_over_budget(trip_id, g.current_user.id)
    return jsonify(expense=_expense_to_dict(expense), **summary), 200


@expenses_bp.delete("/expenses/<int:expense_id>")
@login_required
def delete_expense(trip_id, expense_id):
    """Delete an expense. Owner or participant with editing permission only."""
    trip, err = _require_participant(trip_id)
    if err:
        return err
    if not can_edit_trip(g.current_user.id, trip):
        return jsonify(error="Permission denied"), 403

    expense = db.session.get(TripExpense, expense_id)
    if expense is None or expense.trip_id != trip_id:
        return jsonify(error="Expense not found"), 404

    db.session.delete(expense)
    db.session.commit()

    expenses = _fetch_expenses(trip_id)
    return jsonify(
        success=True,
        **_build_summary(expenses, trip),
    ), 200
