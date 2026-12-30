import io
import json
from types import SimpleNamespace

import httpx
import pytest
from PIL import Image

import common


@pytest.mark.parametrize("fmt", ["JPEG", "PNG", "WEBP"])
def test_upload(monkeypatch, fmt):
    file = io.BytesIO()
    Image.new("RGB", (60, 40)).save(file, fmt)
    file.size = file.tell()
    monkeypatch.setattr(common, "st", SimpleNamespace(
        file_uploader=lambda *a, **kw: file, context=SimpleNamespace(cookies={})
    ))
    monkeypatch.setattr(common, "S", {})
    raw = common.photo("프로필 사진", "")
    assert raw == file.getvalue()

    def request(method, url, **opts):
        assert url.endswith("/api/profile/photo")
        assert opts["files"]["file"][1] == raw
        assert json.loads(opts["data"]["payload"]) == {"nickname": "테스터"}
        return httpx.Response(200, request=httpx.Request(method, url), json={"ok": True})

    monkeypatch.setattr(httpx, "request", request)
    assert common.api("profile", "PATCH", dict(nickname="테스터", avatar=raw))["ok"]
