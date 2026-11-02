"""Organization model."""

import sqlalchemy as sa

from extensions import db

ROLE_OWNER = "owner"
ROLE_ORGANIZER = "organizer"
ROLE_MEMBER = "member"


class Organization(db.Model):
    """An organization that can own trips."""

    __tablename__ = "organizations"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    about = db.Column(db.String(1000), nullable=True)
    owner_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    is_archived = db.Column(db.Boolean, nullable=False, default=False)
    org_type = db.Column(db.String(50), nullable=True)
    is_public = db.Column(db.Boolean, nullable=False, default=False)
    request_to_join = db.Column(db.Boolean, nullable=False, default=False)
    member_limit = db.Column(db.Integer, nullable=True)
    member_count = db.Column(db.Integer, nullable=False, default=1)
    owner = db.relationship(
        "User",
        secondary="organization_members",
        primaryjoin="and_(Organization.id == organization_members.c.organization_id, "
        "organization_members.c.role == 'owner')",
        viewonly=True,
        uselist=False,
    )
    all_members = db.relationship(
        "User", secondary="organization_members", back_populates="memberships"
    )
    members = db.relationship(
        "User",
        secondary="organization_members",
        primaryjoin="and_(Organization.id == organization_members.c.organization_id, "
        "organization_members.c.role == 'member')",
        viewonly=True,
        order_by="User.username",
    )
    organizers = db.relationship(
        "User",
        secondary="organization_members",
        primaryjoin="and_(Organization.id == organization_members.c.organization_id, "
        "organization_members.c.role == 'organizer')",
        viewonly=True,
        order_by="User.username",
    )
    join_requests = db.relationship(
        "User",
        secondary="organization_join_requests",
        back_populates="org_join_requests",
        order_by="User.username",
    )
    trips_shared = db.relationship(
        "Trip",
        secondary="organization_trips_shared",
        back_populates="organizations_shared_with",
    )


member_association_table = db.Table(
    "organization_members",
    db.Column(
        "user_id",
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    db.Column(
        "organization_id",
        db.Integer,
        db.ForeignKey("organizations.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    db.Column(
        "role", db.String(20), nullable=False, default="member", server_default="member"
    ),
    sa.CheckConstraint(
        f"role IN ('{ROLE_MEMBER}', '{ROLE_ORGANIZER}', '{ROLE_OWNER}')",
        name="check_role_valid",
    ),
    sa.Index(
        "uq_one_owner_per_organization",
        "organization_id",
        unique=True,
        postgresql_where=sa.text("role = 'owner'"),
    ),
)

organization_join_requests_table = db.Table(
    "organization_join_requests",
    db.Column(
        "user_id",
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    db.Column(
        "organization_id",
        db.Integer,
        db.ForeignKey("organizations.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)

organization_trips_shared_table = db.Table(
    "organization_trips_shared",
    db.Column(
        "organization_id",
        db.Integer,
        db.ForeignKey("organizations.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    db.Column(
        "trip_id",
        db.Integer,
        db.ForeignKey("trips.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)
