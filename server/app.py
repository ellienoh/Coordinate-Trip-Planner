import os

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import UniqueConstraint, select, text
from sqlalchemy.exc import SQLAlchemyError

load_dotenv()

db = SQLAlchemy()
migrate = Migrate()


class TripInvitation(db.Model):
    """A pending or resolved invitation for a user to join a trip."""

    __tablename__ = "trip_invitations"

    id = db.Column(db.Integer, primary_key=True)
    trip_id = db.Column(db.Integer, nullable=False)
    invitee_username = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="pending")


class TripParticipant(db.Model):
    """A user who has been added as a participant on a trip."""

    __tablename__ = "trip_participants"

    id = db.Column(db.Integer, primary_key=True)
    trip_id = db.Column(db.Integer, nullable=False)
    username = db.Column(db.String(255), nullable=False)

    __table_args__ = (UniqueConstraint("trip_id", "username"),)


def create_app() -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ["DATABASE_URL"]
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me")
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "connect_args": {"connect_timeout": 3},
    }

    db.init_app(app)
    migrate.init_app(app, db)
    CORS(app)

    @app.get("/api/health")
    def health():
        """Return a simple status response to confirm the server is running."""
        try:
            db.session.execute(text("SELECT 1"))
            return jsonify(api="ok", database="ok")
        except SQLAlchemyError as exc:
            return (
                jsonify(api="ok", database="error", detail=exc.__class__.__name__),
                503,
            )

    @app.post("/api/trips/<int:trip_id>/invitations")
    def create_trip_invitation(trip_id):
        """Create and store a new trip invitation."""
        data = request.get_json(silent=True) or {}
        invitee_username = data.get("username", "").strip()

        if not invitee_username:
            return jsonify(error="username is required"), 400

        existing = db.session.execute(
            select(TripInvitation).where(
                TripInvitation.trip_id == trip_id,
                TripInvitation.invitee_username == invitee_username,
                TripInvitation.status == "pending",
            )
        ).scalar()
        if existing:
            return (
                jsonify(error="A pending invitation for this user already exists"),
                409,
            )

        invitation = TripInvitation(trip_id=trip_id, invitee_username=invitee_username)
        db.session.add(invitation)
        db.session.commit()

        return (
            jsonify(
                id=invitation.id,
                trip_id=invitation.trip_id,
                invitee_username=invitation.invitee_username,
                status=invitation.status,
            ),
            201,
        )

    @app.post("/api/trips/<int:trip_id>/participants")
    def add_trip_participant(trip_id):
        """Add a participant to a trip."""
        data = request.get_json(silent=True) or {}
        username = data.get("username", "").strip()

        if not username:
            return jsonify(error="username is required"), 400

        existing = db.session.execute(
            select(TripParticipant).where(
                TripParticipant.trip_id == trip_id,
                TripParticipant.username == username,
            )
        ).scalar()
        if existing:
            return (
                jsonify(error="This user is already a participant on this trip"),
                409,
            )

        participant = TripParticipant(trip_id=trip_id, username=username)
        db.session.add(participant)
        db.session.commit()

        return (
            jsonify(
                id=participant.id,
                trip_id=participant.trip_id,
                username=participant.username,
            ),
            201,
        )

    @app.get("/api/trips/<int:trip_id>/participants")
    def get_trip_participants(trip_id):
        """Return all participants for a trip."""
        rows = (
            db.session.execute(
                select(TripParticipant).where(TripParticipant.trip_id == trip_id)
            )
            .scalars()
            .all()
        )

        return jsonify(participants=[{"username": r.username} for r in rows])

    return app


app = create_app()
