import json
from io import BytesIO

import pytest
from fastapi import HTTPException
from PIL import Image

from app.routers import me
from app.services import storage
from test_admin import setup
from test_sessions import env, login, uid


@pytest.fixture
def objects(monkeypatch):
    files = {}

    def request(method, path, content=None):
        if method == "POST":
            files[path] = content
        elif method == "GET":
            return files[path.removeprefix("authenticated/")]
        elif method == "DELETE":
            del files[path]

    monkeypatch.setattr(storage, "PUBLIC", "https://example.supabase.co/storage/v1/object/public/meal-menus/")
    monkeypatch.setattr(storage, "request", request)
    return files


def upload(body, fmt="PNG"):
    b = BytesIO()
    Image.new("RGB", (960, 720), "blue").save(b, fmt)
    return dict(data={"payload": json.dumps(body)}, files={"file": ("test", b.getvalue())})


def test_profile_images(env, objects, monkeypatch):
    client, _, _ = env
    url = "/api/profile/photo"
    body = dict(nickname="테스터")
    assert client.post(url, **upload(body)).status_code == 401
    client.post("/api/auth/login", json=login)
    profile = {}
    monkeypatch.setattr(me, "profile", lambda data: profile)
    monkeypatch.setattr(me, "write", lambda method, table, data, row, filters: profile.update(row) or {"ok": True})
    assert client.post(url, **upload(body)).is_success
    first = profile["avatar"]
    assert first.startswith(uid + "/") and first.endswith(".webp")
    response = client.get(url)
    assert response.headers["content-type"] == "image/webp"
    assert Image.open(BytesIO(response.content)).size == (240, 180)
    assert client.patch(url, **upload(body, "JPEG")).is_success
    assert profile["avatar"] != first and len(objects) == 1
    assert client.patch("/api/profile", json=dict(body, avatar=first)).status_code == 409
    assert client.patch("/api/profile", json=body).is_success
    assert not objects
    profile["avatar"] = "00000000-0000-0000-0000-000000000000/" + "a" * 32 + ".webp"
    assert client.get(url).status_code == 404


def test_admin_images(env, objects, monkeypatch):
    client, _ = setup(env, monkeypatch, "MANAGER")
    url = "/api/admin/catalog/menus"
    body = dict(name="테스트국", active=True, category="한식", style="가볍게", tags=[])
    assert client.put(url + "/photo", **upload(body, "WEBP")).is_success
    row = client.get(url).json()[-1]
    assert row["image"].startswith(storage.PUBLIC)
    assert Image.open(BytesIO(next(iter(objects.values())))).size == (400, 300)
    assert client.put(url + "/photo", **upload(body)).status_code == 409
    assert len(objects) == 1
    assert client.delete(url + "/" + str(row["id"])).is_success
    assert not objects


def test_image_guards(env, objects, monkeypatch):
    client, _ = setup(env, monkeypatch, "USER")
    assert client.put("/api/admin/catalog/menus/photo", **upload({})).status_code == 403
    with pytest.raises(HTTPException) as err:
        storage.webp(b"not an image", 240)
    assert err.value.status_code == 422
    assert not objects
