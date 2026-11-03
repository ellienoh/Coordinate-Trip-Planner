"""Use a foreign key for one organization per trip."""

from alembic import op
import sqlalchemy as sa


revision = "c2d4e6f8a0b1"
down_revision = "beece796e788"
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    duplicate = connection.execute(
        sa.text(
            """
            SELECT trip_id
            FROM organization_trips_shared
            GROUP BY trip_id
            HAVING COUNT(*) > 1
            LIMIT 1
            """
        )
    ).first()
    if duplicate is not None:
        raise RuntimeError(
            "Cannot migrate trips shared with more than one organization."
        )

    with op.batch_alter_table("trips", schema=None) as batch_op:
        batch_op.add_column(sa.Column("organization_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_trips_organization_id",
            "organizations",
            ["organization_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_index("ix_trips_organization_id", ["organization_id"])

    connection.execute(
        sa.text(
            """
            UPDATE trips
            SET organization_id = (
                SELECT organization_id
                FROM organization_trips_shared
                WHERE organization_trips_shared.trip_id = trips.id
            )
            WHERE id IN (SELECT trip_id FROM organization_trips_shared)
            """
        )
    )
    op.drop_table("organization_trips_shared")


def downgrade():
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
    connection = op.get_bind()
    connection.execute(
        sa.text(
            """
            INSERT INTO organization_trips_shared (organization_id, trip_id)
            SELECT organization_id, id
            FROM trips
            WHERE organization_id IS NOT NULL
            """
        )
    )
    with op.batch_alter_table("trips", schema=None) as batch_op:
        batch_op.drop_index("ix_trips_organization_id")
        batch_op.drop_constraint("fk_trips_organization_id", type_="foreignkey")
        batch_op.drop_column("organization_id")
