"""bridge production head to Sprint 1 migration chain

The production RDS database was initially deployed with this revision as its
head.  It is a no-op merge of two genuinely parallel branches that both
descend from d05b9eed975f:

  Branch A: d05b9eed975f -> b7d6e77b8258 (trips) -> b788d5f6240b (users)
  Branch B: d05b9eed975f -> 33c75baa82a3 (trip_participants)

Both branches were applied to production on 2026-10-06 and confirmed via
CloudWatch logs.  The down_revision must remain a tuple so that Alembic
treats b788d5f6240b as a merged ancestor rather than an orphan head.

Revision ID: b0c886d2a8aa
Revises: (b788d5f6240b, 33c75baa82a3)
Create Date: 2026-10-06 16:59:06.609474

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b0c886d2a8aa'
down_revision = ('b788d5f6240b', '33c75baa82a3')
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass
