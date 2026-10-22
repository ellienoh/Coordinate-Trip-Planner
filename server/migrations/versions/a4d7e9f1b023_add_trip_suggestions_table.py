"""add trip_suggestions table

Revision ID: a4d7e9f1b023
Revises: bf005c373fb4
Create Date: 2026-10-21 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a4d7e9f1b023'
down_revision = 'bf005c373fb4'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'trip_suggestions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('trip_id', sa.Integer(), nullable=False),
        sa.Column('submitter_username', sa.String(length=255), nullable=False),
        sa.Column('note', sa.String(length=2000), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['trip_id'],
            ['trips.id'],
            name='fk_trip_suggestions_trip_id',
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'ix_trip_suggestions_trip_id',
        'trip_suggestions',
        ['trip_id'],
        unique=False,
    )


def downgrade():
    op.drop_index('ix_trip_suggestions_trip_id', table_name='trip_suggestions')
    op.drop_table('trip_suggestions')
