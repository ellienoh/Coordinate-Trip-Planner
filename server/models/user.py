"""User account model"""

import sqlalchemy as sa

from extensions import db


class User(db.Model):
    __tablename__ = "users"
    __table_args__ = (
        sa.CheckConstraint("username ~ '^[a-z0-9_]{3,50}$'"),
        sa.CheckConstraint("email = lower(email)"),
        sa.CheckConstraint(
            "dm_privacy IN ('anyone', 'mutual_friends', 'friends', 'nobody')",
            name="ck_users_dm_privacy",
        ),
        sa.CheckConstraint(
            "friends_list_visibility IN ('everyone', 'friends', 'nobody')",
            name="ck_users_friends_list_visibility",
        ),
        sa.CheckConstraint(
            "notif_preference IN ('site', 'email', 'both')",
            name="ck_users_notif_preference",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    display_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    pswd_hash = db.Column(db.String(255), nullable=False)
    biography = db.Column(db.String(1000), nullable=True)
    profile_picture_url = db.Column(db.String(500), nullable=True)
    is_public = db.Column(
        db.Boolean, nullable=False, default=True, server_default=sa.true()
    )
    # Who may send this user direct messages
    dm_privacy = db.Column(
        db.String(20), nullable=False, default="anyone", server_default="anyone"
    )
    # Who may view this user's friends list
    friends_list_visibility = db.Column(
        db.String(20), nullable=False, default="everyone", server_default="everyone"
    )
    # How the user wants to receive notifications: site-only, email-only, or both
    notif_preference = db.Column(
        db.String(10), nullable=False, default="site", server_default="site"
    )

    notifications = db.relationship(
        "Notification", back_populates="user", cascade="all, delete-orphan"
    )

    owned_organizations = db.relationship(
        "Organization",
        secondary="organization_members",
        primaryjoin="and_(User.id == organization_members.c.user_id, "
        "organization_members.c.role == 'owner')",
        viewonly=True,
        cascade="all, delete-orphan",
    )

    memberships = db.relationship(
        "Organization",
        secondary="organization_members",
        primaryjoin="and_(User.id == organization_members.c.user_id, "
        "organization_members.c.role != 'owner')",
        viewonly=True,
        back_populates="members",
    )

    org_join_requests = db.relationship(
        "Organization",
        secondary="organization_join_requests",
        back_populates="join_requests",
    )

    owned_trips = db.relationship(
        "Trip", back_populates="owner", cascade="all, delete-orphan"
    )

    current_trips = db.relationship(
        "Trip",
        primaryjoin="and_(User.id == Trip.owner_id, Trip.is_archived.is_(False))",
        viewonly=True,
        order_by="Trip.start_date",
    )

    archived_trips = db.relationship(
        "Trip",
        primaryjoin="and_(User.id == Trip.owner_id, Trip.is_archived.is_(True))",
        viewonly=True,
        order_by="Trip.start_date.desc()",
    )
