"""add friends_list_visibility to users

Revision ID: 4efafd80bd30
Revises: 2455de419fd5
Create Date: 2026-11-01 23:14:52.303819

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '4efafd80bd30'
down_revision = '2455de419fd5'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.add_column(sa.Column(
            'friends_list_visibility',
            sa.String(length=20),
            server_default='everyone',
            nullable=False,
        ))
        batch_op.create_check_constraint(
            'ck_users_friends_list_visibility',
            "friends_list_visibility IN ('everyone', 'friends', 'nobody')",
        )


def downgrade():
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_constraint('ck_users_friends_list_visibility', type_='check')
        batch_op.drop_column('friends_list_visibility')
