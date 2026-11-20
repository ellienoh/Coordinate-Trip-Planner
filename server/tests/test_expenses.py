"""Tests for trip expense endpoints (Story #11, Task 2)."""

from unittest.mock import patch

import pytest

from tests.conftest import _delete_test_user, _signup_test_user

_EDITOR_USERNAME = "s11_editor"
_READONLY_USERNAME = "s11_readonly"
_INVITEE_USERNAME = "s11_invitee"


# ---------------------------------------------------------------------------
# Local fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def budgeted_trip(client):
    """Trip with a $1000 budget owned by the logged-in owner."""
    res = client.post(
        "/api/trips",
        json={
            "title": "S11 Budgeted Trip",
            "start_date": "2027-03-01",
            "end_date": "2027-03-10",
            "budget": "1000.00",
        },
    )
    assert res.status_code == 201
    return res.get_json()["id"]


@pytest.fixture()
def no_budget_trip(client):
    """Trip without a budget owned by the logged-in owner."""
    res = client.post(
        "/api/trips",
        json={
            "title": "S11 No-Budget Trip",
            "start_date": "2027-04-01",
            "end_date": "2027-04-10",
        },
    )
    assert res.status_code == 201
    return res.get_json()["id"]


@pytest.fixture()
def editor_client(app, test_trip, client):
    """An accepted participant with editing permission on test_trip."""
    _delete_test_user(app, _EDITOR_USERNAME)
    c = app.test_client()
    _signup_test_user(c, _EDITOR_USERNAME, "s11editor@coord.test", "S11 Editor")
    r = client.post(
        f"/api/trips/{test_trip}/participants",
        json={"username": _EDITOR_USERNAME},
    )
    assert r.status_code == 201
    r = client.patch(
        f"/api/trips/{test_trip}/participants/{_EDITOR_USERNAME}",
        json={"can_edit": True},
    )
    assert r.status_code == 200
    yield c
    _delete_test_user(app, _EDITOR_USERNAME)


@pytest.fixture()
def readonly_client(app, test_trip, client):
    """An accepted participant WITHOUT editing permission on test_trip."""
    _delete_test_user(app, _READONLY_USERNAME)
    c = app.test_client()
    _signup_test_user(c, _READONLY_USERNAME, "s11readonly@coord.test", "S11 Readonly")
    r = client.post(
        f"/api/trips/{test_trip}/participants",
        json={"username": _READONLY_USERNAME},
    )
    assert r.status_code == 201
    yield c
    _delete_test_user(app, _READONLY_USERNAME)


@pytest.fixture()
def pending_invitee_client(app, test_trip, client):
    """A user with a pending invitation to test_trip (not yet accepted)."""
    _delete_test_user(app, _INVITEE_USERNAME)
    c = app.test_client()
    _signup_test_user(c, _INVITEE_USERNAME, "s11invitee@coord.test", "S11 Invitee")
    r = client.post(
        f"/api/trips/{test_trip}/invitations",
        json={"username": _INVITEE_USERNAME},
    )
    assert r.status_code == 201
    yield c
    _delete_test_user(app, _INVITEE_USERNAME)


@pytest.fixture()
def expense(client, test_trip):
    """A single expense created by the owner on test_trip."""
    res = client.post(
        f"/api/trips/{test_trip}/expenses",
        json={"name": "Hotel", "category": "Accommodation", "amount": "250.00"},
    )
    assert res.status_code == 201
    return res.get_json()["expense"]


# ---------------------------------------------------------------------------
# GET /api/trips/<trip_id>/expenses
# ---------------------------------------------------------------------------


class TestGetExpenses:
    def test_owner_sees_empty_list(self, client, test_trip):
        """Owner gets an empty expense list for a fresh trip."""
        res = client.get(f"/api/trips/{test_trip}/expenses")
        assert res.status_code == 200
        data = res.get_json()
        assert data["expenses"] == []

    def test_readonly_participant_can_view(self, readonly_client, test_trip):
        """Accepted participant without editing permission can view expenses."""
        res = readonly_client.get(f"/api/trips/{test_trip}/expenses")
        assert res.status_code == 200
        assert "expenses" in res.get_json()

    def test_editor_participant_can_view(self, editor_client, test_trip):
        """Accepted participant with editing permission can view expenses."""
        res = editor_client.get(f"/api/trips/{test_trip}/expenses")
        assert res.status_code == 200

    def test_stranger_denied(self, diff_client, test_trip):
        """Unrelated user is denied with 403."""
        res = diff_client.get(f"/api/trips/{test_trip}/expenses")
        assert res.status_code == 403

    def test_logged_out_denied(self, logged_out_client, test_trip):
        """Unauthenticated request returns 401."""
        res = logged_out_client.get(f"/api/trips/{test_trip}/expenses")
        assert res.status_code == 401

    def test_pending_invitee_denied(self, pending_invitee_client, test_trip):
        """Pending invitee is denied with 403."""
        res = pending_invitee_client.get(f"/api/trips/{test_trip}/expenses")
        assert res.status_code == 403

    def test_nonexistent_trip_returns_404(self, client):
        """GET for a non-existent trip returns 404."""
        res = client.get("/api/trips/999999/expenses")
        assert res.status_code == 404

    def test_response_shape_with_budget(self, client, budgeted_trip):
        """Response includes expenses, total, budget, remaining, and is_over_budget."""
        res = client.get(f"/api/trips/{budgeted_trip}/expenses")
        assert res.status_code == 200
        data = res.get_json()
        for key in ("expenses", "total", "budget", "remaining", "is_over_budget"):
            assert key in data, f"missing key: {key}"
        assert data["budget"] == "1000.00"
        assert data["is_over_budget"] is False

    def test_response_shape_without_budget(self, client, no_budget_trip):
        """budget and remaining are null when trip has no budget set."""
        res = client.get(f"/api/trips/{no_budget_trip}/expenses")
        assert res.status_code == 200
        data = res.get_json()
        assert data["budget"] is None
        assert data["remaining"] is None
        assert data["is_over_budget"] is False

    def test_expense_fields_present(self, client, test_trip, expense):
        """Each expense entry includes id, name, category, amount, creator,
        and timestamp.
        """
        res = client.get(f"/api/trips/{test_trip}/expenses")
        assert res.status_code == 200
        e = res.get_json()["expenses"][0]
        for key in (
            "id",
            "name",
            "category",
            "amount",
            "created_by_username",
            "created_at",
        ):
            assert key in e, f"missing key: {key}"


