"""Server-side administration. No generic proxy and no service credentials in responses."""

import os
import logging
from redis.exceptions import RedisError, WatchError
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Literal
from uuid import UUID

import httpx
from fastapi import Response, APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse, HTMLResponse

from .. import sessions as s
from .. import operations as ops
from ..services import storage
from .. import google_maps_client

reads = ThreadPoolExecutor(max_workers=8, thread_name_prefix="admin-read")
router = APIRouter(tags=["운영"])
SECRET = os.getenv("SUPABASE_SECRET_KEY", "").strip()

AUTH = "/auth/v1/admin/users"
TABLE = "/rest/v1/"
from ..deps import Session, Staff, get_staff as actor
from ..schemas import Transfer, Command, Dish

ROLES = {"USER": 0, "MANAGER": 1, "ADMIN": 2, "SUPER_ADMIN": 3}
from .. import ranking

PAGES = {"ranking", "users", "reviews", "menus", "system", "logs"}


def service(method, path, params=None, body=None, prefer=None):
    if not SECRET.startswith("sb_secret_") or not s.BASE.startswith("https://"):
        raise HTTPException(503, "서버의 관리자 키 설정을 확인하세요.")
    headers = {"apikey": SECRET}
    if prefer:
        headers["Prefer"] = prefer
    try:
        res = s.client.request(
            method, s.BASE + path, params=params, json=body, headers=headers
        )
        if not res.is_success:
            if res.status_code == 404:
                raise HTTPException(404, "조회 대상을 찾을 수 없습니다.")
            raise HTTPException(
                502, "관리 서버 요청에 실패했습니다. 연결 및 권한을 확인하세요."
            )
        return res.json() if res.content else None
    except (httpx.HTTPError, ValueError):
        raise HTTPException(502, "관리 서버에 연결할 수 없습니다.") from None


def get_user(uid):
    row = service("GET", AUTH + "/" + str(UUID(uid)))
    if row.get("id") != uid:
        raise HTTPException(403, "계정이 일치하지 않습니다.")
    return row


def users():
    page = 1
    while True:
        rows = service("GET", AUTH, {"page": page, "per_page": 100})["users"]
        yield from rows
        if len(rows) < 100:
            return
        page += 1


def read_table(name, params):
    offset = 0
    while True:
        rows = service("GET", TABLE + name, {**params, "limit": 200, "offset": offset})
        yield from rows
        if len(rows) < 200:
            return
        offset += len(rows)


def banned(row):
    until = row.get("banned_until")
    return bool(
        until
        and datetime.fromisoformat(until.replace("Z", "+00:00")).timestamp()
        > datetime.now().timestamp()
    )


def owner_id():
    value = service("POST", TABLE + "rpc/meal_ownership", body={})
    if not isinstance(value, str) or not value:
        raise HTTPException(503, "최고 관리자 설정을 확인하세요.")
    return value


def role_for(row, admin, owner=None):
    if banned(row) or not row.get("email_confirmed_at"):
        return "USER"
    if admin:
        return "SUPER_ADMIN" if row["id"] == (owner or owner_id()) else "ADMIN"
    return (
        "MANAGER"
        if (row.get("app_metadata") or {}).get("meal_manager") is True
        else "USER"
    )


def is_admin(data):
    return s.upstream("POST", TABLE + "rpc/meal_is_admin", {}, data["access"]) is True


def role(data, *, distinguish_owner=True):
    membership = reads.submit(is_admin, data)
    row = s.upstream("GET", "/auth/v1/user", token=data["access"])
    if row.get("id") != data["user"]["id"]:
        return "USER"
    staff = membership.result()
    if (
        staff
        and not distinguish_owner
        and not banned(row)
        and row.get("email_confirmed_at")
    ):
        return "ADMIN"
    return role_for(row, staff)


def require(who, level="ADMIN"):
    if ROLES[who["role"]] < ROLES[level]:
        raise HTTPException(403, "이 작업을 수행할 권한이 없습니다.")


