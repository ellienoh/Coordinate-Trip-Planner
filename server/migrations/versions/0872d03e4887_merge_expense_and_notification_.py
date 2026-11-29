"""merge expense and notification migration heads

Revision ID: 0872d03e4887
Revises: 1bda62682860, a8c3f1e9b2d7
Create Date: 2026-11-20 00:57:39.393508

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0872d03e4887'
down_revision = ('1bda62682860', 'a8c3f1e9b2d7')
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass
