"""Tests for the bug report endpoints."""

import pytest
from sqlalchemy import delete, select

from extensions import db as _db
from models import BugReport, User

SUBMITTER = "br_submitter"
OTHER = "br_other"

MAX_LENGTH = 5000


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


def _post(client, description):
    return client.post("/api/bug-reports", json={"description": description})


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
    res = logged_out_client.post("/api/bug-reports", json={"description": "test"})
    assert res.status_code == 401


def test_get_requires_login(logged_out_client):
    """Unauthenticated GET returns 401."""
    assert logged_out_client.get("/api/bug-reports").status_code == 401


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def test_empty_description_rejected(submitter):
    """Empty string is rejected with 400."""
    assert _post(submitter, "").status_code == 400


def test_whitespace_description_rejected(submitter):
    """Whitespace-only description is rejected with 400."""
    assert _post(submitter, "   ").status_code == 400


def test_non_string_description_rejected(submitter):
    """Integer and null descriptions are rejected with 400."""
    assert (
        submitter.post("/api/bug-reports", json={"description": 42}).status_code == 400
    )
    assert (
        submitter.post("/api/bug-reports", json={"description": None}).status_code
        == 400
    )


def test_missing_description_key_rejected(submitter):
    """Body with no description key is rejected with 400."""
    assert submitter.post("/api/bug-reports", json={}).status_code == 400


def test_oversized_description_rejected(submitter):
    """Description longer than 5000 characters is rejected with 400."""
    assert _post(submitter, "a" * (MAX_LENGTH + 1)).status_code == 400


def test_max_length_description_accepted(submitter):
    """Description of exactly 5000 characters is accepted."""
    assert _post(submitter, "a" * MAX_LENGTH).status_code == 201


# ---------------------------------------------------------------------------
# Successful submission
# ---------------------------------------------------------------------------


def test_valid_submission_returns_201(submitter):
    """Valid submission returns 201 with id, description, and created_at."""
    res = _post(submitter, "The button does not work on mobile.")
    assert res.status_code == 201
    data = res.get_json()
    assert data["description"] == "The button does not work on mobile."
    assert "id" in data
    assert "created_at" in data


def test_description_is_trimmed(submitter):
    """Leading and trailing whitespace is stripped before storage."""
    res = _post(submitter, "  crashes on login  ")
    assert res.status_code == 201
    assert res.get_json()["description"] == "crashes on login"


def test_report_persisted_with_correct_user_id(app, submitter):
    """The saved row has the correct user_id and description."""
    report_id = _post(submitter, "persist check").get_json()["id"]
    with app.app_context():
        report = _db.session.get(BugReport, report_id)
        user = _db.session.execute(
            select(User).where(User.username == SUBMITTER)
        ).scalar()
        assert report is not None
        assert report.user_id == user.id
        assert report.description == "persist check"
        assert report.created_at is not None


# ---------------------------------------------------------------------------
# Developer access
# ---------------------------------------------------------------------------


def test_ordinary_user_cannot_list_reports(submitter):
    """A user not in BUG_REPORT_ADMINS receives 403."""
    assert submitter.get("/api/bug-reports").status_code == 403


def test_missing_env_var_denies_access(submitter, monkeypatch):
    """GET returns 403 when BUG_REPORT_ADMINS is not set."""
    monkeypatch.delenv("BUG_REPORT_ADMINS", raising=False)
    assert submitter.get("/api/bug-reports").status_code == 403


def test_empty_env_var_denies_access(submitter, monkeypatch):
    """GET returns 403 when BUG_REPORT_ADMINS is set but empty."""
    monkeypatch.setenv("BUG_REPORT_ADMINS", "")
    assert submitter.get("/api/bug-reports").status_code == 403


def test_whitespace_only_env_var_denies_access(submitter, monkeypatch):
    """GET returns 403 when BUG_REPORT_ADMINS contains only commas/spaces."""
    monkeypatch.setenv("BUG_REPORT_ADMINS", " , , ")
    assert submitter.get("/api/bug-reports").status_code == 403


def test_authorized_developer_can_list_reports(submitter, monkeypatch):
    """A user listed in BUG_REPORT_ADMINS can retrieve reports."""
    _post(submitter, "auth test report")
    monkeypatch.setenv("BUG_REPORT_ADMINS", SUBMITTER)
    res = submitter.get("/api/bug-reports")
    assert res.status_code == 200
    assert "reports" in res.get_json()


def test_get_response_shape(submitter, monkeypatch):
    """Each report includes id, description, user_id, submitted_by, created_at."""
    _post(submitter, "shape test")
    monkeypatch.setenv("BUG_REPORT_ADMINS", SUBMITTER)
    reports = submitter.get("/api/bug-reports").get_json()["reports"]
    assert len(reports) >= 1
    report = next(r for r in reports if r["description"] == "shape test")
    assert "id" in report
    assert "description" in report
    assert "user_id" in report
    assert "submitted_by" in report
    assert "created_at" in report
    assert report["submitted_by"] == SUBMITTER


def test_reports_from_multiple_users(two_clients, monkeypatch):
    """Reports from two different users both appear with correct submitted_by."""
    client_a, client_b = two_clients
    _post(client_a, "report from submitter")
    _post(client_b, "report from other")

    monkeypatch.setenv("BUG_REPORT_ADMINS", SUBMITTER)
    reports = client_a.get("/api/bug-reports").get_json()["reports"]

    submitters = {r["submitted_by"] for r in reports}
    assert SUBMITTER in submitters
    assert OTHER in submitters


# ---------------------------------------------------------------------------
# Database cascade
# ---------------------------------------------------------------------------


def test_deleting_user_removes_their_reports(app, submitter):
    """Bug reports are removed when the submitting user is deleted."""
    report_id = _post(submitter, "cascade check").get_json()["id"]
    with app.app_context():
        _db.session.execute(delete(User).where(User.username == SUBMITTER))
        _db.session.commit()
        assert _db.session.get(BugReport, report_id) is None
