"""Shared pytest fixtures."""

# ===========================================================================
# Test-database safety guard.
# Must run BEFORE the Flask app is imported so that DATABASE_URL is pinned
# to the test database before app.py's load_dotenv() can set it.
# ===========================================================================
import os
import pathlib


def _resolve_and_pin_test_db() -> str:
    """Read TEST_DATABASE_URL, validate it, and override DATABASE_URL.

    Aborts with a clear message if:
    - TEST_DATABASE_URL is missing
    - it points to a non-local host (guards against hitting AWS RDS)
    - it points to the same database as DATABASE_URL (guards against
      accidentally running tests against the development database)
    """
    from dotenv import dotenv_values
    from sqlalchemy.engine import make_url

    _env = dotenv_values(pathlib.Path(__file__).parent.parent / ".env")

    # Shell env takes precedence over .env file (consistent with dotenv behaviour)
    test_url_str = os.environ.get("TEST_DATABASE_URL") or _env.get("TEST_DATABASE_URL")

    if not test_url_str:
        raise SystemExit(
            "\n[pytest] ABORT: TEST_DATABASE_URL is not configured.\n"
            "Add it to server/.env, e.g.:\n"
            "  TEST_DATABASE_URL="
            "postgresql+psycopg://coordinate:devpass@localhost:5432/coordb_test\n"
        )

    try:
        parsed = make_url(test_url_str)
    except Exception as exc:
        raise SystemExit(
            f"\n[pytest] ABORT: TEST_DATABASE_URL is not a valid URL: {exc}\n"
        )

    host = (parsed.host or "").lower()
    db_name = parsed.database or ""

    _local = {"localhost", "127.0.0.1", "::1"}
    if host not in _local:
        raise SystemExit(
            f"\n[pytest] ABORT: TEST_DATABASE_URL host '{host}' is not local.\n"
            "Tests may only target localhost / 127.0.0.1 / ::1 to protect\n"
            "the development and production databases.\n"
        )

    # Compare against the DATABASE_URL in .env (the canonical dev URL).
    # We read from the file rather than os.environ so that an already-set
    # DATABASE_URL env var (e.g. from a previous shell export) cannot mask
    # a misconfigured TEST_DATABASE_URL.
    dev_url_str = _env.get("DATABASE_URL", "")
    if dev_url_str:
        try:
            dev_db = make_url(dev_url_str).database or ""
        except Exception:
            dev_db = ""
        if db_name and db_name == dev_db:
            raise SystemExit(
                f"\n[pytest] ABORT: TEST_DATABASE_URL points to '{db_name}', "
                "which is the development database.\n"
                "Use a separate test database (e.g. coordb_test).\n"
            )

    # Pin DATABASE_URL so that app.py's load_dotenv() cannot overwrite it.
    os.environ["DATABASE_URL"] = test_url_str
    return test_url_str


_TEST_DB_URL: str = _resolve_and_pin_test_db()


def _ensure_test_db_exists(url_str: str) -> None:
    """Create the test database on the local server if it does not exist yet."""
    from sqlalchemy import create_engine, text
    from sqlalchemy.engine import make_url

    url = make_url(url_str)
    # Connect to the built-in "postgres" DB, since the test DB may not exist yet.
    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as conn:
            exists = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": url.database},
            ).scalar()
            if not exists:
                conn.execute(text(f'CREATE DATABASE "{url.database}"'))
    finally:
        admin.dispose()


# ===========================================================================
# Normal imports — app.py's module-level load_dotenv() runs as a side-effect
# of "from app import create_app" below, but DATABASE_URL is already set so
# load_dotenv() will leave it untouched.
# ===========================================================================

import pytest  # noqa: E402
from sqlalchemy import delete, select  # noqa: E402

from app import create_app  # noqa: E402
from extensions import db as _db  # noqa: E402
from models import (  # noqa: E402
    Activity,
    Notification,
    Trip,
    TripAvailability,
    TripInvitation,
    TripParticipant,
    User,
)

_PARTICIPANT_USERNAME = "s7_participant"

OWNER = {
    "username": "s7_owner",
    "display_name": "S7 Owner",
    "email": "s7owner@coord.test",
    "password": "TestPass123!",
}

MEMBER = {
    "username": "s7_member",
    "display_name": "S7 Member",
    "email": "s7_member@coord.test",
    "password": "TestPass123!",
}

ORGANIZER = {
    "username": "s7_organizer",
    "display_name": "S7 Organizer",
    "email": "s7_organizer@coord.test",
    "password": "TestPass123!",
}


