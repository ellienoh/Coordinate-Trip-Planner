"""Tests for profile picture upload, serving and removal (story 1)."""

import base64
import io

# A valid 1x1 PNG
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA"
    "60e6kgAAAABJRU5ErkJggg=="
)
PASSWORD = "TestPass123!"


def _upload(client, data, filename="pic.png"):
    return client.put(
        "/api/profile/picture",
        data={"picture": (io.BytesIO(data), filename)},
        content_type="multipart/form-data",
    )


def test_upload_requires_login(logged_out_client):
    assert _upload(logged_out_client, PNG).status_code == 401


def test_upload_saves_and_serves_picture(client, owner):
    res = _upload(client, PNG)
    assert res.status_code == 200
    url = res.get_json()["profile_picture_url"]
    assert url.startswith(f"/api/users/{owner['username']}/picture")

    served = client.get(url)
    assert served.status_code == 200
    assert served.mimetype == "image/png"
    assert served.data == PNG
    assert served.headers["X-Content-Type-Options"] == "nosniff"


def test_picture_is_visible_without_login(client, owner, logged_out_client):
    _upload(client, PNG)
    res = logged_out_client.get(f"/api/users/{owner['username']}/picture")
    assert res.status_code == 200


def test_upload_replaces_old_picture(client, owner):
    _upload(client, PNG)
    jpeg = b"\xff\xd8\xff\xe0" + b"0" * 20
    _upload(client, jpeg, "pic.jpg")
    served = client.get(f"/api/users/{owner['username']}/picture")
    assert served.mimetype == "image/jpeg"
    assert served.data == jpeg


def test_upload_without_file_is_rejected(client):
    res = client.put(
        "/api/profile/picture", data={}, content_type="multipart/form-data"
    )
    assert res.status_code == 400


def test_empty_file_is_rejected(client):
    assert _upload(client, b"").status_code == 400


def test_non_image_is_rejected(client):
    assert _upload(client, b"just some text").status_code == 400


def test_fake_extension_is_rejected(client):
    assert _upload(client, b"<script>alert(1)</script>", "evil.png").status_code == 400


def test_svg_is_rejected(client):
    svg = b'<svg xmlns="http://www.w3.org/2000/svg"></svg>'
    assert _upload(client, svg, "x.svg").status_code == 400


def test_file_over_10_mb_is_rejected(client, owner):
    big = PNG + b"0" * (10 * 1024 * 1024)
    assert _upload(client, big).status_code == 413
    assert client.get(f"/api/users/{owner['username']}/picture").status_code == 404


def test_file_at_10_mb_is_accepted(client):
    exact = PNG + b"0" * (10 * 1024 * 1024 - len(PNG))
    assert len(exact) == 10 * 1024 * 1024
    assert _upload(client, exact).status_code == 200


def test_delete_picture(client, owner):
    _upload(client, PNG)
    res = client.delete("/api/profile/picture")
    assert res.status_code == 200
    assert res.get_json()["profile_picture_url"] is None
    assert client.get(f"/api/users/{owner['username']}/picture").status_code == 404


def test_user_without_picture_is_404(client, owner):
    assert client.get(f"/api/users/{owner['username']}/picture").status_code == 404


def test_picture_removed_with_account(app, client, owner):
    _upload(client, PNG)
    res = client.delete("/api/profile", json={"password": PASSWORD})
    assert res.status_code == 200
    other = app.test_client()
    assert other.get(f"/api/users/{owner['username']}/picture").status_code == 404
