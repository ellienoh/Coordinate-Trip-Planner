"""add activity position, make times nullable

Revision ID: 2455de419fd5
Revises: 1e4738723243
Create Date: 2026-10-31 21:28:08.681864

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '2455de419fd5'
down_revision = '1e4738723243'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('activities', schema=None) as batch_op:
        batch_op.add_column(sa.Column('position', sa.Integer(), server_default='0', nullable=False))
        batch_op.alter_column('start_time',
               existing_type=postgresql.TIME(),
               nullable=True)
        batch_op.alter_column('end_time',
               existing_type=postgresql.TIME(),
               nullable=True)

    # Give existing activities positions based on their current time order within each day
    op.execute("""
        UPDATE activities a SET position = sub.rn
        FROM (
            SELECT id, ROW_NUMBER() OVER (
                PARTITION BY trip_id, date ORDER BY start_time NULLS LAST, id
            ) - 1 AS rn
            FROM activities
        ) sub
        WHERE a.id = sub.id
    """)

    op.create_index(
        'ix_activities_trip_date_position',
        'activities',
        ['trip_id', 'date', 'position'],
    )
    op.create_check_constraint(
        'ck_activities_end_after_start',
        'activities',
        'start_time IS NULL OR end_time IS NULL OR end_time > start_time',
    )


def downgrade():
    op.drop_constraint('ck_activities_end_after_start', 'activities', type_='check')
    op.drop_index('ix_activities_trip_date_position', table_name='activities')

    # Fill in NULL times so the NOT NULL constraint can be restored
    op.execute("UPDATE activities SET start_time = '00:00' WHERE start_time IS NULL")
    op.execute("UPDATE activities SET end_time = start_time WHERE end_time IS NULL")

    with op.batch_alter_table('activities', schema=None) as batch_op:
        batch_op.alter_column('end_time',
               existing_type=postgresql.TIME(),
               nullable=False)
        batch_op.alter_column('start_time',
               existing_type=postgresql.TIME(),
               nullable=False)
        batch_op.drop_column('position')

    # ### end Alembic commands ###
