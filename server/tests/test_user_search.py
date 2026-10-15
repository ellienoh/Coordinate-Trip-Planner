"""Tests for GET /api/users/search and GET /api/users/<username> (story 35)."""

import pytest
from sqlalchemy import delete

from extensions import db
from models import User

PASSWORD = "TestPass123!"
NAMES = ["srch_alice", "srch_alicia", "srch_bob", "srch_a_b", "srch_axb"]


def _remove_users(app):
    with app.app_context():
        db.session.execute(delete(User).where(User.username.like(r"srch\_%")))
        db.session.commit()


@pytest.fixture()
def searcher(app):
    """A logged-in client plus a handful of users to search for."""
    _remove_users(app)
    c = app.test_client()
    for name in ["srch_me"] + NAMES:
        res = app.test_client().post(
            "/api/auth/signup",
            json={
                "username": name,
                "display_name": name.title(),
                "email": f"{name}@coord.test",
                "password": PASSWORD,
            },
        )
        assert res.status_code == 201, res.get_json()
    res = c.post(
        "/api/auth/login", json={"identifier": "srch_me", "password": PASSWORD}
    )
    assert res.status_code == 200
    yield c
    _remove_users(app)


def _names(res):
    return [u["username"] for u in res.get_json()["users"]]


def test_search_requires_login(logged_out_client):
    assert logged_out_client.get("/api/users/search?q=a").status_code == 401


def test_exact_username_is_found(searcher):
    assert _names(searcher.get("/api/users/search?q=srch_bob")) == ["srch_bob"]


def test_partial_match_returns_all_matches(searcher):
    names = _names(searcher.get("/api/users/search?q=srch_ali"))
    assert names == ["srch_alice", "srch_alicia"]


def test_search_ignores_case_and_whitespace(searcher):
    names = _names(searcher.get("/api/users/search?q=%20SRCH_BOB%20"))
    assert names == ["srch_bob"]


def test_search_matches_middle_of_username(searcher):
    assert "srch_bob" in _names(searcher.get("/api/users/search?q=bob"))


def test_underscore_is_not_a_wildcard(searcher):
    # "a_b" must not also match "axb"
    names = _names(searcher.get("/api/users/search?q=a_b"))
    assert names == ["srch_a_b"]


def test_search_excludes_yourself(searcher):
    assert "srch_me" not in _names(searcher.get("/api/users/search?q=srch_"))


def test_no_matches_returns_empty_list(searcher):
    res = searcher.get("/api/users/search?q=zzzznomatch")
    assert res.status_code == 200
    assert res.get_json()["users"] == []


def test_empty_search_returns_nothing(searcher):
    for url in (
        "/api/users/search",
        "/api/users/search?q=",
        "/api/users/search?q=%20",
    ):
        res = searcher.get(url)
        assert res.status_code == 200
        assert res.get_json()["users"] == []


def test_too_long_search_is_rejected(searcher):
    assert searcher.get("/api/users/search?q=" + "a" * 51).status_code == 400


def test_results_do_not_leak_private_fields(searcher):
    user = searcher.get("/api/users/search?q=srch_bob").get_json()["users"][0]
    assert set(user) == {"username", "display_name", "profile_picture_url"}


def test_open_profile(searcher):
    res = searcher.get("/api/users/srch_bob")
    assert res.status_code == 200
    body = res.get_json()
    assert body["username"] == "srch_bob"
    assert "email" not in body


def test_open_profile_is_case_insensitive(searcher):
    assert searcher.get("/api/users/SRCH_Bob").status_code == 200


def test_open_unknown_profile_is_404(searcher):
    assert searcher.get("/api/users/srch_nobody").status_code == 404


def test_private_profile_hides_biography(app, searcher):
    with app.app_context():
        user = db.session.query(User).filter_by(username="srch_bob").one()
        user.biography = "secret bio"
        user.is_public = False
        db.session.commit()
    body = searcher.get("/api/users/srch_bob").get_json()
    assert body["is_public"] is False
    assert body["biography"] is None