# ---------------------------------------------------------------------------
# POST /api/trips/<trip_id>/expenses
# ---------------------------------------------------------------------------


class TestCreateExpense:
    def test_owner_can_create(self, client, test_trip):
        """Owner successfully creates an expense."""
        res = client.post(
            f"/api/trips/{test_trip}/expenses",
            json={"name": "Flight", "category": "Transportation", "amount": "300.00"},
        )
        assert res.status_code == 201
        data = res.get_json()
        assert data["expense"]["name"] == "Flight"
        assert data["expense"]["category"] == "Transportation"
        assert data["expense"]["amount"] == "300.00"

    def test_editor_can_create(self, editor_client, test_trip):
        """Participant with editing permission can create an expense."""
        res = editor_client.post(
            f"/api/trips/{test_trip}/expenses",
            json={"name": "Dinner", "category": "Food", "amount": "50.00"},
        )
        assert res.status_code == 201

    def test_readonly_participant_denied(self, readonly_client, test_trip):
        """Participant without editing permission is denied with 403."""
        res = readonly_client.post(
            f"/api/trips/{test_trip}/expenses",
            json={"name": "Dinner", "category": "Food", "amount": "50.00"},
        )
        assert res.status_code == 403

    def test_stranger_denied(self, diff_client, test_trip):
        """Unrelated user is denied with 403."""
        res = diff_client.post(
            f"/api/trips/{test_trip}/expenses",
            json={"name": "Hotel", "category": "Accommodation", "amount": "100.00"},
        )
        assert res.status_code == 403

    def test_logged_out_denied(self, logged_out_client, test_trip):
        """Unauthenticated request returns 401."""
        res = logged_out_client.post(
            f"/api/trips/{test_trip}/expenses",
            json={"name": "Hotel", "category": "Accommodation", "amount": "100.00"},
        )
        assert res.status_code == 401

    def test_pending_invitee_denied(self, pending_invitee_client, test_trip):
        """Pending invitee is denied with 403."""
        res = pending_invitee_client.post(
            f"/api/trips/{test_trip}/expenses",
            json={"name": "Hotel", "category": "Accommodation", "amount": "100.00"},
        )
        assert res.status_code == 403

    def test_missing_name_rejected(self, client, test_trip):
        """POST without name returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/expenses",
            json={"category": "Food", "amount": "50.00"},
        )
        assert res.status_code == 400
        assert "name" in res.get_json()["error"]

    def test_empty_name_rejected(self, client, test_trip):
        """POST with blank name returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/expenses",
            json={"name": "   ", "category": "Food", "amount": "50.00"},
        )
        assert res.status_code == 400

    def test_missing_category_rejected(self, client, test_trip):
        """POST without category returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/expenses",
            json={"name": "Hotel", "amount": "100.00"},
        )
        assert res.status_code == 400
        assert "category" in res.get_json()["error"]

    def test_empty_category_rejected(self, client, test_trip):
        """POST with blank category returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/expenses",
            json={"name": "Hotel", "category": "  ", "amount": "100.00"},
        )
        assert res.status_code == 400

    def test_missing_amount_rejected(self, client, test_trip):
        """POST without amount returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/expenses",
            json={"name": "Hotel", "category": "Accommodation"},
        )
        assert res.status_code == 400
        assert "amount" in res.get_json()["error"]

    def test_zero_amount_rejected(self, client, test_trip):
        """POST with amount of zero returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/expenses",
            json={"name": "Hotel", "category": "Accommodation", "amount": 0},
        )
        assert res.status_code == 400
        assert "positive" in res.get_json()["error"]

    def test_negative_amount_rejected(self, client, test_trip):
        """POST with a negative amount returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/expenses",
            json={"name": "Hotel", "category": "Accommodation", "amount": -50},
        )
        assert res.status_code == 400
        assert "positive" in res.get_json()["error"]

    def test_non_numeric_amount_rejected(self, client, test_trip):
        """POST with a non-numeric amount returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/expenses",
            json={"name": "Hotel", "category": "Accommodation", "amount": "fifty"},
        )
        assert res.status_code == 400
        assert "valid number" in res.get_json()["error"]

    def test_too_many_decimal_places_rejected(self, client, test_trip):
        """POST with more than 2 decimal places returns 400."""
        res = client.post(
            f"/api/trips/{test_trip}/expenses",
            json={"name": "Hotel", "category": "Accommodation", "amount": "10.001"},
        )
        assert res.status_code == 400
        assert "decimal" in res.get_json()["error"]

    def test_integer_amount_accepted(self, client, test_trip):
        """POST with an integer amount is valid."""
        res = client.post(
            f"/api/trips/{test_trip}/expenses",
            json={"name": "Bus", "category": "Transportation", "amount": 25},
        )
        assert res.status_code == 201

    def test_response_includes_totals(self, client, budgeted_trip):
        """POST response includes expense and updated totals."""
        res = client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "Hotel", "category": "Accommodation", "amount": "400.00"},
        )
        assert res.status_code == 201
        data = res.get_json()
        assert "expense" in data
        assert data["total"] == "400.00"
        assert data["budget"] == "1000.00"
        assert data["remaining"] == "600.00"
        assert data["is_over_budget"] is False

    def test_created_expense_appears_in_get(self, client, test_trip):
        """An expense created via POST is returned by GET."""
        client.post(
            f"/api/trips/{test_trip}/expenses",
            json={"name": "Taxi", "category": "Transportation", "amount": "30.00"},
        )
        res = client.get(f"/api/trips/{test_trip}/expenses")
        names = [e["name"] for e in res.get_json()["expenses"]]
        assert "Taxi" in names

    def test_nonexistent_trip_returns_404(self, client):
        """POST to a non-existent trip returns 404."""
        res = client.post(
            "/api/trips/999999/expenses",
            json={"name": "Hotel", "category": "Accommodation", "amount": "100.00"},
        )
        assert res.status_code == 404


