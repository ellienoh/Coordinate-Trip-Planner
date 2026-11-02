"""Add official organization trips and trip destinations."""

from alembic import op
import sqlalchemy as sa


revision = "e7f1a2b3c4d5"
down_revision = "2f4a8d1c9e70"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("trips", schema=None) as batch_op:
        batch_op.add_column(sa.Column("destination", sa.String(length=500), nullable=True))


def downgrade():
    with op.batch_alter_table("trips", schema=None) as batch_op:
        batch_op.drop_column("destination")
