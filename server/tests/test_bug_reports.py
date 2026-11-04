"""Tests for the bug report endpoints."""

import pytest
from sqlalchemy import delete, select

from extensions import db as _db
from models import BugReport, User

SUBMITTER = "br_submitter"
OTHER = "br_other"

MAX_TITLE_LENGTH = 150
MAX_DESCRIPTION_LENGTH = 5000


def _remove_users(app):
    with app.app_context():
        _db.session.execute(delete(User).where(User.username.in_([SUBMITTER, OTHER])))
        _db.session.commit()


def _signup(app, username):
    client = app.test_client()
    res = client.post(
        "/api/auth/signup",
        json={
            "username": username,
            "display_name": username,
            "email": f"{username}@coord.test",
            "password": "TestPass123!",
        },
    )
    assert res.status_code == 201, res.get_json()
    return client


def _post(
    client,
    title="Login crashes on mobile",
    description="Steps to reproduce: tap login.",
):
    return client.post(
        "/api/bug-reports", json={"title": title, "description": description}
    )


def _get_user_id(client) -> int:
    res = client.get("/api/auth/me")
    assert res.status_code == 200
    return res.get_json()["id"]


@pytest.fixture()
def submitter(app):
    """Single logged-in client for most tests."""
    _remove_users(app)
    client = _signup(app, SUBMITTER)
    yield client
    _remove_users(app)


@pytest.fixture()
def two_clients(app):
    """Two separate logged-in clients (SUBMITTER and OTHER)."""
    _remove_users(app)
    c1 = _signup(app, SUBMITTER)
    c2 = _signup(app, OTHER)
    yield c1, c2
    _remove_users(app)


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------


def test_post_requires_login(logged_out_client):
    """Unauthenticated POST returns 401."""
    res = logged_out_client.post(
        "/api/bug-reports",
        json={"title": "Bug", "description": "test"},
    )
    assert res.status_code == 401


def test_get_requires_login(logged_out_client):
    """Unauthenticated GET returns 401."""
    assert logged_out_client.get("/api/bug-reports").status_code == 401


def test_is_admin_requires_login(logged_out_client):
    """Unauthenticated GET /is_admin returns 401."""
    assert logged_out_client.get("/api/bug-reports/is_admin").status_code == 401


# ---------------------------------------------------------------------------
# is_admin endpoint
# ---------------------------------------------------------------------------


def test_non_admin_is_admin_returns_false(submitter, monkeypatch):
    """Authenticated non-admin user gets is_admin=false."""
    monkeypatch.delenv("BUG_REPORT_ADMIN_IDS", raising=False)
    res = submitter.get("/api/bug-reports/is_admin")
    assert res.status_code == 200
    assert res.get_json()["is_admin"] is False


def test_admin_user_is_admin_returns_true(submitter, monkeypatch):
    """Authenticated admin user gets is_admin=true."""
    user_id = _get_user_id(submitter)
    monkeypatch.setenv("BUG_REPORT_ADMIN_IDS", str(user_id))
    res = submitter.get("/api/bug-reports/is_admin")
    assert res.status_code == 200
    assert res.get_json()["is_admin"] is True


def test_is_admin_does_not_expose_allowlist(submitter, monkeypatch):
    """The is_admin response does not include the admin ID list."""
    user_id = _get_user_id(submitter)
    monkeypatch.setenv("BUG_REPORT_ADMIN_IDS", str(user_id))
    data = submitter.get("/api/bug-reports/is_admin").get_json()
    assert "BUG_REPORT_ADMIN_IDS" not in str(data)
    assert str(user_id) not in str(data)


# ---------------------------------------------------------------------------
# Title validation
# ---------------------------------------------------------------------------


def test_missing_title_key_rejected(submitter):
    """Body missing the title key is rejected with 400."""
    res = submitter.post("/api/bug-reports", json={"description": "desc"})
    assert res.status_code == 400
    assert "title" in res.get_json()["error"]


def test_empty_title_rejected(submitter):
    """Empty string title is rejected with 400."""
    assert _post(submitter, title="").status_code == 400


def test_whitespace_title_rejected(submitter):
    """Whitespace-only title is rejected with 400."""
    assert _post(submitter, title="   ").status_code == 400


def test_non_string_title_rejected(submitter):
    """Non-string title values are rejected with 400."""
    assert (
        submitter.post(
            "/api/bug-reports", json={"title": 42, "description": "d"}
        ).status_code
        == 400
    )
    assert (
        submitter.post(
            "/api/bug-reports", json={"title": None, "description": "d"}
        ).status_code
        == 400
    )


def test_oversized_title_rejected(submitter):
    """Title longer than 150 characters is rejected with 400."""
    assert _post(submitter, title="a" * (MAX_TITLE_LENGTH + 1)).status_code == 400


def test_max_length_title_accepted(submitter):
    """Title of exactly 150 characters is accepted."""
    assert _post(submitter, title="a" * MAX_TITLE_LENGTH).status_code == 201


# ---------------------------------------------------------------------------
# Description validation
# ---------------------------------------------------------------------------


def test_missing_description_key_rejected(submitter):
    """Body missing the description key is rejected with 400."""
    res = submitter.post("/api/bug-reports", json={"title": "Bug"})
    assert res.status_code == 400
    assert "description" in res.get_json()["error"]


def test_empty_description_rejected(submitter):
    """Empty string description is rejected with 400."""
    assert _post(submitter, description="").status_code == 400


def test_whitespace_description_rejected(submitter):
    """Whitespace-only description is rejected with 400."""
    assert _post(submitter, description="   ").status_code == 400


def test_non_string_description_rejected(submitter):
    """Integer and null descriptions are rejected with 400."""
    assert (
        submitter.post(
            "/api/bug-reports", json={"title": "Bug", "description": 42}
        ).status_code
        == 400
    )
    assert (
        submitter.post(
            "/api/bug-reports", json={"title": "Bug", "description": None}
        ).status_code
        == 400
    )


def test_oversized_description_rejected(submitter):
    """Description longer than 5000 characters is rejected with 400."""
    assert (
        _post(submitter, description="a" * (MAX_DESCRIPTION_LENGTH + 1)).status_code
        == 400
    )


def test_max_length_description_accepted(submitter):
    """Description of exactly 5000 characters is accepted."""
    assert _post(submitter, description="a" * MAX_DESCRIPTION_LENGTH).status_code == 201


# ---------------------------------------------------------------------------
# Successful submission
# ---------------------------------------------------------------------------


def test_valid_submission_returns_201(submitter):
    """Valid submission returns 201 with id, title, description, and created_at."""
    res = _post(
        submitter,
        title="Button broken",
        description="The submit button does not work on mobile.",
    )
    assert res.status_code == 201
    data = res.get_json()
    assert data["title"] == "Button broken"
    assert data["description"] == "The submit button does not work on mobile."
    assert "id" in data
    assert "created_at" in data


def test_title_and_description_are_trimmed(submitter):
    """Leading and trailing whitespace is stripped before storage."""
    res = _post(submitter, title="  Login bug  ", description="  crashes on login  ")
    assert res.status_code == 201
    data = res.get_json()
    assert data["title"] == "Login bug"
    assert data["description"] == "crashes on login"


def test_report_persisted_with_correct_fields(app, submitter):
    """The saved row has the correct user_id, title, and description."""
    res = _post(submitter, title="Persist check", description="persist check body")
    report_id = res.get_json()["id"]
    with app.app_context():
        report = _db.session.get(BugReport, report_id)
        user = _db.session.execute(
            select(User).where(User.username == SUBMITTER)
        ).scalar()
        assert report is not None
        assert report.user_id == user.id
        assert report.title == "Persist check"
        assert report.description == "persist check body"
        assert report.created_at is not None


# ---------------------------------------------------------------------------
# Admin access — list endpoint
# ---------------------------------------------------------------------------


def test_ordinary_user_cannot_list_reports(submitter):
    """A user not in BUG_REPORT_ADMIN_IDS receives 403."""
    assert submitter.get("/api/bug-reports").status_code == 403


def test_missing_env_var_denies_access(submitter, monkeypatch):
    """GET returns 403 when BUG_REPORT_ADMIN_IDS is not set."""
    monkeypatch.delenv("BUG_REPORT_ADMIN_IDS", raising=False)
    assert submitter.get("/api/bug-reports").status_code == 403


def test_empty_env_var_denies_access(submitter, monkeypatch):
    """GET returns 403 when BUG_REPORT_ADMIN_IDS is set but empty."""
    monkeypatch.setenv("BUG_REPORT_ADMIN_IDS", "")
    assert submitter.get("/api/bug-reports").status_code == 403


def test_whitespace_only_env_var_denies_access(submitter, monkeypatch):
    """GET returns 403 when BUG_REPORT_ADMIN_IDS contains only commas/spaces."""
    monkeypatch.setenv("BUG_REPORT_ADMIN_IDS", " , , ")
    assert submitter.get("/api/bug-reports").status_code == 403


def test_authorized_admin_can_list_reports(submitter, monkeypatch):
    """A user listed in BUG_REPORT_ADMIN_IDS can retrieve reports."""
    user_id = _get_user_id(submitter)
    _post(submitter, title="Auth test", description="auth test report")
    monkeypatch.setenv("BUG_REPORT_ADMIN_IDS", str(user_id))
    res = submitter.get("/api/bug-reports")
    assert res.status_code == 200
    assert "reports" in res.get_json()


def test_get_response_shape(submitter, monkeypatch):
    """Each report includes id, title, description, user_id, submitted_by, created_at."""  # noqa: E501
    user_id = _get_user_id(submitter)
    _post(submitter, title="Shape test", description="shape test body")
    monkeypatch.setenv("BUG_REPORT_ADMIN_IDS", str(user_id))
    reports = submitter.get("/api/bug-reports").get_json()["reports"]
    assert len(reports) >= 1
    report = next(r for r in reports if r["description"] == "shape test body")
    assert "id" in report
    assert "title" in report
    assert "description" in report
    assert "user_id" in report
    assert "submitted_by" in report
    assert "created_at" in report
    assert report["title"] == "Shape test"
    assert report["submitted_by"] == SUBMITTER


def test_reports_ordered_newest_first(submitter, monkeypatch):
    """Reports are returned with the most recent submission first."""
    user_id = _get_user_id(submitter)
    _post(submitter, title="First report", description="first")
    _post(submitter, title="Second report", description="second")
    monkeypatch.setenv("BUG_REPORT_ADMIN_IDS", str(user_id))
    reports = submitter.get("/api/bug-reports").get_json()["reports"]
    own = [r for r in reports if r["submitted_by"] == SUBMITTER]
    assert len(own) >= 2
    assert own[0]["title"] == "Second report"
    assert own[1]["title"] == "First report"


def test_reports_from_multiple_users(two_clients, monkeypatch):
    """Reports from two different users both appear with correct submitted_by."""
    client_a, client_b = two_clients
    user_id_a = _get_user_id(client_a)
    _post(client_a, title="Report A", description="report from submitter")
    _post(client_b, title="Report B", description="report from other")

    monkeypatch.setenv("BUG_REPORT_ADMIN_IDS", str(user_id_a))
    reports = client_a.get("/api/bug-reports").get_json()["reports"]

    submitters = {r["submitted_by"] for r in reports}
    assert SUBMITTER in submitters
    assert OTHER in submitters


# ---------------------------------------------------------------------------
# DELETE endpoint
# ---------------------------------------------------------------------------


def test_delete_requires_login(logged_out_client, submitter):
    """Unauthenticated DELETE returns 401."""
    report_id = _post(
        submitter, title="Auth check", description="auth check"
    ).get_json()["id"]
    assert logged_out_client.delete(f"/api/bug-reports/{report_id}").status_code == 401


def test_delete_non_admin_forbidden(two_clients, monkeypatch):
    """Non-admin user receives 403 when attempting to delete."""
    client_a, client_b = two_clients
    report_id = _post(client_a, title="To delete", description="body").get_json()["id"]
    monkeypatch.delenv("BUG_REPORT_ADMIN_IDS", raising=False)
    assert client_b.delete(f"/api/bug-reports/{report_id}").status_code == 403


def test_delete_nonexistent_report(submitter, monkeypatch):
    """DELETE on a report ID that does not exist returns 404."""
    user_id = _get_user_id(submitter)
    monkeypatch.setenv("BUG_REPORT_ADMIN_IDS", str(user_id))
    assert submitter.delete("/api/bug-reports/999999").status_code == 404


def test_delete_removes_report(app, submitter, monkeypatch):
    """Successful DELETE returns 204 and removes the row from the database."""
    user_id = _get_user_id(submitter)
    report_id = _post(
        submitter, title="Delete me", description="to be removed"
    ).get_json()["id"]
    monkeypatch.setenv("BUG_REPORT_ADMIN_IDS", str(user_id))

    res = submitter.delete(f"/api/bug-reports/{report_id}")
    assert res.status_code == 204
    assert res.data == b""

    with app.app_context():
        assert _db.session.get(BugReport, report_id) is None


def test_delete_removes_only_target_report(app, submitter, monkeypatch):
    """Deleting one report does not affect other reports."""
    user_id = _get_user_id(submitter)
    id_a = _post(submitter, title="Keep me", description="keep").get_json()["id"]
    id_b = _post(submitter, title="Delete me", description="remove").get_json()["id"]
    monkeypatch.setenv("BUG_REPORT_ADMIN_IDS", str(user_id))

    submitter.delete(f"/api/bug-reports/{id_b}")

    with app.app_context():
        assert _db.session.get(BugReport, id_a) is not None
        assert _db.session.get(BugReport, id_b) is None


def test_delete_idempotent_second_delete_is_404(submitter, monkeypatch):
    """A second DELETE on the same ID returns 404."""
    user_id = _get_user_id(submitter)
    report_id = _post(submitter, title="Once", description="once").get_json()["id"]
    monkeypatch.setenv("BUG_REPORT_ADMIN_IDS", str(user_id))

    assert submitter.delete(f"/api/bug-reports/{report_id}").status_code == 204
    assert submitter.delete(f"/api/bug-reports/{report_id}").status_code == 404


def test_admin_can_delete_another_users_report(two_clients, monkeypatch):
    """Admin can delete a report submitted by a different user."""
    client_a, client_b = two_clients
    user_id_a = _get_user_id(client_a)
    report_id = _post(
        client_b, title="From other", description="other user report"
    ).get_json()["id"]
    monkeypatch.setenv("BUG_REPORT_ADMIN_IDS", str(user_id_a))

    assert client_a.delete(f"/api/bug-reports/{report_id}").status_code == 204


# ---------------------------------------------------------------------------
# Database cascade
# ---------------------------------------------------------------------------


def test_deleting_user_removes_their_reports(app, submitter):
    """Bug reports are removed when the submitting user is deleted."""
    report_id = _post(
        submitter, title="Cascade check", description="cascade check"
    ).get_json()["id"]
    with app.app_context():
        _db.session.execute(delete(User).where(User.username == SUBMITTER))
        _db.session.commit()
        assert _db.session.get(BugReport, report_id) is None
