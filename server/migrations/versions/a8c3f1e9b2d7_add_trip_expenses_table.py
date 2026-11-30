"""add trip_expenses table

Revision ID: a8c3f1e9b2d7
Revises: f277833bb137
Create Date: 2026-11-15 00:00:00.000000

"""

from alembic import op
import sqlalchemy as sa

revision = 'a8c3f1e9b2d7'
down_revision = 'f277833bb137'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'trip_expenses',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('trip_id', sa.Integer(), nullable=False),
        sa.Column('created_by', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('category', sa.String(length=100), nullable=False),
        sa.Column('amount', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['trip_id'],
            ['trips.id'],
            name='fk_trip_expenses_trip_id',
            ondelete='CASCADE',
        ),
        sa.ForeignKeyConstraint(
            ['created_by'],
            ['users.id'],
            name='fk_trip_expenses_created_by',
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'ix_trip_expenses_trip_id',
        'trip_expenses',
        ['trip_id'],
        unique=False,
    )
    op.create_index(
        'ix_trip_expenses_created_by',
        'trip_expenses',
        ['created_by'],
        unique=False,
    )


def downgrade():
    op.drop_index('ix_trip_expenses_created_by', table_name='trip_expenses')
    op.drop_index('ix_trip_expenses_trip_id', table_name='trip_expenses')
    op.drop_table('trip_expenses')