@router.get("/admin", include_in_schema=False)
@router.get("/admin/{page}", include_in_schema=False)
def admin_page(request: Request, page: str = ""):
    if page and page not in PAGES:
        raise HTTPException(404)
    try:
        who = actor(s.session(request))
        if page in ("users", "logs", "system", "ranking"):
            require(who)
    except HTTPException as exc:
        if exc.status_code == 401:
            return RedirectResponse(s.FRONTEND + "/?view=account", status_code=303)
        if exc.status_code == 403:
            return HTMLResponse(
                '<html lang="ko"><meta charset="utf-8"><title>접근 제한</title><h1>관리 권한이 필요합니다.</h1><a href="/">홈으로 돌아가기</a></html>',
                403,
            )
        raise
    return RedirectResponse(
        s.FRONTEND + "/?view=admin&section=" + page, status_code=303
    )


@router.get("/api/admin/me")
def whoami(who: Staff):
    return who


def nicknames():
    return {
        r["id"]: r["nickname"]
        for r in read_table("meal_profiles", {"select": "id,nickname", "order": "id"})
    }


def members():
    owner_request = reads.submit(owner_id)
    names_request = reads.submit(nicknames)
    staff_request = reads.submit(
        lambda: {
            r["user_id"]
            for r in read_table(
                "meal_admins", {"select": "user_id", "order": "user_id"}
            )
        }
    )
    accounts = list(users())
    owner, names, staff = (
        owner_request.result(),
        names_request.result(),
        staff_request.result(),
    )
    return [
        dict(
            id=u["id"],
            email=u.get("email", ""),
            nickname=names.get(u["id"], ""),
            verified=bool(u.get("email_confirmed_at")),
            role=role_for(u, u["id"] in staff, owner),
            blocked=banned(u),
            created=u["created_at"],
            last=u.get("last_sign_in_at"),
        )
        for u in accounts
    ]


def public_reviews(columns="id,owner_id,place,rating,body,created_at"):
    return list(
        read_table(
            "meal_reviews",
            {"select": columns, "published": "eq.true", "order": "created_at.desc,id"},
        )
    )


@router.get("/api/admin/summary")
def summary(who: Staff):
    accounts_request = (
        reads.submit(lambda: list(users())) if who["role"] != "MANAGER" else None
    )
    totals = reads.submit(ops.totals)
    flags = reads.submit(ops.flags)
    menus = reads.submit(ops.catalog, "menus")
    rows = public_reviews("id")
    result, reported = totals.result(), flags.result()
    result.update(
        reviews=len(rows),
        reports=sum(r["id"] in reported for r in rows),
        menus=sum(m["active"] for m in menus.result()),
    )
    if accounts_request is not None:
        accounts = accounts_request.result()
        result.update(
            maps=google_maps_client.usage(),
            users=len(accounts),
            joined=sum(
                datetime.fromisoformat(u["created_at"].replace("Z", "+00:00"))
                .astimezone(ops.KST)
                .date()
                == ops.today()
                for u in accounts
            ),
        )
    return result


@router.get("/api/admin/users")
def user_list(who: Staff):
    require(who)
    return members()


