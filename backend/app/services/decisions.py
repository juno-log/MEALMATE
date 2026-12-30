"""Authorize a single restaurant decision per search. Never store Google display data."""

import json
import secrets
import re
from datetime import datetime
from fastapi import HTTPException
from .. import sessions as s, operations as ops

GUEST = s.COOKIE + "_chat"


def owner(request, user, response=None):
    if user:
        return "member:" + s.digest(user["user"]["id"])
    token = request.cookies.get(GUEST, "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{32}", token):
        if response is None:
            raise HTTPException(403, "검색한 세션에서 다시 시도해 주세요.")
        token = secrets.token_urlsafe(24)
        response.set_cookie(
            GUEST, token, httponly=True, secure=s.SECURE, samesite="lax", max_age=1800
        )
    return "guest:" + s.digest(token)


def offer(rows, dish, request, response, user):
    sid = secrets.token_urlsafe(24)
    data = dict(
        owner=owner(request, user, response),
        dish=dish,
        places=[r["review_key"] for r in rows],
        day=ops.today().isoformat(),
    )
    s.redis_db().set(s.PREFIX + "offer:" + sid, json.dumps(data), ex=1800)
    return sid


def save(q, request, user):
    db = s.redis_db()
    raw = db.get(s.PREFIX + "offer:" + q.search_id)
    if not raw:
        raise HTTPException(410, "검색이 만료됐어요. 다시 검색해 주세요.")
    data = json.loads(raw)
    if data["owner"] != owner(request, user) or q.place not in data["places"]:
        raise HTTPException(403, "현재 검색 결과에서 선택해 주세요.")
    key = s.PREFIX + "decision:" + q.search_id
    record = dict(
        owner=data["owner"],
        dish=data["dish"],
        place=q.place,
        selected_at=datetime.now(ops.KST).isoformat(),
    )
    if db.set(key, json.dumps(record, ensure_ascii=False), nx=True, ex=30 * 86400):
        ops.telemetry("count", day=data["day"], event="place_selected", amount=1)
    elif json.loads(db.get(key) or "{}").get("place") != q.place:
        raise HTTPException(409, "이미 다른 식당으로 결정했어요. 다시 검색해 주세요.")
    return {"saved": True}
