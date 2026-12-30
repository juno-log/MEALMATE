"""Fixed Supabase operations only. Never forward arbitrary URLs or browser JWTs."""

import json
import time
from threading import Lock

import httpx
from urllib.parse import urlencode
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, Response

from .. import naver, sessions as s

from ..deps import Session
from ..db import rpc
from ..schemas import Login, Password, Signup, EmailAction, Social, Exchange, Nickname

router = APIRouter(prefix="/api", tags=["인증"])


@router.get("/auth/session")
def status(request: Request, response: Response):
    if not s.cookie_key(request):
        return {"user": None}
    try:
        return {"user": s.session(request)["user"]}
    except HTTPException as exc:
        if exc.status_code != 401:
            raise
        s.clear_cookie(response)
        return {"user": None}


_settings_lock = Lock()
_google_until = 0.0
_google_enabled = False


@router.get("/auth/providers")
def providers():
    # Cache only the public login button setting, never account or role data.
    global _google_enabled, _google_until
    with _settings_lock:
        if time.monotonic() >= _google_until:
            enabled = s.upstream("GET", "/auth/v1/settings").get("external", {})
            _google_enabled = bool(enabled.get("google"))
            _google_until = time.monotonic() + 60
    return {"google": _google_enabled, naver.PROVIDER: naver.enabled()}


@router.get("/auth/nickname")
def available(nickname: Nickname):
    return rpc("name_free", {"candidate": nickname})


@router.post("/auth/signup")
def signup(payload: Signup, request: Request, response: Response):
    s.rate_limit(request, "mail", 8, 600)
    if not available(payload.nickname):
        raise HTTPException(409, "이미 사용 중인 닉네임입니다.")
    challenge = s.begin_flow(request, response, "signup")
    s.upstream(
        "POST",
        "/auth/v1/signup",
        {
            "email": payload.email,
            "password": payload.password.get_secret_value(),
            "data": {"nickname": payload.nickname},
            **challenge,
        },
        params={"redirect_to": s.ORIGIN + "/"},
    )
    return {"ok": True}


@router.post("/auth/mail")
def mail(payload: EmailAction, request: Request, response: Response):
    s.rate_limit(request, "mail", 8, 600)
    kind = "recover" if payload.reset else "resend"
    body = {"email": payload.email, **s.begin_flow(request, response, kind)}
    if not payload.reset:
        body["type"] = "signup"
    s.upstream("POST", "/auth/v1/" + kind, body, params={"redirect_to": s.ORIGIN + "/"})
    return {"ok": True}


@router.post("/auth/social")
def social(payload: Social, request: Request, response: Response):
    s.rate_limit(request, "oauth", 20, 300)
    if payload.provider == naver.PROVIDER:
        naver.require_enabled()
    args = s.begin_flow(
        request, response, "social", payload.keep, provider=payload.provider
    )
    args.update(provider=payload.provider, redirect_to=s.ORIGIN + "/")
    return {"url": s.BASE + "/auth/v1/authorize?" + urlencode(args)}


def social_identity(data, provider):
    user = s.upstream("GET", "/auth/v1/user", token=data["access"])
    if user.get("id") != data["user"]["id"]:
        raise HTTPException(403, "계정 정보를 확인할 수 없습니다.")
    identities = user.get("identities") or []
    identity = next((i for i in identities if i.get("provider") == provider), None)
    alternative = bool(user.get("email_confirmed_at")) and any(
        i.get("provider") == "email" for i in identities
    )
    return identity, alternative


def recent_login(data):
    if time.time() - data.get("started", 0) > 600:
        raise HTTPException(
            403, "계정 보호를 위해 다시 로그인한 후 10분 안에 시도해 주세요."
        )


def provider_for(request):
    # Both paths are fixed, never accept an arbitrary provider name or endpoint.
    return (
        naver.PROVIDER if request.scope["route"].path.endswith("/naver") else "google"
    )


@router.get("/auth/naver")
@router.get("/auth/google")
def social_status(request: Request, data: Session):
    identity, alternative = social_identity(data, provider_for(request))
    return {"connected": bool(identity), "can_unlink": bool(identity and alternative)}


@router.post("/auth/naver")
@router.post("/auth/google")
def connect_social(request: Request, response: Response, data: Session):
    recent_login(data)
    s.rate_limit(request, "oauth", 20, 300)
    provider = provider_for(request)
    if provider == naver.PROVIDER:
        naver.require_enabled()
    args = s.begin_flow(
        request,
        response,
        "link",
        data["keep"],
        owner=data["user"]["id"],
        provider=provider,
    )
    args.update(
        provider=provider, redirect_to=s.ORIGIN + "/", skip_http_redirect="true"
    )
    result = s.upstream(
        "GET", "/auth/v1/user/identities/authorize", token=data["access"], params=args
    )
    url = result.get("url", "")
    prefix = (
        naver.ISSUER + "/oauth2/authorize?"
        if provider == naver.PROVIDER
        else "https://accounts.google.com/"
    )
    if not isinstance(url, str) or not url.startswith(prefix):
        raise HTTPException(502, "소셜 로그인 인증 주소를 확인할 수 없습니다.")
    return {"url": url}


