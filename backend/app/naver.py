"""Check a single Supabase custom provider. Never return its credentials."""
import time
from threading import Lock

from fastapi import HTTPException

PROVIDER = "custom:naver"
ISSUER = "https://nid.naver.com"
_lock = Lock()
_expires = 0.0
_ready = False


def check():
    from .routers.admin import service
    try:
        cfg = service("GET", "/auth/v1/admin/custom-providers/" + PROVIDER)
    except HTTPException as exc:
        if exc.status_code == 404:
            return "Supabase에 custom:naver를 등록하세요."
        return "Supabase 운영 서버 키와 제공자 조회 권한을 확인하세요."
    if not isinstance(cfg, dict) or cfg.get("identifier") != PROVIDER:
        return "제공자 식별자를 확인하세요."
    if cfg.get("provider_type") != "oidc" or cfg.get("issuer") != ISSUER:
        return "OIDC 자동 검색과 발급자 주소를 확인하세요."
    if cfg.get("email_optional") is not True:
        return "네이버 제공자의 이메일 선택 설정을 켜세요."
    if cfg.get("enabled") is not True:
        return "네이버 제공자를 활성화하세요."
    return None


def enabled():
    global _expires, _ready
    with _lock:
        if time.monotonic() >= _expires:
            _ready = check() is None
            _expires = time.monotonic() + 60
        return _ready


def require_enabled():
    if not enabled():
        raise HTTPException(503, "네이버 로그인 연결을 준비 중입니다. 다른 로그인 방법을 이용해 주세요.")
