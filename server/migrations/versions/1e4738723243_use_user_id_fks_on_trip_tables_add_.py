"""use user_id FKs on trip tables, add participant can_edit

Revision ID: 1e4738723243
Revises: 9f4c9dcba894
Create Date: 2026-10-25 14:11:40.373258

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '1e4738723243'
down_revision = '9f4c9dcba894'
branch_labels = None
depends_on = None

def _backfill_ids(table, username_col, id_col):
    """Fill id_col from users by matching username; drop rows with no match."""
    op.execute(
        f"UPDATE {table} t SET {id_col} = u.id "
        f"FROM users u WHERE u.username = t.{username_col}"
    )
    op.execute(f"DELETE FROM {table} WHERE {id_col} IS NULL")
 
 
def _backfill_usernames(table, username_col, id_col):
    """Reverse of _backfill_ids, used by downgrade."""
    op.execute(
        f"UPDATE {table} t SET {username_col} = u.username "
        f"FROM users u WHERE u.id = t.{id_col}"
    )


def upgrade():
    # Each table: add the id column as nullable, backfill it, then make it
    # NOT NULL and add constraints in a second block. The backfill has to sit
    # between two batch blocks so it runs after the column exists and before
    # the old username column is dropped.
 
    # --- trip_availability ---
    with op.batch_alter_table('trip_availability', schema=None) as batch_op:
        batch_op.add_column(sa.Column('user_id', sa.Integer(), nullable=True))
 
    _backfill_ids('trip_availability', 'username', 'user_id')
 
    with op.batch_alter_table('trip_availability', schema=None) as batch_op:
        batch_op.alter_column('user_id', existing_type=sa.Integer(), nullable=False)
        batch_op.create_index(batch_op.f('ix_trip_availability_user_id'), ['user_id'], unique=False)
        batch_op.create_foreign_key('fk_trip_availability_user_id_users', 'users', ['user_id'], ['id'], ondelete='CASCADE')
        batch_op.drop_column('username')
 
    # --- trip_invitations ---
    with op.batch_alter_table('trip_invitations', schema=None) as batch_op:
        batch_op.add_column(sa.Column('invitee_id', sa.Integer(), nullable=True))
 
    _backfill_ids('trip_invitations', 'invitee_username', 'invitee_id')
 
    with op.batch_alter_table('trip_invitations', schema=None) as batch_op:
        batch_op.alter_column('invitee_id', existing_type=sa.Integer(), nullable=False)
        batch_op.create_index(batch_op.f('ix_trip_invitations_invitee_id'), ['invitee_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_trip_invitations_trip_id'), ['trip_id'], unique=False)
        batch_op.create_foreign_key('fk_trip_invitations_trip_id_trips', 'trips', ['trip_id'], ['id'], ondelete='CASCADE')
        batch_op.create_foreign_key('fk_trip_invitations_user_id_users', 'users', ['invitee_id'], ['id'], ondelete='CASCADE')
        batch_op.drop_column('invitee_username')
 
    # --- trip_participants ---
    with op.batch_alter_table('trip_participants', schema=None) as batch_op:
        batch_op.add_column(sa.Column('user_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('can_edit', sa.Boolean(), nullable=False, server_default=sa.false()))
 
    _backfill_ids('trip_participants', 'username', 'user_id')
 
    with op.batch_alter_table('trip_participants', schema=None) as batch_op:
        batch_op.alter_column('user_id', existing_type=sa.Integer(), nullable=False)
        batch_op.drop_constraint(batch_op.f('trip_participants_trip_id_username_key'), type_='unique')
        batch_op.create_index(batch_op.f('ix_trip_participants_trip_id'), ['trip_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_trip_participants_user_id'), ['user_id'], unique=False)
        batch_op.create_unique_constraint('uq_trip_participants_trip_id_user_id', ['trip_id', 'user_id'])
        batch_op.create_foreign_key('fk_trip_participants_user_id_users', 'users', ['user_id'], ['id'], ondelete='CASCADE')
        batch_op.create_foreign_key('fk_trip_participants_trip_id_trips', 'trips', ['trip_id'], ['id'], ondelete='CASCADE')
        batch_op.drop_column('username')
 
    # --- trip_suggestions ---
    with op.batch_alter_table('trip_suggestions', schema=None) as batch_op:
        batch_op.add_column(sa.Column('user_id', sa.Integer(), nullable=True))
 
    _backfill_ids('trip_suggestions', 'submitter_username', 'user_id')
 
    with op.batch_alter_table('trip_suggestions', schema=None) as batch_op:
        batch_op.alter_column('user_id', existing_type=sa.Integer(), nullable=False)
        batch_op.create_index(batch_op.f('ix_trip_suggestions_user_id'), ['user_id'], unique=False)
        batch_op.create_foreign_key('fk_trip_suggestions_user_id_users', 'users', ['user_id'], ['id'], ondelete='CASCADE')
        batch_op.drop_column('submitter_username')
 
 
def downgrade():
    # Same shape in reverse: re-add the username column as nullable,
    # backfill it from users, then make it NOT NULL and drop the new pieces.
 
    # --- trip_suggestions ---
    with op.batch_alter_table('trip_suggestions', schema=None) as batch_op:
        batch_op.add_column(sa.Column('submitter_username', sa.VARCHAR(length=255), autoincrement=False, nullable=True))
 
    _backfill_usernames('trip_suggestions', 'submitter_username', 'user_id')
 
    with op.batch_alter_table('trip_suggestions', schema=None) as batch_op:
        batch_op.alter_column('submitter_username', existing_type=sa.VARCHAR(length=255), nullable=False)
        batch_op.drop_constraint('fk_trip_suggestions_user_id_users', type_='foreignkey')
        batch_op.drop_index(batch_op.f('ix_trip_suggestions_user_id'))
        batch_op.drop_column('user_id')
 
    # --- trip_participants ---
    with op.batch_alter_table('trip_participants', schema=None) as batch_op:
        batch_op.add_column(sa.Column('username', sa.VARCHAR(length=255), autoincrement=False, nullable=True))
 
    _backfill_usernames('trip_participants', 'username', 'user_id')
 
    with op.batch_alter_table('trip_participants', schema=None) as batch_op:
        batch_op.alter_column('username', existing_type=sa.VARCHAR(length=255), nullable=False)
        batch_op.drop_constraint('fk_trip_participants_trip_id_trips', type_='foreignkey')
        batch_op.drop_constraint('fk_trip_participants_user_id_users', type_='foreignkey')
        batch_op.drop_constraint('uq_trip_participants_trip_id_user_id', type_='unique')
        batch_op.drop_index(batch_op.f('ix_trip_participants_user_id'))
        batch_op.drop_index(batch_op.f('ix_trip_participants_trip_id'))
        batch_op.create_unique_constraint(batch_op.f('trip_participants_trip_id_username_key'), ['trip_id', 'username'], postgresql_nulls_not_distinct=False)
        batch_op.drop_column('can_edit')
        batch_op.drop_column('user_id')
 
    # --- trip_invitations ---
    with op.batch_alter_table('trip_invitations', schema=None) as batch_op:
        batch_op.add_column(sa.Column('invitee_username', sa.VARCHAR(length=255), autoincrement=False, nullable=True))
 
    _backfill_usernames('trip_invitations', 'invitee_username', 'invitee_id')
 
    with op.batch_alter_table('trip_invitations', schema=None) as batch_op:
        batch_op.alter_column('invitee_username', existing_type=sa.VARCHAR(length=255), nullable=False)
        batch_op.drop_constraint('fk_trip_invitations_trip_id_trips', type_='foreignkey')
        batch_op.drop_constraint('fk_trip_invitations_user_id_users', type_='foreignkey')
        batch_op.drop_index(batch_op.f('ix_trip_invitations_trip_id'))
        batch_op.drop_index(batch_op.f('ix_trip_invitations_invitee_id'))
        batch_op.drop_column('invitee_id')
 
    # --- trip_availability ---
    with op.batch_alter_table('trip_availability', schema=None) as batch_op:
        batch_op.add_column(sa.Column('username', sa.VARCHAR(length=255), autoincrement=False, nullable=True))
 
    _backfill_usernames('trip_availability', 'username', 'user_id')
 
    with op.batch_alter_table('trip_availability', schema=None) as batch_op:
        batch_op.alter_column('username', existing_type=sa.VARCHAR(length=255), nullable=False)
        batch_op.drop_constraint('fk_trip_availability_user_id_users', type_='foreignkey')
        batch_op.drop_index(batch_op.f('ix_trip_availability_user_id'))
        batch_op.drop_column('user_id')