def _delete_test_user(app, username):
    """Delete a user and everything that hangs off their trips."""
    with app.app_context():
        user = _db.session.execute(
            select(User).where(User.username == username)
        ).scalar()
        if user is None:
            return

        trip_ids = select(Trip.id).where(Trip.owner_id == user.id)

        _db.session.execute(
            delete(TripParticipant).where(TripParticipant.trip_id.in_(trip_ids))
        )
        _db.session.execute(
            delete(TripInvitation).where(TripInvitation.trip_id.in_(trip_ids))
        )

        # Also remove invitations where this user is the invitee
        _db.session.execute(
            delete(TripInvitation).where(TripInvitation.invitee_id == user.id)
        )
        _db.session.execute(
            delete(TripAvailability).where(TripAvailability.user_id == user.id)
        )
        _db.session.execute(delete(Notification).where(Notification.user_id == user.id))
        _db.session.execute(
            delete(TripParticipant).where(TripParticipant.user_id == user.id)
        )
        _db.session.execute(delete(Activity).where(Activity.trip_id.in_(trip_ids)))
        _db.session.execute(delete(Trip).where(Trip.owner_id == user.id))
        _db.session.execute(delete(User).where(User.id == user.id))
        _db.session.commit()


def _signup_test_user(client, username, email, display_name="Test User"):
    """Temporarily create a user account for testing. Returns the user dict."""
    res = client.post(
        "/api/auth/signup",
        json={
            "username": username,
            "display_name": display_name,
            "email": email,
            "password": "TestPass123!",
        },
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()


@pytest.fixture(scope="module")
def app():
    """Single application instance shared across a test module."""
    return create_app(
        {
            "TESTING": True,
            "PASSWORD_HASH_METHOD": "pbkdf2:sha256:1",
        }
    )


@pytest.fixture(autouse=True)
def disable_org_chat_membership_sync(monkeypatch):
    """Keep organization tests from making external Stream requests."""
    monkeypatch.setattr("routes.organizations.default_org_chat", lambda *_args: True)
    monkeypatch.setattr(
        "routes.organizations.add_member_to_org_chat", lambda *_args: None
    )
    monkeypatch.setattr(
        "routes.organizations.remove_member_from_org_chat", lambda *_args: None
    )
    monkeypatch.setattr(
        "routes.organizations.sync_org_chat_role", lambda *_args, **_kwargs: None
    )
    monkeypatch.setattr(
        "routes.organizations.delete_existing_org_chat", lambda *_args: False
    )


@pytest.fixture(autouse=True)
def disable_dm_freeze_sync(monkeypatch):
    """Keep non-chat tests from calling Stream when privacy or blocks change."""
    monkeypatch.setattr("routes.profile.refresh_all_dms_for", lambda *_a, **_k: None)


@pytest.fixture()
def logged_out_client(app):
    """A client with no session, user not authenticated."""
    return app.test_client()


@pytest.fixture()
def owner(app):
    """Owner account; its trips and the user are removed afterward."""
    _delete_test_user(app, OWNER["username"])
    yield OWNER
    _delete_test_user(app, OWNER["username"])


@pytest.fixture()
def client(app, owner):
    """Test client already logged in as the owner (signup sets the session)."""
    c = app.test_client()
    _signup_test_user(c, owner["username"], owner["email"], owner["display_name"])
    return c


@pytest.fixture()
def diff_client(app):
    """A second logged-in user who does NOT own the test trip."""
    username = "s7_diff"
    _delete_test_user(app, username)
    c = app.test_client()
    _signup_test_user(c, username, "s7diff@coord.test", "S7 Diff User")
    yield c
    _delete_test_user(app, username)


@pytest.fixture()
def test_invitee_user(app):
    """Invitee account, created with its own client so the owner stays logged in."""
    username = "s7_invitee"
    _delete_test_user(app, username)
    data = _signup_test_user(
        app.test_client(), username, "s7invitee@coord.test", "S7 Invitee"
    )
    yield {"username": username, "id": data["id"]}
    _delete_test_user(app, username)


@pytest.fixture()
def member_client(app):
    """Member account, created with its own client so the owner stays logged in."""
    username = "s7_member"
    _delete_test_user(app, username)
    c = app.test_client()
    _signup_test_user(c, username, "s7member@coord.test", "S7 Member")
    yield c
    _delete_test_user(app, username)


@pytest.fixture()
def test_trip(client):
    """Create a trip as the logged-in owner. Cleanup happens in `owner`."""
    res = client.post(
        "/api/trips",
        json={
            "title": "Story7 Test Trip",
            "start_date": "2027-01-01",
            "end_date": "2027-01-10",
            "budget": 1000.00,
            "participants_can_edit": True,
        },
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()["id"]


@pytest.fixture()
def test_notif(client):
    """Create a notification as the logged-in user"""
    res = client.post(
        "/api/notifs",
        json={"message": "Your request has been accepted"},
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()["id"]


@pytest.fixture()
def test_user(client):
    """Return the authenticated test user's public data."""
    return client.get("/api/auth/me").get_json()


@pytest.fixture()
def test_organization(client):
    """Create an organization as the logged-in owner. Cleanup happens in `owner`."""
    res = client.post(
        "/api/orgs",
        json={
            "title": "Story7 Test Organization",
            "about": "This is a test organization for Story7.",
            "is_public": True,
            "member_limit": 2,
            "request_to_join": True,
            "members": [{"username": "s7_member", "role": "member"}],
            "organizers": [{"username": "s7_organizer", "role": "organizer"}],
        },
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()["id"]


@pytest.fixture()
def open_organization(client):
    """A public organization anyone can join at once (no approval needed)."""
    res = client.post(
        "/api/orgs",
        json={
            "title": "Story7 Test Organization",
            "about": "This is a test organization for Story7.",
            "is_public": True,
            "member_limit": 2,
            "request_to_join": False,
        },
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()["id"]


@pytest.fixture()
def private_organization(client):
    """A private organization that requires approval to join."""
    res = client.post(
        "/api/orgs",
        json={
            "title": "Story7 Test Organization",
            "about": "This is a test organization for Story7.",
            "is_public": False,
            "member_limit": 2,
            "request_to_join": True,
        },
    )
    assert res.status_code == 201, res.get_json()
    return res.get_json()["id"]


@pytest.fixture()
def invitee_client(app):
    """A logged-in client acting as the trip invitee."""
    username = "s7_invitee_c"
    _delete_test_user(app, username)
    c = app.test_client()
    data = _signup_test_user(c, username, "s7inviteec@coord.test", "S7 Invitee C")
    yield c, {"username": username, "id": data["id"]}
    _delete_test_user(app, username)


@pytest.fixture()
def invited_client(app, test_trip, client):
    """A logged-in client who has a pending invitation to test_trip."""
    username = "s8_invited"
    _delete_test_user(app, username)
    c = app.test_client()
    _signup_test_user(c, username, "s8invited@coord.test", "S8 Invited")
    res = client.post(
        f"/api/trips/{test_trip}/invitations",
        json={"username": username},
    )
    assert res.status_code == 201, res.get_json()
    yield c, username
    _delete_test_user(app, username)


@pytest.fixture()
def participant_client(app, test_trip, client):
    """A logged-in user who is a participant (not owner) on the test trip."""
    _delete_test_user(app, _PARTICIPANT_USERNAME)
    c = app.test_client()
    _signup_test_user(
        c,
        _PARTICIPANT_USERNAME,
        "s7participant@coord.test",
        "S7 Participant",
    )
    res = client.post(
        f"/api/trips/{test_trip}/participants",
        json={"username": _PARTICIPANT_USERNAME},
    )
    assert res.status_code == 201, res.get_json()
    yield c
    _delete_test_user(app, _PARTICIPANT_USERNAME)


# ===========================================================================
# Session-level SQLAlchemy connection verification.
# Runs once before any test body executes; aborts the entire session if the
# live database connection is not pointing at the expected test database.
# ===========================================================================


@pytest.fixture(scope="session", autouse=True)
def _verify_db_connection():
    """Confirm via SQLAlchemy that tests will run against the test database."""
    from sqlalchemy import create_engine, text
    from sqlalchemy.engine import make_url

    expected_db = (make_url(_TEST_DB_URL).database or "").lower()

    engine = create_engine(_TEST_DB_URL, connect_args={"connect_timeout": 5})
    try:
        _ensure_test_db_exists(_TEST_DB_URL)
        with engine.connect() as conn:
            actual_db = (
                conn.execute(text("SELECT current_database()")).scalar() or ""
            ).lower()
    except Exception as exc:
        pytest.exit(
            f"\n[pytest] ABORT: cannot connect to test database: {exc}\n",
            returncode=1,
        )
    finally:
        engine.dispose()

    if actual_db != expected_db:
        pytest.exit(
            f"\n[pytest] ABORT: SQLAlchemy connected to '{actual_db}', "
            f"expected '{expected_db}'.\n"
            "Check TEST_DATABASE_URL in server/.env.\n",
            returncode=1,
        )


# ===========================================================================
# Session-level schema setup.
# Runs once after the connection check; applies any pending migrations so
# the test database always matches the current models.
# ===========================================================================


@pytest.fixture(scope="session", autouse=True)
def _migrate_test_db(_verify_db_connection):
    """Bring the test database up to the latest migration before any test."""
    from flask_migrate import upgrade

    app = create_app()
    with app.app_context():
        upgrade(directory=str(pathlib.Path(__file__).parent.parent / "migrations"))
