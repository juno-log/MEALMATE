"""Opaque browser cookies. Only the server holds Supabase credentials."""
import base64
import hashlib
import json
import os
import re
import secrets
import time
from urllib.parse import urlsplit

import httpx
from fastapi import HTTPException, Request, Response
from redis import Redis, RedisError
from redis.backoff import NoBackoff
from redis.retry import Retry

ORIGIN = os.getenv("APP_ORIGIN", "http://127.0.0.1:8000").rstrip("/")
SECURE = ORIGIN.startswith("https://")
if not SECURE and not re.fullmatch(r"http://(localhost|127\.0\.0\.1)(:\d+)?", ORIGIN):
    raise RuntimeError("외부 서비스에는 HTTPS APP_ORIGIN이 필요합니다.")
COOKIE = ("__Host-" if SECURE else "") + "meal_sid"
FLOW = COOKIE + "_flow"
IDLE = 1800
REMEMBER = 30 * 86400
FLOW_TTL = 3600
BASE = os.getenv("SUPABASE_URL", "").rstrip("/")
KEY = os.getenv("SUPABASE_PUBLISHABLE_KEY", "")
PREFIX = "meal:v2:" + hashlib.sha256(BASE.encode()).hexdigest()[:12] + ":"
client = httpx.Client(timeout=8, follow_redirects=False, trust_env=False)


def make_redis():
    url = os.getenv("REDIS_URL", "").strip()
    if not url:
        return None
    try:
        parsed = urlsplit(url)
        if parsed.scheme not in {"redis", "rediss"} or not parsed.hostname:
            return None
        if parsed.scheme == "redis" and parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
            if os.getenv("REDIS_PRIVATE_NETWORK") != "1":
                return None
        return Redis.from_url(url, socket_timeout=3, socket_connect_timeout=3,
                              retry=Retry(NoBackoff(), 0), decode_responses=True)
    except (ValueError, TypeError, RedisError):
        return None


store = make_redis()


def redis_db():
    if store is None:
        raise HTTPException(503, "세션 저장소를 사용할 수 없습니다. REDIS_URL 설정을 확인하세요.")
    return store


def upstream(method, path, body=None, token=None, params=None, prefer=None):
    if not BASE.startswith("https://") or not KEY.startswith("sb_publishable_"):
        raise HTTPException(503, "Supabase 설정을 확인하세요.")
    headers = {"apikey": KEY}
    if token:
        headers["Authorization"] = "Bearer " + token
    if prefer:
        headers["Prefer"] = prefer
    try:
        r = client.request(method, BASE + path, headers=headers, json=body, params=params)
        data = r.json() if r.content else None
    except (httpx.HTTPError, ValueError):
        raise HTTPException(502, "인증 또는 데이터 서버에 연결할 수 없습니다.") from None
    if r.is_success:
        return data
    info = data if isinstance(data, dict) else {}
    code = info.get("error_code") or info.get("code")
    if code in {"user_already_exists", "email_exists"} and path.endswith("/signup"):
        return {}
    if r.status_code == 429:
        raise HTTPException(429, "요청이 많습니다. 잠시 후 다시 시도하세요.")
    if "recent_login_required" in str(info.get("message", "")):
        raise HTTPException(403, "다시 로그인하고 10분 이내에 탈퇴해 주세요.")
    messages = {
        "invalid_credentials": "이메일 또는 비밀번호가 맞지 않습니다.",
        "email_not_confirmed": "이메일 인증 링크를 먼저 열어 주세요.",
        "email_address_not_authorized": "메일 발송이 허용되지 않은 주소입니다. SMTP 설정을 확인하세요.",
        "manual_linking_disabled": "Supabase에서 수동 계정 연결을 활성화해 주세요.",
        "identity_already_exists": "이미 다른 계정에 연결된 로그인 수단입니다.",
        "single_identity_not_deletable": "마지막 로그인 수단은 해제할 수 없습니다.",
        "weak_password": "더 강한 비밀번호를 입력하세요.",
        "same_password": "기존 비밀번호와 다른 값을 입력하세요.",
        "23505": "이미 사용 중인 닉네임입니다.",
        "42501": "권한이 없습니다.",
    }
    status = r.status_code if r.status_code in (400, 401, 403, 404, 409, 422) else 502
    raise HTTPException(status, messages.get(code, "인증 또는 데이터 요청에 실패했습니다."))


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def cookie_key(request, name=COOKIE):
    raw = request.cookies.get(name, "")
    if re.fullmatch(r"[A-Za-z0-9_-]{43}", raw):
        return PREFIX + name + ":" + digest(raw)
    return None


