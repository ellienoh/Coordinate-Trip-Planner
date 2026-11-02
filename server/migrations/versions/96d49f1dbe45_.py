"""empty message

Revision ID: 96d49f1dbe45
Revises: c519d3161234
Create Date: 2026-10-30 20:14:23.945872

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '96d49f1dbe45'
down_revision = 'c519d3161234'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        "ALTER TABLE organization_join_requests "
        "RENAME CONSTRAINT uq_user_organization_join_request "
        "TO uq_user_org_join_request"
    )


def downgrade():
    op.execute(
        "ALTER TABLE organization_join_requests "
        "RENAME CONSTRAINT uq_user_org_join_request "
        "TO uq_user_organization_join_request"
    )