# ---------------------------------------------------------------------------
# PATCH /api/trips/<trip_id>/expenses/<expense_id>
# ---------------------------------------------------------------------------


class TestUpdateExpense:
    def test_owner_can_update(self, client, test_trip, expense):
        """Owner can update an expense's name, category, and amount."""
        res = client.patch(
            f"/api/trips/{test_trip}/expenses/{expense['id']}",
            json={"name": "Resort", "category": "Accommodation", "amount": "350.00"},
        )
        assert res.status_code == 200
        updated = res.get_json()["expense"]
        assert updated["name"] == "Resort"
        assert updated["amount"] == "350.00"

    def test_editor_can_update(self, editor_client, test_trip, expense):
        """Participant with editing permission can update an expense."""
        res = editor_client.patch(
            f"/api/trips/{test_trip}/expenses/{expense['id']}",
            json={"name": "Hostel"},
        )
        assert res.status_code == 200
        assert res.get_json()["expense"]["name"] == "Hostel"

    def test_readonly_participant_denied(self, readonly_client, test_trip, expense):
        """Participant without editing permission is denied with 403."""
        res = readonly_client.patch(
            f"/api/trips/{test_trip}/expenses/{expense['id']}",
            json={"name": "Hostel"},
        )
        assert res.status_code == 403

    def test_stranger_denied(self, diff_client, test_trip, expense):
        """Unrelated user is denied with 403."""
        res = diff_client.patch(
            f"/api/trips/{test_trip}/expenses/{expense['id']}",
            json={"name": "Hostel"},
        )
        assert res.status_code == 403

    def test_logged_out_denied(self, logged_out_client, test_trip, expense):
        """Unauthenticated request returns 401."""
        res = logged_out_client.patch(
            f"/api/trips/{test_trip}/expenses/{expense['id']}",
            json={"name": "Hostel"},
        )
        assert res.status_code == 401

    def test_nonexistent_expense_returns_404(self, client, test_trip):
        """PATCH for a non-existent expense returns 404."""
        res = client.patch(
            f"/api/trips/{test_trip}/expenses/999999",
            json={"name": "Hotel"},
        )
        assert res.status_code == 404

    def test_cross_trip_access_denied(self, client, test_trip, expense):
        """Expense belonging to another trip returns 404 (not 403) to avoid
        leaking IDs.
        """
        other = client.post(
            "/api/trips",
            json={
                "title": "Other",
                "start_date": "2027-05-01",
                "end_date": "2027-05-05",
            },
        ).get_json()["id"]
        res = client.patch(
            f"/api/trips/{other}/expenses/{expense['id']}",
            json={"name": "Stolen"},
        )
        assert res.status_code == 404

    def test_partial_name_update(self, client, test_trip, expense):
        """PATCH with only name leaves category and amount unchanged."""
        res = client.patch(
            f"/api/trips/{test_trip}/expenses/{expense['id']}",
            json={"name": "Motel"},
        )
        assert res.status_code == 200
        updated = res.get_json()["expense"]
        assert updated["name"] == "Motel"
        assert updated["category"] == expense["category"]
        assert updated["amount"] == expense["amount"]

    def test_partial_amount_update(self, client, test_trip, expense):
        """PATCH with only amount leaves name and category unchanged."""
        res = client.patch(
            f"/api/trips/{test_trip}/expenses/{expense['id']}",
            json={"amount": "175.00"},
        )
        assert res.status_code == 200
        updated = res.get_json()["expense"]
        assert updated["amount"] == "175.00"
        assert updated["name"] == expense["name"]

    def test_empty_name_rejected(self, client, test_trip, expense):
        """PATCH with empty name returns 400."""
        res = client.patch(
            f"/api/trips/{test_trip}/expenses/{expense['id']}",
            json={"name": ""},
        )
        assert res.status_code == 400

    def test_zero_amount_rejected(self, client, test_trip, expense):
        """PATCH with zero amount returns 400."""
        res = client.patch(
            f"/api/trips/{test_trip}/expenses/{expense['id']}",
            json={"amount": 0},
        )
        assert res.status_code == 400

    def test_response_includes_updated_totals(self, client, budgeted_trip):
        """PATCH response reflects new totals after amount change."""
        created = client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "Hotel", "category": "Accommodation", "amount": "200.00"},
        ).get_json()["expense"]

        res = client.patch(
            f"/api/trips/{budgeted_trip}/expenses/{created['id']}",
            json={"amount": "600.00"},
        )
        assert res.status_code == 200
        data = res.get_json()
        assert data["total"] == "600.00"
        assert data["remaining"] == "400.00"


