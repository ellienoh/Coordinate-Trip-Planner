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

from app import create_app


def handler(event, context):
    """Run flask db upgrade inside a Flask application context."""
    app = create_app()
    with app.app_context():
        upgrade()
    return {"status": "ok", "message": "Migrations applied successfully."}
