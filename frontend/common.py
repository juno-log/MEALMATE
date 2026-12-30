"""Server-to-server calls. Browser auth is handled by the small credentialed component."""

import os
import io
import base64
from pathlib import Path
import httpx
import streamlit as st
from PIL import Image, ImageOps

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
    try:
        r = httpx.request(
            method,
            API + "/api/" + path,
            params=params,
            json=body,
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


def jpeg(file, side=240):
    if file.size > 6_000_000:
        raise ValueError
    source = Image.open(file)
    if source.width * source.height > 20_000_000:
        raise ValueError
    im = ImageOps.exif_transpose(source).convert("RGB")
    im.thumbnail((side, side))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=78, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def photo(label, original, side=240):
    if original:
        st.image(base64.b64decode(original.split(",", 1)[1]), width=128)
    file = st.file_uploader(label, type=["jpg", "jpeg", "png", "webp"])
    if file:
        try:
            return jpeg(file, side)
        except (ValueError, OSError, Image.DecompressionBombError):
            st.error("사진 크기와 파일 형식을 확인하세요.")
            st.stop()
    return "" if original and st.checkbox("기존 사진 제거") else original


browser = st.components.v2.component(
    "meal_browser", js=(ROOT / "browser.js").read_text("utf8")
)


def auth_form(mode, **options):
    browser(data=dict(api=API, ui=UI, mode=mode, **options), key="auth_" + mode)
