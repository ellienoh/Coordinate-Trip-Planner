"""add trip_availability table

Revision ID: c3d8f2a91e05
Revises: bf005c373fb4
Create Date: 2026-10-22 00:00:00.000000

"""

from alembic import op
import sqlalchemy as sa

revision = 'c3d8f2a91e05'
down_revision = 'bf005c373fb4'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'trip_availability',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('trip_id', sa.Integer(), nullable=False),
        sa.Column('username', sa.String(length=255), nullable=False),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('end_date', sa.Date(), nullable=False),
        sa.Column('preferred', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['trip_id'],
            ['trips.id'],
            name='fk_trip_availability_trip_id',
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'ix_trip_availability_trip_id',
        'trip_availability',
        ['trip_id'],
        unique=False,
    )


def downgrade():
    op.drop_index('ix_trip_availability_trip_id', table_name='trip_availability')
    op.drop_table('trip_availability')
