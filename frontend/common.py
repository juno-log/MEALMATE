"""Server-to-server calls. Browser auth is handled by the small credentialed component."""

import os
import io
import json
import base64
from pathlib import Path
import httpx
import streamlit as st
from PIL import Image

S = st.session_state
API = os.getenv("MEAL_API_ORIGIN", "http://127.0.0.1:8001").rstrip("/")
UI = os.getenv("MEAL_UI_ORIGIN", "http://127.0.0.1:8502").rstrip("/")
COOKIE = ("__Host-" if API.startswith("https://") else "") + "meal_sid"
ROOT = Path(__file__).parent


def go(view, **updates):
    S.update(updates)
    S.view = view
    st.rerun()


def api(path, method="GET", body=None, params=None, binary=False, soft=False):
    cookies = {
        k: v
        for k, v in st.context.cookies.items()
        if k == COOKIE and (path == "auth/session" or S.get("user"))
    }
    if S.get("guest"):
        cookies[COOKIE + "_chat"] = S.guest
    options = {"json": body}
    if isinstance(body, dict):
        for field in ("avatar", "image"):
            if isinstance(body.get(field), bytes):
                payload = dict(body)
                raw = payload.pop(field)
                path += "/photo"
                options = {
                    "data": {"payload": json.dumps(payload, ensure_ascii=False)},
                    "files": {"file": ("photo", raw, "application/octet-stream")},
                }
                break
    try:
        r = httpx.request(
            method,
            API + "/api/" + path,
            params=params,
            **options,
            cookies=cookies,
            headers={"Origin": UI, "X-Meal-Request": "1"},
            timeout=70,
            trust_env=False,
        )
        if COOKIE + "_chat" in r.cookies:
            S.guest = r.cookies[COOKIE + "_chat"]
        if r.is_success:
            return r.content if binary else r.json()
        message = r.json().get("detail", "요청을 처리할 수 없습니다.")
    except (ValueError, httpx.HTTPError):
        message = "서버 연결을 확인한 후 다시 시도하세요."
    if soft:
        st.warning(message)
        return None
    st.error(message)
    if st.button("이전 화면으로 돌아가기"):
        go("home")
    st.stop()


def photo(label, original, menu=False, identity=""):
    legacy = original.startswith("data:image/jpeg;base64,")
    current = original
    if original:
        if legacy:
            current = base64.b64decode(original.split(",", 1)[1])
            preview = current
        elif menu:
            preview = original
        else:
            preview = api("profile/photo", binary=True, soft=True)
        if preview:
            st.image(preview, width=128)
    key = f"{label}_{identity}_{original[-44:]}"
    file = st.file_uploader(label, type=["jpg", "jpeg", "png", "webp"], key=key)
    if file:
        try:
            if file.size > 6_000_000:
                raise ValueError
            raw = file.getvalue()
            with Image.open(io.BytesIO(raw), formats=("JPEG", "PNG", "WEBP")) as im:
                if im.width * im.height > 20_000_000 or getattr(im, "is_animated", False):
                    raise ValueError
                im.verify()
            return raw
        except (ValueError, OSError, SyntaxError, Image.DecompressionBombError):
            st.error("6MB 이하, 2천만 화소 이하의 정지 사진을 선택하세요.")
            st.stop()
    return "" if original and st.checkbox("기존 사진 제거", key="remove_" + key) else current


browser = st.components.v2.component(
    "meal_browser", js=(ROOT / "browser.js").read_text("utf8")
)


def auth_form(mode, **options):
    browser(data=dict(api=API, ui=UI, mode=mode, **options), key="auth_" + mode)
