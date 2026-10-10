import os

from dotenv import load_dotenv

load_dotenv()

from flask import Flask, jsonify
from flask_cors import CORS
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from extensions import db, migrate
from routes.auth import auth_bp
from routes.trips import trips_bp

# # TODO: Delete this once user session and authentication is implemented.
# # This is a temporary function so that some trip functionality can be tested.
# def get_temporary_user_id():
#     """Return the logged-in user's id, or a temporary dev user while auth is missing."""
#     user_id = session.get("user_id")
#     if user_id is not None:
#         return user_id

#     if os.environ.get("DEV_FAKE_USER") == "1":
#         user = db.session.execute(
#             select(User).where(User.username == "dev_user")
#         ).scalar()
#         if user is None:
#             user = User(
#                 username="dev_user",
#                 display_name="Dev User",
#                 email="dev@example.com",
#                 pswd_hash="!",  # not a valid hash, so nobody can log in as this user
#             )
#             db.session.add(user)
#             db.session.commit()
#         return user.id
#     return None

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
    app.register_blueprint(trips_bp)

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

    return app


app = create_app()
