"""add title to bug reports

Revision ID: a2b3c4d5e6f7
Revises: 66cca62c4bb8
Create Date: 2026-11-17 00:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "a2b3c4d5e6f7"
down_revision = "66cca62c4bb8"
branch_labels = None
depends_on = None


def upgrade():
    # Add the title column with a server default so existing rows get a
    # placeholder rather than violating the NOT NULL constraint.
    op.add_column(
        "bug_reports",
        sa.Column(
            "title",
            sa.String(150),
            nullable=False,
            server_default="Untitled Bug Report",
        ),
    )
    # Remove the DB-level default after the backfill.  Future inserts must
    # supply an explicit title (enforced by the application layer).
    op.alter_column("bug_reports", "title", server_default=None)


def downgrade():
    op.drop_column("bug_reports", "title")
