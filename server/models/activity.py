"""Activity model."""

from datetime import datetime, timezone

from extensions import db


class Activity(db.Model):
    """An activity scheduled within a trip."""

    __tablename__ = "activities"
    __table_args__ = (
        db.Index("ix_activities_trip_date_position", "trip_id", "date", "position"),
        db.CheckConstraint(
            "start_time IS NULL OR end_time IS NULL OR end_time > start_time",
            name="ck_activities_end_after_start",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    trip_id = db.Column(
        db.Integer,
        db.ForeignKey("trips.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title = db.Column(db.String(200), nullable=False)
    date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=True)
    end_time = db.Column(db.Time, nullable=True)
    location = db.Column(db.String(500), nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    position = db.Column(db.Integer, nullable=False, server_default="0")
    note = db.Column(db.String(500), nullable=True)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