@router.post("/api/admin/users/{uid}/transfer")
def transfer(
    uid: UUID,
    cmd: Transfer,
    who: Staff,
    data: Session,
    request: Request,
    response: Response,
):
    require(who, "SUPER_ADMIN")
    from .auth import recent_login

    recent_login(data)
    actor_id, target = who["id"], str(uid)
    if target == actor_id:
        raise HTTPException(409, "본인에게 위임할 수 없습니다.")
    s.rate_limit(request, "transfer", 5, 600)
    row = get_user(target)
    email = cmd.email.strip().lower()
    staff = service(
        "GET", TABLE + "meal_admins", {"select": "user_id", "user_id": "eq." + target}
    )
    if (
        not staff
        or banned(row)
        or not row.get("email_confirmed_at")
        or (row.get("email") or "").lower() != email
    ):
        raise HTTPException(409, "대상 관리자의 이메일과 인증 상태를 확인하세요.")
    db = s.redis_db()
    keys = [s.generation(actor_id), s.generation(target)]
    # Revoke before granting access, even if the database response is lost.
    with db.pipeline() as pipe:
        try:
            pipe.watch(keys[0])
            if pipe.get(keys[0]) != data["version"]:
                raise HTTPException(401, "다시 로그인하세요.")
            pipe.multi()
            pipe.delete(*keys)
            pipe.execute()
        except WatchError:
            raise HTTPException(
                409, "세션이 변경되었습니다. 다시 로그인하세요."
            ) from None
    response.delete_cookie(s.COOKIE, path="/")
    try:
        result = service(
            "POST",
            TABLE + "rpc/meal_ownership",
            body={"expected": actor_id, "successor": target, "confirmed_email": email},
        )
    except HTTPException:
        raise HTTPException(
            503,
            "위임 결과를 확인하지 못했습니다. 다시 로그인해 작업 기록을 확인하세요.",
        ) from None
    if result != target:
        raise HTTPException(
            409,
            "위임되지 않았습니다. 다시 로그인해 대상의 인증 상태와 권한을 확인하세요.",
        )
    try:
        db.delete(*keys)
        for key in (actor_id, target):
            s.forget(key)
    except RedisError:
        logging.getLogger(__name__).warning("위임 후 세션 목록 정리 실패")
    return {"ok": True}


@router.post("/api/admin/users/{uid}")
def manage(uid: UUID, cmd: Command, who: Staff):
    require(who)
    target = str(uid)
    if target in (who["id"], owner_id()):
        raise HTTPException(403, "본인 또는 최고 관리자 계정은 변경할 수 없습니다.")
    row = get_user(target)
    is_staff = bool(
        service(
            "GET",
            TABLE + "meal_admins",
            {"select": "user_id", "user_id": "eq." + target},
        )
    )
    if (
        is_staff
        or (row.get("app_metadata") or {}).get("meal_manager")
        or cmd.action in ROLES
    ):
        require(who, "SUPER_ADMIN")
    if cmd.action in ROLES:
        if not row.get("email_confirmed_at") or banned(row):
            raise HTTPException(
                409, "인증을 완료한 정상 회원만 권한을 변경할 수 있습니다."
            )
        if cmd.action == "ADMIN":
            if not is_staff:
                service("POST", TABLE + "meal_admins", body={"user_id": target})
        else:
            service(
                "PUT",
                AUTH + "/" + target,
                body={"app_metadata": {"meal_manager": cmd.action == "MANAGER"}},
            )
            if is_staff:
                service("DELETE", TABLE + "meal_admins", {"user_id": "eq." + target})
    elif cmd.action in ("suspend", "restore"):
        if cmd.action == "suspend" and (
            is_staff or (row.get("app_metadata") or {}).get("meal_manager")
        ):
            raise HTTPException(409, "운영 권한을 일반 회원으로 변경한 뒤 정지하세요.")
        service(
            "PUT",
            AUTH + "/" + target,
            body={"ban_duration": "720h" if cmd.action == "suspend" else "none"},
        )
    labels = {
        "logout": "강제 로그아웃",
        "suspend": "30일 정지",
        "restore": "정지 해제",
        "USER": "일반 회원으로 변경",
        "MANAGER": "운영자 지정",
        "ADMIN": "관리자 지정",
    }
    s.redis_db().delete(s.generation(target))
    s.forget(target)
    ops.audit(who["id"], labels[cmd.action], target)
    return {"ok": True}


@router.get("/api/admin/reviews")
def review_list(who: Staff):
    names_request = reads.submit(nicknames)
    flags_request = reads.submit(ops.flags)
    reviews = public_reviews()
    names, flags = names_request.result(), flags_request.result()
    result = []
    for r in reviews:
        r["nickname"] = names.get(r.pop("owner_id"), "미등록")
        r["reports"] = flags.get(r["id"], "")
        result.append(r)
    return result