# ---------------------------------------------------------------------------
# DELETE /api/trips/<trip_id>/expenses/<expense_id>
# ---------------------------------------------------------------------------


class TestDeleteExpense:
    def test_owner_can_delete(self, client, test_trip, expense):
        """Owner successfully deletes an expense."""
        res = client.delete(f"/api/trips/{test_trip}/expenses/{expense['id']}")
        assert res.status_code == 200
        assert res.get_json()["success"] is True

    def test_editor_can_delete(self, editor_client, test_trip, expense):
        """Participant with editing permission can delete an expense."""
        res = editor_client.delete(f"/api/trips/{test_trip}/expenses/{expense['id']}")
        assert res.status_code == 200

    def test_readonly_participant_denied(self, readonly_client, test_trip, expense):
        """Participant without editing permission is denied with 403."""
        res = readonly_client.delete(f"/api/trips/{test_trip}/expenses/{expense['id']}")
        assert res.status_code == 403

    def test_stranger_denied(self, diff_client, test_trip, expense):
        """Unrelated user is denied with 403."""
        res = diff_client.delete(f"/api/trips/{test_trip}/expenses/{expense['id']}")
        assert res.status_code == 403

    def test_logged_out_denied(self, logged_out_client, test_trip, expense):
        """Unauthenticated request returns 401."""
        res = logged_out_client.delete(
            f"/api/trips/{test_trip}/expenses/{expense['id']}"
        )
        assert res.status_code == 401

    def test_nonexistent_expense_returns_404(self, client, test_trip):
        """DELETE for a non-existent expense returns 404."""
        res = client.delete(f"/api/trips/{test_trip}/expenses/999999")
        assert res.status_code == 404

    def test_cross_trip_deletion_denied(self, client, test_trip, expense):
        """Deleting an expense via a different trip ID returns 404."""
        other = client.post(
            "/api/trips",
            json={
                "title": "Other",
                "start_date": "2027-06-01",
                "end_date": "2027-06-05",
            },
        ).get_json()["id"]
        res = client.delete(f"/api/trips/{other}/expenses/{expense['id']}")
        assert res.status_code == 404

    def test_expense_absent_after_deletion(self, client, test_trip, expense):
        """After deletion, the expense no longer appears in GET."""
        client.delete(f"/api/trips/{test_trip}/expenses/{expense['id']}")
        res = client.get(f"/api/trips/{test_trip}/expenses")
        ids = [e["id"] for e in res.get_json()["expenses"]]
        assert expense["id"] not in ids

    def test_delete_response_includes_updated_totals(self, client, budgeted_trip):
        """DELETE response includes recalculated totals after removal."""
        e1 = client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "Hotel", "category": "Accommodation", "amount": "400.00"},
        ).get_json()["expense"]
        client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "Flight", "category": "Transportation", "amount": "300.00"},
        )
        res = client.delete(f"/api/trips/{budgeted_trip}/expenses/{e1['id']}")
        assert res.status_code == 200
        data = res.get_json()
        assert data["total"] == "300.00"
        assert data["remaining"] == "700.00"


# ---------------------------------------------------------------------------
# Budget calculations
# ---------------------------------------------------------------------------


