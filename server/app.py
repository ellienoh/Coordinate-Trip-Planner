import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError

load_dotenv()

db = SQLAlchemy()
migrate = Migrate()


class Trip(db.Model):
    """A planned trip with timing, budget, and collaboration settings."""

    __tablename__ = "trips"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    budget = db.Column(db.Numeric(10, 2), nullable=True)
    participants_can_edit = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


class TripInvitation(db.Model):
    """A pending or resolved invitation for a user to join a trip."""

    __tablename__ = "trip_invitations"

    id = db.Column(db.Integer, primary_key=True)
    trip_id = db.Column(db.Integer, nullable=False)
    invitee_username = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="pending")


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

    @app.get("/")
    def index():
        """Return a basic API descriptor for the backend root route."""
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

    return app


app = create_app()
