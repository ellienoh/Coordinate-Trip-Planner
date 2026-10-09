import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS
from sqlalchemy import UniqueConstraint, select, text
from sqlalchemy.exc import SQLAlchemyError

from extensions import db, migrate
from models import Trip, TripInvitation, User
from routes.auth import auth_bp

load_dotenv()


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
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    db.init_app(app)
    migrate.init_app(app, db)
    CORS(app)
    app.register_blueprint(auth_bp)

    @app.get("/")
    def index():
        """Return a basic response from the backend root endpoint."""
        return jsonify(api="Coordinate backend")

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

    @app.post("/api/trips")
    def create_trip():
        """Create and store a new trip."""
        data = request.get_json(silent=True) or {}
        title = data.get("title", "").strip()
        start_date_str = data.get("start_date", "").strip()
        end_date_str = data.get("end_date", "").strip()
        budget = data.get("budget")
        participants_can_edit = bool(data.get("participants_can_edit", False))

        if not title:
            return jsonify(error="title is required"), 400
        if not start_date_str:
            return jsonify(error="start_date is required"), 400
        if not end_date_str:
            return jsonify(error="end_date is required"), 400

        try:
            start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
            end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
        except ValueError:
            return jsonify(error="Invalid date format. Use YYYY-MM-DD."), 400

        trip = Trip(
            title=title,
            start_date=start_date,
            end_date=end_date,
            budget=budget,
            participants_can_edit=participants_can_edit,
            created_at=datetime.now(timezone.utc),
        )
        db.session.add(trip)
        db.session.commit()

        return (
            jsonify(
                id=trip.id,
                title=trip.title,
                start_date=trip.start_date.isoformat(),
                end_date=trip.end_date.isoformat(),
                budget=str(trip.budget) if trip.budget is not None else None,
                participants_can_edit=trip.participants_can_edit,
                created_at=trip.created_at.isoformat(),
            ),
            201,
        )

    @app.get("/api/trips/<int:trip_id>")
    def get_trip(trip_id):
        """Return a trip by its ID."""
        trip = db.session.get(Trip, trip_id)
        if not trip:
            return jsonify(error="Trip not found"), 404

        return jsonify(
            id=trip.id,
            title=trip.title,
            start_date=trip.start_date.isoformat(),
            end_date=trip.end_date.isoformat(),
            budget=str(trip.budget) if trip.budget is not None else None,
            participants_can_edit=trip.participants_can_edit,
            created_at=trip.created_at.isoformat(),
        )

    @app.post("/api/trips/<int:trip_id>")
    def update_trip(trip_id):
        """Update a trip by its ID."""
        trip = db.session.get(Trip, trip_id)
        if not trip:
            return jsonify(error="Trip not found"), 404

        data = request.get_json(silent=True) or {}
        title = data.get("title", "").strip()
        start_date_str = data.get("start_date", "").strip()
        end_date_str = data.get("end_date", "").strip()
        budget = data.get("budget")
        participants_can_edit = bool(data.get("participants_can_edit", False))

        if title:
            trip.title = title
        if start_date_str:
            try:
                trip.start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
            except ValueError:
                return jsonify(error="Invalid start_date format. Use YYYY-MM-DD."), 400
        if end_date_str:
            try:
                trip.end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
            except ValueError:
                return jsonify(error="Invalid end_date format. Use YYYY-MM-DD."), 400
        if budget is not None:
            trip.budget = budget
        trip.participants_can_edit = participants_can_edit

        db.session.commit()

        return (
            jsonify(
                id=trip.id,
                title=trip.title,
                start_date=trip.start_date.isoformat(),
                end_date=trip.end_date.isoformat(),
                budget=str(trip.budget) if trip.budget is not None else None,
                participants_can_edit=trip.participants_can_edit,
                created_at=trip.created_at.isoformat(),
            ),
            200,
        )

    @app.post("/api/trips/<int:trip_id>/invitations")
    def create_trip_invitation(trip_id):
        """Create and store a new trip invitation."""
        if db.session.get(Trip, trip_id) is None:
            return jsonify(error="Trip not found"), 404

        data = request.get_json(silent=True) or {}
        invitee_username = data.get("username", "").strip()

        if not invitee_username:
            return jsonify(error="username is required"), 400

        if (
            db.session.execute(
                select(User).where(User.username == invitee_username)
            ).scalar()
            is None
        ):
            return jsonify(error="No Coordinate user with that username exists"), 404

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
        if db.session.get(Trip, trip_id) is None:
            return jsonify(error="Trip not found"), 404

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

    @app.delete("/api/trips/<int:trip_id>/participants/<username>")
    def remove_trip_participant(trip_id, username):
        """Remove a participant — disabled until trip ownership is implemented."""
        return jsonify(
            error="Not implemented: participant removal requires trip ownership"
        ), 501

    return app


app = create_app()
