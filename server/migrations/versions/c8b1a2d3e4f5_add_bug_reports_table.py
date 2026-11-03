"""add bug reports table

Revision ID: c8b1a2d3e4f5
Revises: 4efafd80bd30
Create Date: 2026-11-02 00:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "c8b1a2d3e4f5"
down_revision = "4efafd80bd30"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "bug_reports",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("bug_reports", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_bug_reports_user_id"), ["user_id"], unique=False
        )


def downgrade():
    with op.batch_alter_table("bug_reports", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_bug_reports_user_id"))

    op.drop_table("bug_reports")
