"""Trip model."""

from datetime import datetime, timezone

from extensions import db


class Trip(db.Model):
    """A trip with dates, budget, and participant editing permissions."""

    __tablename__ = "trips"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    budget = db.Column(db.Numeric(10, 2), nullable=True)
    participants_can_edit = db.Column(db.Boolean, nullable=False, default=False)
    is_public = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    owner_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organization_id = db.Column(
        db.Integer,
        db.ForeignKey("organizations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    is_archived = db.Column(db.Boolean, nullable=False, default=False)
    is_restricted = db.Column(
        db.Boolean, nullable=False, default=False, server_default=db.false()
    )
    owner = db.relationship("User", back_populates="owned_trips")
    organization_shared_with = db.relationship(
        "Organization", back_populates="trips_shared"
    )
    expenses = db.relationship(
        "TripExpense", back_populates="trip", cascade="all, delete-orphan"
    )
