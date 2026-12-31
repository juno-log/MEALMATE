"""WebP objects are immutable. Only the backend has a storage credential."""
import io
import logging
import os
import re
from uuid import uuid4

import httpx
from fastapi import HTTPException
from PIL import Image, ImageOps

from .. import sessions as s

AVATARS = "meal-avatars"
MENUS = "meal-menus"
PUBLIC = s.BASE + "/storage/v1/object/public/" + MENUS + "/"
log = logging.getLogger(__name__)


def webp(raw, side):
    if len(raw) > 6_000_000:
        raise HTTPException(413, '6MB 이하의 사진을 선택하세요.')
    try:
        with Image.open(io.BytesIO(raw), formats=("JPEG", "PNG", "WEBP")) as source:
            if source.width * source.height > 20_000_000 or getattr(source, "is_animated", False):
                raise ValueError
            image = ImageOps.exif_transpose(source).convert("RGBA")
            image.thumbnail((side, side))
            image.info.clear()
            out = io.BytesIO()
            image.save(out, "WEBP", quality=82)
            return out.getvalue()
    except (ValueError, OSError, SyntaxError, Image.DecompressionBombError):
        raise HTTPException(422, "유효한 JPG, PNG, WebP 사진을 선택하세요.") from None


def request(method, path, content=None):
    key = os.getenv("SUPABASE_SECRET_KEY", "")
    if not key.startswith("sb_secret_") or not s.BASE.startswith("https://"):
        raise HTTPException(503, "Storage 설정을 확인하세요.")
    headers = {"apikey": key}
    if content is not None:
        headers.update({"Content-Type": "image/webp", "Cache-Control": "max-age=3600"})
    try:
        r = s.client.request(method, s.BASE + "/storage/v1/object/" + path,
                             headers=headers, content=content)
        r.raise_for_status()
        return r.content
    except httpx.HTTPError:
        raise HTTPException(502, "사진 저장소 요청에 실패했습니다.") from None


def object_path(ref, uid=None):
    prefix = uid + "/" if uid else PUBLIC
    if not ref or not ref.startswith(prefix):
        return None
    name = ref[len(prefix):]
    if not re.fullmatch(r"[a-f0-9]{32}\.webp", name):
        return None
    return AVATARS + "/" + ref if uid else MENUS + "/" + name


def discard(ref, uid=None):
    path = object_path(ref, uid)
    if path:
        try:
            request("DELETE", path)
        except HTTPException:
            log.warning("Storage cleanup failed for %s", path)


def replace(old, ref, raw, save, uid=None):
    if raw is not None:
        ref = (uid + "/" if uid else PUBLIC) + uuid4().hex + ".webp"
        request("POST", object_path(ref, uid), webp(raw, 240 if uid else 400))
    elif ref and (ref != old or not object_path(ref, uid)):
        raise HTTPException(409, "사진이 변경되었습니다. 새로고침 후 다시 시도하세요.")
    try:
        result = save(ref)
    except HTTPException as exc:
        # A timeout may have occurred after commit. Only undo definite rejections.
        if raw is not None and 400 <= exc.status_code < 500:
            discard(ref, uid)
        raise
    if old != ref:
        discard(old, uid)
    return result

