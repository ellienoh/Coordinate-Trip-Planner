"""empty message

Revision ID: 66cca62c4bb8
Revises: c2d4e6f8a0b1
Create Date: 2026-11-03 14:09:42.695379

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '66cca62c4bb8'
down_revision = 'c2d4e6f8a0b1'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('trips', schema=None) as batch_op:
        batch_op.drop_constraint('fk_trips_organization_id', type_='foreignkey')
        batch_op.create_foreign_key(
            'fk_trips_organization_id',   # explicit name instead of None
            'organizations', ['organization_id'], ['id'],
            ondelete='SET NULL',
        )


def downgrade():
    with op.batch_alter_table('trips', schema=None) as batch_op:
        batch_op.drop_constraint('fk_trips_organization_id', type_='foreignkey')
        batch_op.create_foreign_key(
            'fk_trips_organization_id',
            'organizations', ['organization_id'], ['id'],
            ondelete='CASCADE',
        )
