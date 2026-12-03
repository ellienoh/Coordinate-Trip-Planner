"""add_notif_preference_to_users

Revision ID: 1151bd3da75e
Revises: a9bb3a308df6
Create Date: 2026-11-29 15:17:25.419197

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '1151bd3da75e'
down_revision = 'a9bb3a308df6'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                'notif_preference',
                sa.String(length=10),
                server_default='site',
                nullable=False,
            )
        )
        batch_op.create_check_constraint(
            'ck_users_notif_preference',
            "notif_preference IN ('site', 'email', 'both')",
        )


def downgrade():
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_constraint('ck_users_notif_preference', type_='check')
        batch_op.drop_column('notif_preference')
