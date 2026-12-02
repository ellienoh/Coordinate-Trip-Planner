"""Trip access model."""

from sqlalchemy import UniqueConstraint

from extensions import db


class TripAccess(db.Model):
    """A member who is allowed to see a restricted organization trip."""

    __tablename__ = "trip_access"

    id = db.Column(db.Integer, primary_key=True)
    trip_id = db.Column(
        db.Integer,
        db.ForeignKey("trips.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    __table_args__ = (UniqueConstraint("trip_id", "user_id"),)
