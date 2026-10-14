"""merge friend requests into main

Revision ID: c1b5fcb3e342
Revises: a1b2c3d4e5f6, b54c744592aa
Create Date: 2026-10-13 18:17:46.966731

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c1b5fcb3e342'
down_revision = ('a1b2c3d4e5f6', 'b54c744592aa')
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass
