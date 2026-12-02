"""Tests for app methods"""

from flask import request
from sqlalchemy.exc import SQLAlchemyError

from app import create_app
from extensions import db


def test_index_returns_api_name(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.get_json() == {"api": "Coordinate backend"}


def test_health_reports_database_error(client, monkeypatch):
    def broken_execute(*args, **kwargs):
        raise SQLAlchemyError("database down")

    with monkeypatch.context() as patch:
        patch.setattr(db.session, "execute", broken_execute)
        resp = client.get("/api/health")

    assert resp.status_code == 503
    assert resp.get_json() == {
        "api": "ok",
        "database": "error",
        "detail": "SQLAlchemyError",
    }


def test_oversized_request_returns_json_413():
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SQLALCHEMY_ENGINE_OPTIONS": {},
            "MAX_CONTENT_LENGTH": 10,  # tiny limit so the test stays fast
        }
    )

    @app.post("/echo")
    def echo():
        request.get_data()  # reading the body enforces the limit
        return "ok"

    resp = app.test_client().post("/echo", data=b"x" * 100)
    assert resp.status_code == 413
    assert resp.get_json() == {"error": "Upload is too large (10 MB limit)."}
