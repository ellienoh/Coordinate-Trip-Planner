from extensions import db


class TripInvitation(db.Model):
    """A pending or resolved invitation for a user to join a trip."""

    __tablename__ = "trip_invitations"

    id = db.Column(db.Integer, primary_key=True)
    trip_id = db.Column(db.Integer, nullable=False)
    invitee_username = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="pending")