@router.post("/api/reviews/{rid}/report")
def report(
    request: Request,
    rid: UUID,
    reason: Literal["광고", "욕설", "허위 정보", "기타"],
    data: Session,
):
    s.rate_limit(request, "report", 20, 300)
    found = service(
        "GET",
        TABLE + "meal_reviews",
        {"select": "owner_id", "published": "eq.true", "id": "eq." + str(rid)},
    )
    if not found or found[0]["owner_id"] == data["user"]["id"]:
        raise HTTPException(400, "다른 회원의 공개 리뷰만 신고할 수 있습니다.")
    ops.report(str(rid), data["user"]["id"], reason)
    return {"ok": True}


@router.post("/api/admin/reviews/{rid}/{action}")
def moderate(rid: UUID, action: Literal["hide", "delete", "resolve"], who: Staff):
    rid = str(rid)
    if action != "resolve":
        result = service(
            "PATCH" if action == "hide" else "DELETE",
            TABLE + "meal_reviews",
            {"select": "id", "id": "eq." + rid, "published": "eq.true"},
            {"published": False} if action == "hide" else None,
            "return=representation",
        )
        if not result:
            raise HTTPException(404, "공개 리뷰를 찾을 수 없습니다.")
    ops.resolve(rid)
    ops.audit(
        who["id"],
        {
            "hide": "리뷰 비공개 전환",
            "delete": "공개 리뷰 삭제",
            "resolve": "신고 처리",
        }[action],
        rid,
    )
    return {"ok": True}


@router.get("/api/admin/catalog/menus")
def catalog(who: Staff):
    return ops.catalog("menus")


@router.put("/api/admin/catalog/menus")
def save(item: Dish, who: Staff, item_id: int | None = None):
    return persist_menu(who, item_id, item)


def persist_menu(who, item_id, item, raw=None):
    old = ""
    if item_id is not None:
        rows = ops.rpc("catalog", kind="menus")
        old = next((row.get("image", "") for row in rows if row["id"] == item_id), "")

    def save(ref):
        body = dict(item.model_dump(), image=ref) if item else None
        return ops.change(who["id"], "menus", item_id, body)

    return storage.replace(old, item.image if item else "", raw, save)


@router.delete("/api/admin/catalog/menus/{item_id}")
def remove(item_id: int, who: Staff):
    return persist_menu(who, item_id, None)


@router.get("/api/admin/logs")
def logs(who: Staff):
    require(who)
    return ops.history()


@router.get("/api/admin/system")
def system(who: Staff):
    require(who)
    from ..services import chat
    from .. import ai_providers as ai

    local = reads.submit(ai.local_ready)
    failures = reads.submit(ops.failures)
    totals = reads.submit(ops.totals)
    try:
        service("GET", TABLE + "meal_admins", {"select": "user_id", "limit": 1})
        available = True
    except HTTPException:
        available = False
    status = dict(
        enabled=chat.ENABLED,
        gemini=ai.cloud_ready(),
        ollama=local.result(),
        guest=chat.number("GUEST_DAILY_LIMIT", 3),
        member=chat.number("MEMBER_DAILY_LIMIT", 20),
    )
    return dict(
        redis=bool(s.redis_db().ping()),
        supabase=available,
        maps=google_maps_client.usage(),
        failures=failures.result(),
        ai=status,
        **totals.result(),
    )


@router.get("/api/admin/ranking")
def ranking_settings(who: Staff):
    require(who)
    feedback = []
    for pid, group in ranking.review_stats().items():
        for dish, votes in group["menus"].items():
            feedback.append(dict(pid=pid, dish=dish, **votes))
    return dict(settings=ranking.settings(), feedback=feedback)


@router.put("/api/admin/ranking")
def update_ranking(settings: ranking.Settings, who: Staff):
    require(who)
    ranking.save(settings, who["id"])
    return {"ok": True}