class TestBudgetCalculations:
    def test_total_increases_after_add(self, client, budgeted_trip):
        """Running total reflects each newly added expense."""
        client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "A", "category": "Food", "amount": "100.00"},
        )
        client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "B", "category": "Food", "amount": "200.00"},
        )
        res = client.get(f"/api/trips/{budgeted_trip}/expenses")
        assert res.get_json()["total"] == "300.00"

    def test_total_updates_after_edit(self, client, budgeted_trip):
        """Total is recalculated after an amount edit."""
        exp = client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "A", "category": "Food", "amount": "100.00"},
        ).get_json()["expense"]
        client.patch(
            f"/api/trips/{budgeted_trip}/expenses/{exp['id']}",
            json={"amount": "250.00"},
        )
        res = client.get(f"/api/trips/{budgeted_trip}/expenses")
        assert res.get_json()["total"] == "250.00"

    def test_total_updates_after_delete(self, client, budgeted_trip):
        """Total drops to zero after the only expense is deleted."""
        exp = client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "A", "category": "Food", "amount": "100.00"},
        ).get_json()["expense"]
        client.delete(f"/api/trips/{budgeted_trip}/expenses/{exp['id']}")
        res = client.get(f"/api/trips/{budgeted_trip}/expenses")
        assert res.get_json()["total"] == "0"

    def test_is_over_budget_false_when_under(self, client, budgeted_trip):
        """is_over_budget is False when total is below the budget."""
        client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "A", "category": "Food", "amount": "500.00"},
        )
        res = client.get(f"/api/trips/{budgeted_trip}/expenses")
        data = res.get_json()
        assert data["is_over_budget"] is False
        assert data["remaining"] == "500.00"

    def test_is_over_budget_true_when_exceeded(self, client, budgeted_trip):
        """is_over_budget is True when total exceeds the budget."""
        client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "A", "category": "Food", "amount": "1200.00"},
        )
        res = client.get(f"/api/trips/{budgeted_trip}/expenses")
        data = res.get_json()
        assert data["is_over_budget"] is True
        assert data["remaining"] == "-200.00"

    def test_no_budget_is_over_budget_always_false(self, client, no_budget_trip):
        """is_over_budget is always False when no budget is set."""
        client.post(
            f"/api/trips/{no_budget_trip}/expenses",
            json={"name": "A", "category": "Food", "amount": "9999.99"},
        )
        res = client.get(f"/api/trips/{no_budget_trip}/expenses")
        data = res.get_json()
        assert data["is_over_budget"] is False
        assert data["budget"] is None

    def test_multiple_expenses_total_correctly(self, client, budgeted_trip):
        """Several expenses with decimal amounts sum precisely using Decimal math."""
        for name, amount in [("A", "0.10"), ("B", "0.20"), ("C", "0.30")]:
            client.post(
                f"/api/trips/{budgeted_trip}/expenses",
                json={"name": name, "category": "Other", "amount": amount},
            )
        res = client.get(f"/api/trips/{budgeted_trip}/expenses")
        assert res.get_json()["total"] == "0.60"

    def test_remaining_computed_correctly(self, client, budgeted_trip):
        """remaining = budget - total."""
        client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "A", "category": "Food", "amount": "375.50"},
        )
        res = client.get(f"/api/trips/{budgeted_trip}/expenses")
        data = res.get_json()
        assert data["total"] == "375.50"
        assert data["remaining"] == "624.50"


# ---------------------------------------------------------------------------
# Budget is owner-only (guard on update_trip)
# ---------------------------------------------------------------------------


class TestBudgetOwnerOnly:
    def test_owner_can_set_budget(self, client, test_trip):
        """Owner can update the trip budget via the update-trip endpoint."""
        res = client.post(
            f"/api/trips/{test_trip}",
            json={
                "title": "Story7 Test Trip",
                "start_date": "2027-01-01",
                "end_date": "2027-01-10",
                "budget": "2000.00",
            },
        )
        assert res.status_code == 200
        assert res.get_json()["budget"] == "2000.00"

    def test_owner_can_clear_budget(self, client, test_trip):
        """Owner can remove the budget by sending null."""
        res = client.post(
            f"/api/trips/{test_trip}",
            json={
                "title": "Story7 Test Trip",
                "start_date": "2027-01-01",
                "end_date": "2027-01-10",
                "budget": None,
            },
        )
        assert res.status_code == 200
        assert res.get_json()["budget"] is None

    def test_editor_participant_cannot_update_budget(self, editor_client, test_trip):
        """Participant with editing permission cannot change the trip budget."""
        res = editor_client.post(
            f"/api/trips/{test_trip}",
            json={
                "title": "Story7 Test Trip",
                "start_date": "2027-01-01",
                "end_date": "2027-01-10",
                "budget": "9999.00",
            },
        )
        assert res.status_code == 403
        assert "budget" in res.get_json()["error"].lower()

    def test_stranger_cannot_update_budget(self, diff_client, test_trip):
        """Unrelated user is denied outright before reaching the budget check."""
        res = diff_client.post(
            f"/api/trips/{test_trip}",
            json={
                "title": "Story7 Test Trip",
                "start_date": "2027-01-01",
                "end_date": "2027-01-10",
                "budget": "9999.00",
            },
        )
        assert res.status_code == 403


# ---------------------------------------------------------------------------
# Over-budget threshold: strict > check and state transitions
# ---------------------------------------------------------------------------