ACTIVE = PREFIX + "active:"


def queue_tracking(pipe, ref, uid, expires):
    now = int(time.time())
    for key in (ACTIVE, ACTIVE + uid):
        pipe.zremrangebyscore(key, "-inf", now)
        pipe.zadd(key, {ref: expires})
        pipe.expire(key, REMEMBER + 3600)


def track(ref, uid, expires):
    with redis_db().pipeline(transaction=False) as pipe:
        queue_tracking(pipe, ref, uid, expires)
        pipe.execute()


def forget(uid, ref=None):
    db = redis_db()
    if ref:
        db.zrem(ACTIVE, ref)
        if uid:
            db.zrem(ACTIVE + uid, ref)
        return
    refs = db.zrange(ACTIVE + uid, 0, -1)
    if refs:
        db.zrem(ACTIVE, *refs)
        db.zrem(ACTIVE + uid, *refs)


def active_count():
    return redis_db().zcount(ACTIVE, f"({int(time.time())}", "+inf")


def issue(request, response, name, data, ttl, persistent):
    db = redis_db()
    old = cookie_key(request, name)
    raw = secrets.token_urlsafe(32)
    key = PREFIX + name + ":" + digest(raw)
    with db.pipeline(transaction=False) as pipe:
        pipe.set(key, json.dumps(data), ex=ttl)
        if old:
            pipe.delete(old)
            if name == COOKIE:
                pipe.zrem(ACTIVE, digest(old))
        if name == COOKIE:
            queue_tracking(pipe, digest(key), data["user"]["id"], int(time.time())+ttl)
        pipe.execute()
    response.set_cookie(name, raw, httponly=True, secure=SECURE, samesite="lax",
                        path="/", max_age=ttl if persistent else None)


def clear_cookie(response, name=COOKIE):
    response.delete_cookie(name, path="/", httponly=True, secure=SECURE, samesite="lax")


def begin_flow(request, response, kind, keep=False, *, owner=None, provider=None):
    verifier = secrets.token_urlsafe(48)
    issue(request, response, FLOW, dict(verifier=verifier, kind=kind, keep=keep, owner=owner, provider=provider), FLOW_TTL, True)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    return {"code_challenge": challenge, "code_challenge_method": "s256"}


def rate_limit(request, purpose, maximum, seconds):
    db = redis_db()
    key = PREFIX + "rate:" + purpose + ":" + digest(request.client.host if request.client else "unknown")
    with db.pipeline(transaction=False) as pipe:
        count, ttl = pipe.incr(key).ttl(key).execute()
    if count == 1 or ttl < 0:
        db.expire(key, seconds)
    if count > maximum:
        raise HTTPException(429, "요청 횟수를 초과했습니다. 잠시 후 다시 시도하세요.")
    return key


def token_data(data):
    if not data or not data.get("access_token") or not data.get("refresh_token"):
        raise HTTPException(401, "로그인 세션을 발급받지 못했습니다.")
    return dict(access=data["access_token"], refresh=data["refresh_token"],
                expires=int(time.time()) + int(data.get("expires_in", 3600)))


def generation(uid):
    return PREFIX + "user:" + uid