@router.delete("/auth/naver")
@router.delete("/auth/google")
def disconnect_social(request: Request, data: Session):
    recent_login(data)
    identity, alternative = social_identity(data, provider_for(request))
    if not identity or not alternative:
        raise HTTPException(
            409, "인증된 이메일 로그인 수단이 있어야 연결을 해제할 수 있습니다."
        )
    identity_id = str(UUID(identity["identity_id"]))
    s.upstream(
        "DELETE", "/auth/v1/user/identities/" + identity_id, token=data["access"]
    )
    return {"ok": True}


@router.get("/auth/google/photo")
def google_photo(request: Request, data: Session):
    s.rate_limit(request, "google-photo", 10, 300)
    identity, _ = social_identity(data, "google")
    info = (identity or {}).get("identity_data") or {}
    url = info.get("picture") or info.get("avatar_url") or ""
    # Only accept Google's own profile image host. Never forward auth headers.
    if not isinstance(url, str) or not url.startswith(
        "https://lh3.googleusercontent.com/"
    ):
        return Response(status_code=204)
    try:
        with s.client.stream("GET", url, follow_redirects=False, timeout=4) as r:
            mime = r.headers.get("content-type", "").split(";")[0]
            if r.status_code == 200 and mime in {
                "image/jpeg",
                "image/png",
                "image/webp",
            }:
                image = bytearray()
                for part in r.iter_bytes():
                    image.extend(part)
                    if len(image) > 1024 * 1024:
                        return Response(status_code=204)
                return Response(bytes(image), media_type=mime)
    except httpx.HTTPError:
        pass
    return Response(status_code=204)


@router.post("/auth/exchange")
def exchange(payload: Exchange, request: Request, response: Response):
    key = s.cookie_key(request, s.FLOW)
    raw = s.redis_db().getdel(key) if key else None
    if not raw:
        raise HTTPException(
            400, "링크가 만료됐습니다. 요청한 브라우저에서 새 링크를 열어 주세요."
        )
    flow = json.loads(raw)
    kind = flow["kind"]
    if kind == "link":
        current = s.session(request)
        if current["user"]["id"] != flow["owner"]:
            raise HTTPException(403, "연결을 시작한 계정으로 다시 로그인하세요.")
        login_method = current.get("login_method", "unknown")
    elif kind == "social":
        login_method = {"google": "google", naver.PROVIDER: "naver"}.get(
            flow.get("provider"), "unknown"
        )
    elif kind in ("signup", "resend"):
        login_method = "email_verification"
    elif kind == "recover":
        login_method = "password_recovery"
    else:
        login_method = "unknown"
    tokens = s.upstream(
        "POST",
        "/auth/v1/token",
        {"auth_code": payload.code, "code_verifier": flow["verifier"]},
        params={"grant_type": "pkce"},
    )
    if kind == "link" and tokens["user"]["id"] != flow["owner"]:
        raise HTTPException(403, "연결된 계정이 일치하지 않습니다.")
    if flow.get("provider") == naver.PROVIDER:
        identities = tokens["user"].get("identities") or []
        if not any(i.get("provider") == naver.PROVIDER for i in identities):
            raise HTTPException(403, "네이버 계정 연결을 확인하지 못했습니다.")
    if kind == "social":
        tokens["user"]["user_metadata"] = {}
    s.clear_cookie(response, s.FLOW)
    result = s.start(request, response, tokens, flow["keep"], login_method=login_method)
    return {**result, "recovery": kind == "recover"}


@router.post("/auth/login")
def login(payload: Login, request: Request, response: Response):
    counter = s.rate_limit(request, "login", 5, 300)
    tokens = s.upstream(
        "POST",
        "/auth/v1/token",
        {"email": payload.email, "password": payload.password.get_secret_value()},
        params={"grant_type": "password"},
    )
    return s.start(
        request,
        response,
        tokens,
        payload.keep,
        login_method="email",
        reset_counter=counter,
    )


@router.post("/auth/logout")
def logout(request: Request, response: Response, everyone: bool = False):
    try:
        data = s.session(request)
    except HTTPException as exc:
        if exc.status_code != 401 or everyone:
            raise
        s.clear_cookie(response)
    else:
        s.end(request, response, data, everyone)
    return {"ok": True}


@router.put("/auth/password")
def password(payload: Password, request: Request, response: Response, data: Session):
    s.upstream(
        "PUT",
        "/auth/v1/user",
        {"password": payload.password.get_secret_value()},
        data["access"],
    )
    s.end(request, response, data, everyone=True)
    return {"ok": True}


@router.delete("/auth/account")
def withdraw(request: Request, response: Response, data: Session):
    from .admin import owner_id, is_admin

    if is_admin(data) and data["user"]["id"] == owner_id():
        raise HTTPException(409, "최고 관리자 이관 후 탈퇴하세요.")
    from .me import profile
    from ..services import storage

    old = (profile(data) or {}).get("avatar", "")
    rpc("delete_self", {}, data["access"])
    storage.discard(old, data["user"]["id"])
    s.end(request, response, data, everyone=True, deleted=True)
    return {"ok": True}
