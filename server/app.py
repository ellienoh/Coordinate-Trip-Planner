import os

from dotenv import load_dotenv
from flask import Flask, jsonify
from flask_cors import CORS
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from extensions import db, migrate
from routes.activity import activity_bp
from routes.auth import auth_bp
from routes.availability import availability_bp
from routes.blocks import blocks_bp
from routes.friends import friends_bp
from routes.organizations import organizations_bp
from routes.profile import profile_bp
from routes.trips import trips_bp
from routes.users import users_bp
from routes.wishlist import wishlist_bp

load_dotenv()


def create_app() -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ["DATABASE_URL"]
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me")
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "connect_args": {"connect_timeout": 3},
    }
    # In production ALLOWED_ORIGIN is set to the Amplify URL.
    # Cross-origin requests require SameSite=None; Secure and explicit CORS
    # credentials support. Locally, Vite proxies /api to the same origin so
    # SameSite=Lax and plain CORS are sufficient.
    allowed_origin = os.environ.get("ALLOWED_ORIGIN")
    if allowed_origin:
        app.config["SESSION_COOKIE_SAMESITE"] = "None"
        app.config["SESSION_COOKIE_SECURE"] = True
    else:
        app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    # Reject huge request bodies early (10 MB picture + form overhead)
    app.config["MAX_CONTENT_LENGTH"] = 11 * 1024 * 1024

    db.init_app(app)
    migrate.init_app(app, db)

    if allowed_origin:
        CORS(app, supports_credentials=True, origins=[allowed_origin])
    else:
        CORS(app)
    app.register_blueprint(activity_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(availability_bp)
    app.register_blueprint(blocks_bp)
    app.register_blueprint(friends_bp)
    app.register_blueprint(trips_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(wishlist_bp)
    app.register_blueprint(organizations_bp)

    @app.errorhandler(413)
    def too_large(_error):
        """Return JSON when a request body is over the size limit."""
        return jsonify(error="Upload is too large (10 MB limit)."), 413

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
