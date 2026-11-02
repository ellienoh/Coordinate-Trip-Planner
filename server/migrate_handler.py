"""Lambda handler for applying Alembic database migrations.

Deploy this as a SEPARATE Lambda function (e.g. coordinate-migrate) using
the same ZIP as the API Lambda.  Never attach it to API Gateway.

Deployment steps:
  1. In the Lambda console, create a new function named coordinate-migrate.
  2. Upload the same coordinate-backend.zip used for the API function.
  3. Set the handler to: migrate_handler.handler
  4. Copy the DATABASE_URL (and SECRET_KEY if set) environment variables
     from the API function.  ALLOWED_ORIGIN is not required here.
  5. To run migrations: create a test event with any payload (e.g. {})
     and invoke the function.
  6. Verify success in CloudWatch Logs — Alembic prints each applied revision.

Running migrations this way never touches the API function, so there is no
risk of leaving the wrong handler in place.  The coordinate-migrate function
can be re-invoked after each deployment that adds new migrations.

DATABASE_URL is read from the Lambda environment variable — not hardcoded.
"""

from flask_migrate import upgrade
from sqlalchemy import text

from app import create_app


def handler(event, context):
    """Run flask db upgrade inside a Flask application context."""
    app = create_app()
    with app.app_context():
        upgrade()
    return {"status": "ok", "message": "Migrations applied successfully."}


def check_version(event, context):
    """Return the current alembic_version rows from the database.

    Read-only: executes only SELECT against alembic_version.
    Never calls upgrade(), stamp(), downgrade(), or any Alembic write operation.
    Safe to invoke at any time without risk of schema changes.
    """
    from extensions import db

    app = create_app()
    with app.app_context():
        rows = db.session.execute(
            text("SELECT version_num FROM alembic_version ORDER BY version_num")
        ).fetchall()
    return {
        "status": "ok",
        "version_nums": [r[0] for r in rows],
    }


def check_migration_safety(event, context):
    """Read-only pre-migration safety check for the bf005c373fb4 → 2455de419fd5 upgrade.

    Counts rows that 1e4738723243 would DELETE (usernames with no matching user),
    and returns the UNIQUE constraint names on trip_participants so the drop_constraint
    call can be verified before running.

    Read-only: SELECT and information_schema queries only.
    Never calls upgrade(), stamp(), downgrade(), or any Alembic write operation.
    Safe to invoke at any time without risk of schema changes.
    """
    from extensions import db

    app = create_app()
    with app.app_context():
        # Check whether the pre-migration schema is still in place.
        # If trip_participants.username is gone, migration 1e4738723243 already ran
        # and this check is no longer applicable.
        username_col_exists = db.session.execute(
            text(
                "SELECT COUNT(*) FROM information_schema.columns"
                " WHERE table_name = 'trip_participants'"
                "   AND column_name = 'username'"
            )
        ).scalar()

        if not username_col_exists:
            return {
                "status": "already_migrated",
                "message": (
                    "trip_participants.username does not exist — "
                    "migration 1e4738723243 has already been applied."
                ),
            }

        # Orphan counts — rows 1e4738723243 would permanently delete.
        # Returns counts only; no usernames or other personal data are exposed.
        orphan_participants = db.session.execute(
            text(
                "SELECT COUNT(*) FROM trip_participants tp"
                " WHERE NOT EXISTS ("
                "   SELECT 1 FROM users u WHERE u.username = tp.username"
                " )"
            )
        ).scalar()

        orphan_invitations = db.session.execute(
            text(
                "SELECT COUNT(*) FROM trip_invitations ti"
                " WHERE NOT EXISTS ("
                "   SELECT 1 FROM users u WHERE u.username = ti.invitee_username"
                " )"
            )
        ).scalar()

        # Unique constraint names on trip_participants.
        # 1e4738723243 drops trip_participants_trip_id_username_key — verify it exists.
        constraints = db.session.execute(
            text(
                "SELECT constraint_name FROM information_schema.table_constraints"
                " WHERE table_name = 'trip_participants'"
                "   AND constraint_type = 'UNIQUE'"
                " ORDER BY constraint_name"
            )
        ).fetchall()

    expected_constraint = "trip_participants_trip_id_username_key"
    constraint_names = [r[0] for r in constraints]

    return {
        "status": "ok",
        "orphan_trip_participants": orphan_participants,
        "orphan_trip_invitations": orphan_invitations,
        "trip_participants_unique_constraints": constraint_names,
        "expected_constraint_present": expected_constraint in constraint_names,
        "safe_to_migrate": (
            orphan_participants == 0
            and orphan_invitations == 0
            and expected_constraint in constraint_names
        ),
    }


def check_post_migration(event, context):
    """Verify revision and activities.note column in one read-only call.

    Read-only: two SELECTs only — alembic_version and information_schema.columns.
    Never calls upgrade(), stamp(), downgrade(), or any write operation.
    Use after applying 5c3aeb48649c to confirm both the revision advanced
    and the note column was physically created.
    """
    from extensions import db

    app = create_app()
    with app.app_context():
        revs = db.session.execute(
            text("SELECT version_num FROM alembic_version ORDER BY version_num")
        ).fetchall()
        cols = db.session.execute(
            text(
                "SELECT column_name, data_type, character_maximum_length, is_nullable"
                " FROM information_schema.columns"
                " WHERE table_name = 'activities' AND column_name = 'note'"
            )
        ).fetchall()
    return {
        "status": "ok",
        "version_nums": [r[0] for r in revs],
        "note_column": [
            {
                "column_name": r[0],
                "data_type": r[1],
                "max_length": r[2],
                "nullable": r[3],
            }
            for r in cols
        ],
        "note_column_found": len(cols) == 1,
    }
