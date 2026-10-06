"""One-time Lambda handler for applying Alembic database migrations.

Usage:
  1. In the AWS Lambda console, change the handler to migrate_handler.handler
  2. Create a test event with any payload (e.g., {}) and invoke once
  3. Check CloudWatch Logs for Alembic output confirming migrations ran
  4. Change the handler back to lambda_function.handler

Do NOT attach this handler to API Gateway.
DATABASE_URL is read from the Lambda environment variable — not hardcoded here.
"""

from flask_migrate import upgrade

from app import create_app


def handler(event, context):
    """Run flask db upgrade inside a Flask application context."""
    app = create_app()
    with app.app_context():
        upgrade()
    return {"status": "ok", "message": "Migrations applied successfully."}
