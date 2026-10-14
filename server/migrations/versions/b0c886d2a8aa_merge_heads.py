"""bridge production head to Sprint 1 migration chain

The production RDS database was initially deployed with this revision as its
head (it was a no-op merge of two parallel git branches at the time).  When
the aws-deploy-prep branch was later integrated with main, the file was lost,
leaving the production alembic_version pointing at a revision that no longer
existed in the script directory.

Restored here as a simple no-op so that 'flask db upgrade head' can walk
forward from the production state.  The original down_revision was a tuple
('b788d5f6240b', '33c75baa82a3'); it is simplified to the single linear
ancestor '33c75baa82a3' because in the current graph b788d5f6240b is already
a strict ancestor of 33c75baa82a3 (not a parallel branch), so keeping the
tuple form would create an unresolvable merge-of-linear-chain for developers
who apply migrations sequentially.

Revision ID: b0c886d2a8aa
Revises: 33c75baa82a3
Create Date: 2026-10-06 16:59:06.609474

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b0c886d2a8aa'
down_revision = '33c75baa82a3'
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass
