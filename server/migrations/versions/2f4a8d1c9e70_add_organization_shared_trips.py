"""Add organization-to-trip sharing."""

from alembic import op
import sqlalchemy as sa


revision = "2f4a8d1c9e70"
down_revision = ("1e4738723243", "2455de419fd5")
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "organization_trips_shared",
        sa.Column(
            "organization_id",
            sa.Integer(),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "trip_id",
            sa.Integer(),
            sa.ForeignKey("trips.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )


def downgrade():
    op.drop_table("organization_trips_shared")
