"""Per-session chat, daily AI limits and a deterministic offline path."""

import json
import os
import re
import secrets
from datetime import datetime, timedelta

import httpx
from fastapi import Request, Response, HTTPException
from redis import RedisError

from .. import ai_providers as providers, operations as ops, sessions as s
from ..schemas import Choice, Chat
from ..menu import MENU, KEYWORDS, recommend

PREFIX = s.PREFIX + "chat:"
GUEST = s.COOKIE + "_chat"
PRIVATE = re.compile(
    r"@|https?://|\d[\d -]{6,}|(?:AIza|sk-|sb_secret_)|비밀번호|연락처|전화번호|집주소",
    re.I,
)


def number(name, default):
    try:
        return max(0, int(os.getenv("AI_" + name, str(default))))
    except ValueError:
        return default


TTL = max(60, number("CHAT_TTL", 1800))
CACHE = number("CACHE_TTL", 3600)
ENABLED = os.getenv("AI_ENABLED", "true").lower() == "true"
FALLBACK = os.getenv("AI_FALLBACK_ENABLED", "true").lower() == "true"
PRIMARY = os.getenv("AI_PROVIDER", "gemini")


def identity(request, response):
    if s.cookie_key(request):
        data = s.session(request)
        uid = data["user"]["id"]
        return (
            s.digest(s.cookie_key(request)),
            s.digest(uid),
            s.preferences(data),
            number("MEMBER_DAILY_LIMIT", 20),
        )
    token = request.cookies.get(GUEST, "")
    if not re.fullmatch("[a-zA-Z0-9_-]{32}", token):
        token = secrets.token_urlsafe(24)
    response.set_cookie(
        GUEST,
        token,
        httponly=True,
        samesite="lax",
        secure=s.SECURE,
        path="/",
        max_age=TTL,
    )
    return (
        s.digest(token),
        s.digest(request.client.host if request.client else "guest"),
        {},
        number("GUEST_DAILY_LIMIT", 3),
    )


ORDINAL = re.compile(r"(첫\s*번?째|두\s*번?째|세\s*번?째|[123]\s*번|그거|그건)")
REJECT = re.compile(r"빼|싫|말고|먹었|제외|안\s*먹|별로")


def referenced_menus(message, previous):
    for match in ORDINAL.finditer(message):
        index = {"두": 1, "2": 1, "세": 2, "3": 2}.get(match[0][0], 0)
        if index < len(previous):
            yield previous[index]


def prepare(q, history, profile):
    dishes = [r for r in ops.catalog("menus") if r["active"]]
    messages = [h["text"] for h in history] + [q.message]
    latest = q.message.replace(" ", "")
    text = " ".join(messages)
    category = q.category
    style = q.style
    excluded = set()
    for index, msg in enumerate(messages):
        if index:
            refs = list(referenced_menus(msg, history[index - 1]["names"]))
            if REJECT.search(msg):
                excluded.update(refs)
            elif refs and index == len(history):
                latest = refs[0]
                excluded.discard(latest)
        for token in [
            *MENU,
            "가볍게",
            "든든하게",
            *KEYWORDS,
            *[d["name"] for d in dishes],
        ]:
            if token not in msg:
                continue
            if re.search(
                re.escape(token)
                + r"(?:은|는|을|를|이|가|도)?\s*(?:말고|빼|싫|제외|안 먹|먹었)",
                msg,
            ):
                excluded.add(token)
                if token == category:
                    category = "전체"
                if token == style:
                    style = "자동"
            else:
                excluded.discard(token)
                if token in MENU:
                    category = token
                if token in ("가볍게", "든든하게"):
                    style = token
        if re.search("맵지 않|안 매운|매운.*(?:싫|말고|빼)|못 먹는 매운", msg):
            excluded.add("매콤")
        if re.search(r"매운 걸로|매콤하게|매운 것도 괜찮", msg):
            excluded.discard("매콤")
        if re.search(r"종류 상관없|아무 종류|전체 메뉴", msg):
            category = "전체"
        if re.search(r"스타일 상관없|양은 상관없", msg):
            style = "자동"

    def match(item, raw):
        return any(
            t in item["name"] or t in [item["category"], *item["tags"]]
            for t in re.split(r"[,\s/]+", raw or "")
            if t
        )

    allowed = [
        d
        for d in dishes
        if category in ("전체", d["category"])
        and style in ("자동", d["style"])
        and not excluded.intersection(
            [d["name"], d["category"], d["style"], *d["tags"]]
        )
        and not match(d, profile.get("dislikes"))
    ]
    if not allowed:
        raise HTTPException(
            422,
            "조건에 맞는 메뉴가 없어요. 새 대화에서 음식 종류나 취향을 바꿔 보세요.",
        )
    recent = [name for h in history for name in h["names"]]

    def score(d):
        return (
            d["name"] in recent[-3:],
            d["name"] in recent,
            -(
                5 * (d["name"] in q.message)
                + 2 * sum(any(w in text for w in KEYWORDS[t]) for t in d["tags"])
                + match(d, profile.get("likes"))
            ),
        )

    # Explicit requests can bring an earlier suggestion back.
    named = [d for d in allowed if d["name"] in latest]
    # Keep the existing category rotation for ties and offline recommendations.
    ranked = recommend(Choice(), allowed)
    tie = {d["name"]: i for i, d in enumerate(ranked)}
    allowed.sort(key=lambda d: (score(d), tie.get(d["name"], len(ranked))))
    if named:
        return named + [d for d in allowed if d not in named], category, style
    unseen = [d for d in allowed if d["name"] not in recent]
    if unseen and (len(unseen) >= 3 or q.action == "again"):
        allowed = unseen
    elif len(allowed) > 3 and len(history):
        fresh = [d for d in allowed if d["name"] not in recent[-3:]]
        if len(fresh) >= 3:
            allowed = fresh
    return allowed, category, style


