"""Tests for deployment-specific configuration (CORS, session cookies, handlers)."""


class TestProductionConfig:
    """App config when ALLOWED_ORIGIN is set (Lambda / Amplify production)."""

    def test_session_samesite_is_none_in_production(self, monkeypatch):
        """SESSION_COOKIE_SAMESITE is 'None' when ALLOWED_ORIGIN is set."""
        monkeypatch.setenv("ALLOWED_ORIGIN", "https://demo.example.amplifyapp.com")
        from app import create_app

        app = create_app()
        assert app.config["SESSION_COOKIE_SAMESITE"] == "None"

    def test_session_secure_is_true_in_production(self, monkeypatch):
        """SESSION_COOKIE_SECURE is True when ALLOWED_ORIGIN is set."""
        monkeypatch.setenv("ALLOWED_ORIGIN", "https://demo.example.amplifyapp.com")
        from app import create_app

        app = create_app()
        assert app.config["SESSION_COOKIE_SECURE"] is True


class TestDevelopmentConfig:
    """App config when ALLOWED_ORIGIN is unset (local Vite dev server)."""

    def test_session_samesite_is_lax_in_development(self, monkeypatch):
        """SESSION_COOKIE_SAMESITE is 'Lax' when ALLOWED_ORIGIN is unset."""
        monkeypatch.delenv("ALLOWED_ORIGIN", raising=False)
        from app import create_app

        app = create_app()
        assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"

    def test_session_secure_is_not_set_in_development(self, monkeypatch):
        """SESSION_COOKIE_SECURE is absent when ALLOWED_ORIGIN is unset."""
        monkeypatch.delenv("ALLOWED_ORIGIN", raising=False)
        from app import create_app

        app = create_app()
        assert not app.config.get("SESSION_COOKIE_SECURE", False)


class TestLambdaHandlers:
    """Lambda handler modules are importable and expose the expected entry points."""

    def test_lambda_handler_is_callable(self):
        """lambda_function exposes a callable 'handler' for API Gateway."""
        import lambda_function

        assert callable(lambda_function.handler)

    def test_migrate_handler_is_callable(self):
        """migrate_handler exposes a callable 'handler' for one-shot migration."""
        import migrate_handler

        assert callable(migrate_handler.handler)

    def test_utils_conflicts_importable(self):
        """utils.conflicts must be importable — it is packaged in the Lambda ZIP."""
        from utils.conflicts import find_conflicts, find_trip_conflicts

        assert callable(find_conflicts)
        assert callable(find_trip_conflicts)

    def test_permissions_importable(self):
        """permissions must be importable — packaged in the Lambda ZIP."""
        from permissions import can_edit_trip, can_view_trip, is_trip_participant

        assert callable(can_view_trip)
        assert callable(can_edit_trip)
        assert callable(is_trip_participant)

    def test_check_migration_safety_is_callable(self):
        """check_migration_safety exposes a callable handler."""
        import migrate_handler

        assert callable(migrate_handler.check_migration_safety)

    def test_check_migration_safety_on_migrated_db(self):
        """On a post-1e4738723243 DB, check_migration_safety returns already_migrated.

        The local dev DB is at 2455de419fd5 — trip_participants.username was
        replaced by user_id in 1e4738723243. The function must detect this and
        return a clear status rather than crashing with UndefinedColumn.
        """
        import migrate_handler

        result = migrate_handler.check_migration_safety({}, None)
        assert result["status"] == "already_migrated"
        assert "1e4738723243" in result["message"]