class TestOverBudgetThreshold:
    """is_over_budget uses strict >; transitions are reflected immediately."""

    def test_exactly_at_budget_is_not_over(self, client, budgeted_trip):
        """Total equal to the budget is NOT over-budget (threshold is strictly >)."""
        res = client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "X", "category": "Y", "amount": "1000.00"},
        )
        assert res.status_code == 201
        assert res.get_json()["is_over_budget"] is False

    def test_one_cent_over_is_over_budget(self, client, budgeted_trip):
        """Total exceeding budget by $0.01 sets is_over_budget."""
        res = client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "X", "category": "Y", "amount": "1000.01"},
        )
        assert res.status_code == 201
        assert res.get_json()["is_over_budget"] is True

    def test_edit_increase_tips_balance(self, client, budgeted_trip):
        """Increasing an amount to exceed the budget sets is_over_budget in response."""
        exp = client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "X", "category": "Y", "amount": "900.00"},
        ).get_json()["expense"]
        res = client.patch(
            f"/api/trips/{budgeted_trip}/expenses/{exp['id']}",
            json={"amount": "1100.00"},
        )
        assert res.status_code == 200
        assert res.get_json()["is_over_budget"] is True

    def test_edit_decrease_brings_back_under(self, client, budgeted_trip):
        """Decreasing an over-budget expense below the budget clears is_over_budget."""
        exp = client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "X", "category": "Y", "amount": "1200.00"},
        ).get_json()["expense"]
        res = client.patch(
            f"/api/trips/{budgeted_trip}/expenses/{exp['id']}",
            json={"amount": "800.00"},
        )
        assert res.status_code == 200
        assert res.get_json()["is_over_budget"] is False

    def test_delete_brings_back_under(self, client, budgeted_trip):
        """Deleting the over-budget expense clears is_over_budget in delete response."""
        exp = client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "X", "category": "Y", "amount": "1200.00"},
        ).get_json()["expense"]
        res = client.delete(f"/api/trips/{budgeted_trip}/expenses/{exp['id']}")
        assert res.status_code == 200
        assert res.get_json()["is_over_budget"] is False

    def test_budget_lowered_below_total_triggers_over(self, client, budgeted_trip):
        """Lowering budget below the existing total reflects is_over_budget on GET."""
        client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "X", "category": "Y", "amount": "600.00"},
        )
        client.post(
            f"/api/trips/{budgeted_trip}",
            json={
                "title": "S11 Budgeted Trip",
                "start_date": "2027-03-01",
                "end_date": "2027-03-10",
                "budget": "500.00",
            },
        )
        res = client.get(f"/api/trips/{budgeted_trip}/expenses")
        data = res.get_json()
        assert data["is_over_budget"] is True
        assert data["remaining"] == "-100.00"

    def test_budget_raised_above_total_clears_over(self, client, budgeted_trip):
        """Raising budget above total clears is_over_budget on GET."""
        client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "X", "category": "Y", "amount": "1200.00"},
        )
        client.post(
            f"/api/trips/{budgeted_trip}",
            json={
                "title": "S11 Budgeted Trip",
                "start_date": "2027-03-01",
                "end_date": "2027-03-10",
                "budget": "2000.00",
            },
        )
        res = client.get(f"/api/trips/{budgeted_trip}/expenses")
        assert res.get_json()["is_over_budget"] is False


# ---------------------------------------------------------------------------
# Over-budget notification stub: called only on False → True transitions
# ---------------------------------------------------------------------------


class TestOverBudgetNotificationStub:
    """notify_over_budget stub is called only on False→True transitions."""

    def test_called_once_on_create_that_tips_balance(self, client, budgeted_trip):
        """Creating an expense that pushes total over budget triggers notification."""
        with patch("routes.expenses.notify_over_budget") as mock_fn:
            client.post(
                f"/api/trips/{budgeted_trip}/expenses",
                json={"name": "X", "category": "Y", "amount": "1001.00"},
            )
            mock_fn.assert_called_once()
            assert mock_fn.call_args[0][0] == budgeted_trip

    def test_not_called_when_create_stays_under_budget(self, client, budgeted_trip):
        """Creating an expense that stays under budget does not trigger notification."""
        with patch("routes.expenses.notify_over_budget") as mock_fn:
            client.post(
                f"/api/trips/{budgeted_trip}/expenses",
                json={"name": "X", "category": "Y", "amount": "999.99"},
            )
            mock_fn.assert_not_called()

    def test_not_called_when_already_over_budget(self, client, budgeted_trip):
        """Second expense added while already over budget does not re-notify."""
        client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "X", "category": "Y", "amount": "1001.00"},
        )
        with patch("routes.expenses.notify_over_budget") as mock_fn:
            client.post(
                f"/api/trips/{budgeted_trip}/expenses",
                json={"name": "Y", "category": "Y", "amount": "100.00"},
            )
            mock_fn.assert_not_called()

    def test_called_once_on_edit_that_tips_balance(self, client, budgeted_trip):
        """Editing expense amount to push total over budget triggers notification."""
        exp = client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "X", "category": "Y", "amount": "900.00"},
        ).get_json()["expense"]
        with patch("routes.expenses.notify_over_budget") as mock_fn:
            client.patch(
                f"/api/trips/{budgeted_trip}/expenses/{exp['id']}",
                json={"amount": "1100.00"},
            )
            mock_fn.assert_called_once()

    def test_not_called_on_edit_that_stays_under_budget(self, client, budgeted_trip):
        """Editing an expense that stays under budget does not trigger notification."""
        exp = client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "X", "category": "Y", "amount": "900.00"},
        ).get_json()["expense"]
        with patch("routes.expenses.notify_over_budget") as mock_fn:
            client.patch(
                f"/api/trips/{budgeted_trip}/expenses/{exp['id']}",
                json={"amount": "950.00"},
            )
            mock_fn.assert_not_called()

    def test_called_when_budget_lowered_below_total(self, client, budgeted_trip):
        """Lowering the budget below the existing total triggers notification."""
        client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "X", "category": "Y", "amount": "600.00"},
        )
        with patch("routes.trips.notify_over_budget") as mock_fn:
            client.post(
                f"/api/trips/{budgeted_trip}",
                json={
                    "title": "S11 Budgeted Trip",
                    "start_date": "2027-03-01",
                    "end_date": "2027-03-10",
                    "budget": "500.00",
                },
            )
            mock_fn.assert_called_once()

    def test_not_called_when_budget_raised_above_total(self, client, budgeted_trip):
        """Raising budget above total (from over-budget state) does not notify."""
        client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "X", "category": "Y", "amount": "1200.00"},
        )
        with patch("routes.trips.notify_over_budget") as mock_fn:
            client.post(
                f"/api/trips/{budgeted_trip}",
                json={
                    "title": "S11 Budgeted Trip",
                    "start_date": "2027-03-01",
                    "end_date": "2027-03-10",
                    "budget": "2000.00",
                },
            )
            mock_fn.assert_not_called()

    def test_not_called_when_trip_has_no_budget(self, client, no_budget_trip):
        """Expenses on a budget-free trip never trigger the notification."""
        with patch("routes.expenses.notify_over_budget") as mock_fn:
            client.post(
                f"/api/trips/{no_budget_trip}/expenses",
                json={"name": "X", "category": "Y", "amount": "99999.99"},
            )
            mock_fn.assert_not_called()

    def test_not_called_on_edit_that_goes_under(self, client, budgeted_trip):
        """Reducing an over-budget expense below the budget does not notify."""
        exp = client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "X", "category": "Y", "amount": "1200.00"},
        ).get_json()["expense"]
        with patch("routes.expenses.notify_over_budget") as mock_fn:
            client.patch(
                f"/api/trips/{budgeted_trip}/expenses/{exp['id']}",
                json={"amount": "800.00"},
            )
            mock_fn.assert_not_called()

    def test_not_called_on_delete_that_goes_under(self, client, budgeted_trip):
        """Deleting an over-budget expense (bringing total under) does not notify."""
        exp = client.post(
            f"/api/trips/{budgeted_trip}/expenses",
            json={"name": "X", "category": "Y", "amount": "1200.00"},
        ).get_json()["expense"]
        with patch("routes.expenses.notify_over_budget") as mock_fn:
            client.delete(f"/api/trips/{budgeted_trip}/expenses/{exp['id']}")
            mock_fn.assert_not_called()


