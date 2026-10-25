"""Trip participant model."""

from sqlalchemy import UniqueConstraint

from extensions import db


class TripParticipant(db.Model):
    """A user who has been added as a participant on a trip."""

    __tablename__ = "trip_participants"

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
    user = db.relationship("User")
    can_edit = db.Column(db.Boolean, nullable=False, default=False)

    __table_args__ = (UniqueConstraint("trip_id", "user_id"),)
