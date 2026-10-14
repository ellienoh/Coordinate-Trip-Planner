"""add trip ownership and archive status

Revision ID: 82ca536c2afa
Revises: b0c886d2a8aa
Create Date: 2026-10-10 15:06:45.077285

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '82ca536c2afa'
down_revision = 'b0c886d2a8aa'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("trips", sa.Column("owner_id", sa.Integer(), nullable=True))
    op.add_column("trips", sa.Column("is_archived", sa.Boolean(), nullable=True))

    connection = op.get_bind()
    connection.execute(
        sa.text("UPDATE trips SET is_archived = false WHERE is_archived IS NULL")
    )

    owner_id = connection.execute(
        sa.text("SELECT id FROM users ORDER BY id LIMIT 1")
    ).scalar()
    orphaned_trips = connection.execute(
        sa.text("SELECT count(*) FROM trips WHERE owner_id IS NULL")
    ).scalar_one()

    if orphaned_trips and owner_id is None:
        owner_id = connection.execute(
            sa.text(
                """
                INSERT INTO users
                    (username, display_name, email, pswd_hash, is_public)
                VALUES
                    ('legacy_owner', 'Legacy Owner',
                     'legacy-owner@coord.local', '!', true)
                RETURNING id
                """
            )
        ).scalar_one()

    if orphaned_trips:
        connection.execute(
            sa.text("UPDATE trips SET owner_id = :owner_id WHERE owner_id IS NULL"),
            {"owner_id": owner_id},
        )

    op.alter_column("trips", "owner_id", nullable=False)
    op.alter_column("trips", "is_archived", nullable=False)
    op.create_index("ix_trips_owner_id", "trips", ["owner_id"], unique=False)
    op.create_foreign_key(
        "fk_trips_owner_id_users",
        "trips",
        "users",
        ["owner_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade():
    op.drop_constraint("fk_trips_owner_id_users", "trips", type_="foreignkey")
    op.drop_index("ix_trips_owner_id", table_name="trips")
    op.drop_column("trips", "is_archived")
    op.drop_column("trips", "owner_id")