# ---------------------------------------------------------------------------
# Over-budget notification integration: real Notification rows
# ---------------------------------------------------------------------------

_NOTIF_PARTICIPANT = "s11_notif_part"
_NOTIF_PENDING = "s11_notif_pend"


@pytest.fixture()
def notif_trip(client):
    """Trip with a $500 budget used exclusively by notification recipient tests."""
    res = client.post(
        "/api/trips",
        json={
            "title": "Notif Budget Trip",
            "start_date": "2027-05-01",
            "end_date": "2027-05-10",
            "budget": "500.00",
        },
    )
    assert res.status_code == 201
    return res.get_json()["id"]


@pytest.fixture()
def notif_participant(app, notif_trip, client):
    """An accepted participant on notif_trip; yields (client, user_id)."""
    _delete_test_user(app, _NOTIF_PARTICIPANT)
    c = app.test_client()
    data = _signup_test_user(c, _NOTIF_PARTICIPANT, "s11npart@coord.test", "S11 NP")
    r = client.post(
        f"/api/trips/{notif_trip}/participants",
        json={"username": _NOTIF_PARTICIPANT},
    )
    assert r.status_code == 201
    r = client.patch(
        f"/api/trips/{notif_trip}/participants/{_NOTIF_PARTICIPANT}",
        json={"can_edit": True},
    )
    assert r.status_code == 200
    yield c, data["id"]
    _delete_test_user(app, _NOTIF_PARTICIPANT)


@pytest.fixture()
def notif_pending(app, notif_trip, client):
    """A user with a pending invitation to notif_trip; yields (client, user_id)."""
    _delete_test_user(app, _NOTIF_PENDING)
    c = app.test_client()
    _signup_test_user(c, _NOTIF_PENDING, "s11npend@coord.test", "S11 Pend")
    r = client.post(
        f"/api/trips/{notif_trip}/invitations",
        json={"username": _NOTIF_PENDING},
    )
    assert r.status_code == 201
    yield c
    _delete_test_user(app, _NOTIF_PENDING)


def _get_notifs(c):
    """Return all notification messages for the given client."""
    res = c.get("/api/notifs")
    assert res.status_code == 200
    data = res.get_json()
    return [n["message"] for n in data["read"] + data["not_read"]]


