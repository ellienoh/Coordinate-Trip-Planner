from app import create_app


def test_health():
    """Check that the health route responds."""
    client = create_app().test_client()
    assert client.get("/api/health").status_code in (200, 503)