def start(request, response, data, keep, *, login_method, reset_counter=None):
    db = redis_db()
    tokens = token_data(data)
    u = data["user"]
    user = {"id": u["id"], "email": u.get("email"),
            "user_metadata": {"nickname": (u.get("user_metadata") or {}).get("nickname")}}
    if any(i.get("provider") == "google" for i in u.get("identities") or []):
        user["google"] = True
    if any(i.get("provider") == "custom:naver" for i in u.get("identities") or []):
        user["naver"] = True
    key = generation(user["id"])
    with db.pipeline(transaction=False) as pipe:
        pipe.set(key, secrets.token_hex(16), nx=True, ex=REMEMBER + 3600)
        pipe.expire(key, REMEMBER + 3600)
        pipe.get(key)
        if reset_counter:
            pipe.delete(reset_counter)
        version = pipe.execute()[2]
    if not version:
        raise HTTPException(503, "세션을 생성할 수 없습니다.")
    ttl = REMEMBER if keep else IDLE
    data = dict(**tokens, user=user, login_method=login_method, version=version, keep=keep,
                started=int(time.time()), deadline=int(time.time()) + REMEMBER)
    issue(request, response, COOKIE, data, ttl, keep)
    return {"user": user}


def session(request: Request):
    key = cookie_key(request)
    denied = HTTPException(401, "세션이 만료되었습니다. 로그인해 주세요.")
    if not key:
        raise denied
    db = redis_db()
    raw = db.get(key)
    if not raw:
        raise denied
    data = json.loads(raw)
    now = int(time.time())
    remaining = data["deadline"] - now
    ttl = remaining if data["keep"] else min(IDLE, remaining)
    if remaining <= 0:
        db.delete(key)
        raise denied
    refresh = data["expires"] <= now + 90
    uid = data["user"]["id"]
    with db.pipeline(transaction=False) as pipe:
        pipe.get(generation(uid))
        if not refresh:
            if not data["keep"]:
                pipe.expire(key, ttl)
            queue_tracking(pipe, digest(key), uid, now+ttl)
        results = pipe.execute()
    if data["version"] != results[0] or (not refresh and not data["keep"] and not results[1]):
        db.delete(key)
        forget(uid,digest(key))
        raise denied
    if refresh:
        # Only one worker exchanges a rotating refresh token at a time.
        lock = key + ":refresh"
        if not db.set(lock, "1", ex=25, nx=True):
            for _ in range(30):
                time.sleep(.1)
                if not db.exists(lock):
                    return session(request)
            raise HTTPException(503, "로그인 갱신 중입니다. 잠시 후 다시 시도하세요.")
        try:
            latest = db.get(key)
            if not latest:
                raise denied
            data = json.loads(latest)
            if data["expires"] <= int(time.time()) + 90:
                try:
                    fresh = upstream("POST", "/auth/v1/token", {"refresh_token": data["refresh"]},
                                     params={"grant_type": "refresh_token"})
                except HTTPException as exc:
                    if exc.status_code in (400, 401, 403):
                        db.delete(key)
                        raise denied
                    raise
                if fresh["user"]["id"] != data["user"]["id"]:
                    db.delete(key)
                    raise denied
                # A revoke or account suspension can race a slow token refresh.
                if data["version"] != db.get(generation(data["user"]["id"])):
                    db.delete(key)
                    raise denied
                ttl = min(ttl, data["deadline"] - int(time.time()))
                if ttl <= 0:
                    db.delete(key)
                    raise denied
                data.update(token_data(fresh))
                if not db.set(key, json.dumps(data), xx=True, ex=ttl):
                    raise denied
        finally:
            db.delete(lock)
        track(digest(key),uid,now+ttl)
    return data


def end(request, response, data, everyone=False, deleted=False):
    db = redis_db()
    if everyone:
        db.delete(generation(data["user"]["id"]))
    forget(data["user"]["id"],None if everyone else digest(cookie_key(request)))
    db.delete(cookie_key(request))
    clear_cookie(response)
    if not deleted:
        try:
            upstream("POST", "/auth/v1/logout", token=data["access"],
                     params={"scope": "global" if everyone else "local"})
        except HTTPException:
            # Local access is revoked even when Supabase is unreachable.
            pass


def preferences(data):
    """Read only the signed-in user's taste fields under their own RLS token."""
    try:
        rows = upstream('GET', '/rest/v1/meal_profiles', token=data['access'],
                        params={'id': 'eq.'+data['user']['id'], 'select': 'likes,dislikes'})
        return rows[0] if rows else {}
    except HTTPException:
        return {}