class TestOverBudgetNotificationIntegration:
    """Real Notification rows are created with correct recipients and content."""

    def test_participant_receives_notification_when_owner_tips_budget(
        self, client, notif_trip, notif_participant
    ):
        """Owner's expense that crosses the budget notifies the accepted participant."""
        part_client, _ = notif_participant
        client.post(
            f"/api/trips/{notif_trip}/expenses",
            json={"name": "Big Spend", "category": "Other", "amount": "501.00"},
        )
        messages = _get_notifs(part_client)
        assert any("Notif Budget Trip" in m for m in messages)

    def test_owner_receives_notification_when_participant_tips_budget(
        self, client, notif_trip, notif_participant
    ):
        """Participant's expense that crosses the budget notifies the trip owner."""
        part_client, _ = notif_participant
        part_client.post(
            f"/api/trips/{notif_trip}/expenses",
            json={"name": "Part Spend", "category": "Other", "amount": "501.00"},
        )
        owner_messages = _get_notifs(client)
        assert any("Notif Budget Trip" in m for m in owner_messages)

    def test_triggering_user_is_not_notified(
        self, client, notif_trip, notif_participant
    ):
        """The user who adds the over-budget expense does not receive a notification."""
        part_client, _ = notif_participant
        before = _get_notifs(client)
        client.post(
            f"/api/trips/{notif_trip}/expenses",
            json={"name": "Owner Spend", "category": "Other", "amount": "501.00"},
        )
        after = _get_notifs(client)
        new_msgs = [m for m in after if m not in before]
        assert not any("exceeded its budget" in m for m in new_msgs)

    def test_pending_invitee_not_notified(
        self, client, notif_trip, notif_participant, notif_pending
    ):
        """A user with only a pending invitation does not receive the notification."""
        client.post(
            f"/api/trips/{notif_trip}/expenses",
            json={"name": "Big Spend", "category": "Other", "amount": "501.00"},
        )
        messages = _get_notifs(notif_pending)
        assert not any("exceeded its budget" in m for m in messages)

    def test_notification_message_contains_trip_title(
        self, client, notif_trip, notif_participant
    ):
        """The notification message contains the trip title and budget keyword."""
        part_client, _ = notif_participant
        client.post(
            f"/api/trips/{notif_trip}/expenses",
            json={"name": "Big Spend", "category": "Other", "amount": "501.00"},
        )
        messages = _get_notifs(part_client)
        assert any(
            "Notif Budget Trip" in m and "exceeded its budget" in m for m in messages
        )

    def test_no_duplicate_notification_when_already_over_budget(
        self, client, notif_trip, notif_participant
    ):
        """Second expense while already over budget creates no new notification."""
        part_client, _ = notif_participant
        client.post(
            f"/api/trips/{notif_trip}/expenses",
            json={"name": "First", "category": "Other", "amount": "501.00"},
        )
        before = _get_notifs(part_client)
        client.post(
            f"/api/trips/{notif_trip}/expenses",
            json={"name": "Second", "category": "Other", "amount": "50.00"},
        )
        after = _get_notifs(part_client)
        assert len(after) == len(before)

    def test_no_notification_when_expense_edit_stays_under_budget(
        self, client, notif_trip, notif_participant
    ):
        """Editing an expense that remains under budget creates no notification."""
        part_client, _ = notif_participant
        exp = client.post(
            f"/api/trips/{notif_trip}/expenses",
            json={"name": "Under", "category": "Other", "amount": "400.00"},
        ).get_json()["expense"]
        before = _get_notifs(part_client)
        client.patch(
            f"/api/trips/{notif_trip}/expenses/{exp['id']}",
            json={"amount": "450.00"},
        )
        after = _get_notifs(part_client)
        assert len(after) == len(before)


# ---------------------------------------------------------------------------
# Archived trip: mutations blocked, reads allowed
# ---------------------------------------------------------------------------


class TestArchivedTripExpenses:
    """Archiving a trip blocks expense mutations; reads remain accessible."""

    def test_archived_trip_blocks_create(self, client, test_trip):
        """POST is blocked (403) on an archived trip."""
        client.post(f"/api/trips/{test_trip}/archive")
        res = client.post(
            f"/api/trips/{test_trip}/expenses",
            json={"name": "Hotel", "category": "Accommodation", "amount": "100.00"},
        )
        assert res.status_code == 403
        # Restore so other tests using test_trip are unaffected
        client.post(f"/api/trips/{test_trip}/archive")

    def test_archived_trip_blocks_edit(self, client, test_trip, expense):
        """PATCH is blocked (403) on an archived trip."""
        client.post(f"/api/trips/{test_trip}/archive")
        res = client.patch(
            f"/api/trips/{test_trip}/expenses/{expense['id']}",
            json={"name": "Updated"},
        )
        assert res.status_code == 403
        client.post(f"/api/trips/{test_trip}/archive")

    def test_archived_trip_blocks_delete(self, client, test_trip, expense):
        """DELETE is blocked (403) on an archived trip."""
        client.post(f"/api/trips/{test_trip}/archive")
        res = client.delete(f"/api/trips/{test_trip}/expenses/{expense['id']}")
        assert res.status_code == 403
        client.post(f"/api/trips/{test_trip}/archive")

    def test_archived_trip_allows_get(self, client, test_trip):
        """GET expenses is still accessible (200) on an archived trip."""
        client.post(f"/api/trips/{test_trip}/archive")
        res = client.get(f"/api/trips/{test_trip}/expenses")
        assert res.status_code == 200
        client.post(f"/api/trips/{test_trip}/archive")


# ---------------------------------------------------------------------------
# Trip deletion cascades to expenses
# ---------------------------------------------------------------------------


class TestExpenseCascadeDeletion:
    """Deleting a trip removes all its expenses at the database level."""

    def test_expenses_deleted_with_trip(self, client):
        """Creating a trip, adding expenses, deleting the trip removes expenses."""
        trip_id = client.post(
            "/api/trips",
            json={
                "title": "Cascade Test Trip",
                "start_date": "2027-07-01",
                "end_date": "2027-07-05",
            },
        ).get_json()["id"]

        exp = client.post(
            f"/api/trips/{trip_id}/expenses",
            json={"name": "Hotel", "category": "Accommodation", "amount": "100.00"},
        ).get_json()["expense"]

        client.delete(f"/api/trips/{trip_id}")

        # The trip is gone so the expense endpoint returns 404
        res = client.get(f"/api/trips/{trip_id}/expenses")
        assert res.status_code == 404

        # Also verify the expense ID no longer exists via the PATCH endpoint
        res = client.patch(
            f"/api/trips/{trip_id}/expenses/{exp['id']}",
            json={"name": "Ghost"},
        )
        assert res.status_code == 404
