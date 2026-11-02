"""Remove redundant join request uniqueness constraint.

Revision ID: 97a1b2c3d4e5
Revises: 96d49f1dbe45
Create Date: 2026-10-30

"""
from alembic import op


revision = "97a1b2c3d4e5"
down_revision = "96d49f1dbe45"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint(
        "uq_user_org_join_request",
        "organization_join_requests",
        type_="unique",
    )


def downgrade():
    op.create_unique_constraint(
        "uq_user_org_join_request",
        "organization_join_requests",
        ["user_id", "organization_id"],
    )
