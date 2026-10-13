"""Trip participant model."""

from sqlalchemy import UniqueConstraint

from extensions import db


class TripParticipant(db.Model):
    """A user who has been added as a participant on a trip."""

    __tablename__ = "trip_participants"

    id = db.Column(db.Integer, primary_key=True)
    trip_id = db.Column(db.Integer, nullable=False)
    username = db.Column(db.String(255), nullable=False)

    __table_args__ = (UniqueConstraint("trip_id", "username"),)