def pack(items, source, reason="", note="", cached=False):
    keys = ("name", "style", "tags", "category", "image")
    return {
        "dishes": [
            {k: r[k] for k in keys if r.get(k) or k == "tags"} for r in items[:3]
        ],
        "source": source,
        "reason": reason,
        "note": note,
        "cached": cached,
    }


def choose(db, session, quota, limit, pool, dialog, local):
    basic = pack(pool, "rules")
    if len(pool) == 1:
        return basic
    if not ENABLED or PRIMARY not in ("gemini", "ollama"):
        return basic
    sources = []
    if not local and PRIMARY == "gemini" and providers.cloud_ready():
        sources.append("gemini")
    if local or PRIMARY == "ollama" or FALLBACK:
        sources.append("ollama")
    if not sources:
        return basic
    digest = s.digest(
        json.dumps([session, dialog, [r["id"] for r in pool], ops.revision(), sources])
    )
    key = PREFIX + "cache:" + digest
    cached = db.get(key) if CACHE else None

    def result(source, answer, hit=False):
        ids = answer["ids"]
        order = ids + [i for i in range(len(pool)) if i not in ids]
        return pack([pool[i] for i in order[:3]], source, answer["reason"], cached=hit)

    if cached:
        try:
            source, answer = json.loads(cached)
            checked = providers.Answer.model_validate(answer)
            if (
                source in sources
                and len(set(checked.ids)) == len(checked.ids)
                and all(0 <= i < len(pool) for i in checked.ids)
            ):
                ops.count("chat_cache")
                return result(source, answer, hit=True)
        except (ValueError, TypeError):
            pass
    now = datetime.now(ops.KST)
    midnight = (now + timedelta(days=1)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    counter = PREFIX + "limit:" + quota + ":" + now.date().isoformat()
    pipe = db.pipeline(transaction=True)
    used = (
        pipe.incr(counter)
        .expire(counter, int((midnight - now).total_seconds()) + 1)
        .execute()[0]
    )
    if used > limit:
        return dict(basic, note="오늘의 AI 이용 한도에 도달해 기본 추천으로 안내해요.")
    for source in sources:
        pause = PREFIX + "pause:" + source
        if db.exists(pause):
            continue
        try:
            ops.count(source + "_calls")
            answer = providers.select(source, dialog, pool)
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
            ops.count(source + "_errors")
            if isinstance(exc, httpx.HTTPStatusError) or isinstance(
                exc, httpx.ConnectError
            ):
                db.setex(
                    pause,
                    60
                    if getattr(getattr(exc, "response", None), "status_code", 0) == 429
                    else 15,
                    "1",
                )
            continue
        if CACHE:
            db.setex(key, CACHE, json.dumps([source, answer]))
        ops.count(source + "_success")
        return result(source, answer)
    # Keep a short expiry even if a concurrent Redis eviction removed the counter.
    db.pipeline(transaction=True).decr(counter).expire(
        counter, int((midnight - now).total_seconds()) + 1
    ).execute()
    return dict(basic, note="지금은 AI 연결이 어려워 기본 추천으로 안내해요.")


def chat(q: Chat, request: Request, response: Response):
    ops.count("recommend")
    q.message = q.message.strip()
    if PRIVATE.search(q.message):
        raise HTTPException(422, "연락처나 개인 정보 없이 음식 취향만 입력해 주세요.")
    try:
        db = s.redis_db()
        s.rate_limit(request, "meal-chat", 30, 60)
        session, quota, profile, limit = identity(request, response)
        key = PREFIX + "history:" + session
        if q.action == "start":
            db.delete(key)
            history = []
        else:
            history = json.loads(db.get(key) or "[]")
        if q.action == "again":
            q.message = ""
        pool, category, style = prepare(q, history, profile)
        pool = pool[:36]
        local = q.local_only or any(h["local"] for h in history)
        dialog = [{"요청": h["text"], "추천": h["names"]} for h in history]
        dialog.append(
            {
                "현재 요청": q.message
                or ("다른 메뉴 추천" if history else "추천해 줘"),
                "분류": category,
                "식사": style,
            }
        )
        # A direct selection needs no provider call or daily quota.
        requested = q.message.replace(" ", "")
        if history and not REJECT.search(q.message):
            requested = next(
                referenced_menus(q.message, history[-1]["names"]), requested
            )
        if pool[0]["name"] in requested:
            result = pack(pool, "rules", note="직접 선택한 메뉴를 먼저 보여 드려요.")
        else:
            result = choose(db, session, quota, limit, pool, dialog, local)
        history.append(
            dict(
                text=q.message, names=[r["name"] for r in result["dishes"]], local=local
            )
        )
        db.setex(key, TTL, json.dumps(history[-5:]))
    except (RedisError, HTTPException) as exc:
        if isinstance(exc, HTTPException) and exc.status_code != 503:
            raise
        result = pack(
            prepare(q, [], {})[0], "rules", note="대화 기억 없이 기본 추천 중입니다."
        )
    if result["source"] == "rules":
        ops.count("chat_rules")
    return result
