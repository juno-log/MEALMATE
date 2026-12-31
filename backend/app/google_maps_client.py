"""Only the backend contacts Google. Never persist place content or coordinates."""

import hashlib
import math
import os
import re

import httpx
from fastapi import HTTPException
from pydantic import ValidationError
from redis import RedisError

from .schemas import Point
from .sessions import redis_db

client = httpx.Client(timeout=8, trust_env=False)
KEY = os.getenv("GOOGLE_MAPS_API_KEY", "").strip()
# An atomic, conservative 32-day window for each API (including failed attempts).
# Limit is shared across app users. Redis must retain the counters.
CAPS = {"places": 400, "routes": 500, "static": 400}
WINDOW = 32 * 86400
RESERVE = """
local now=tonumber(redis.call('TIME')[1])
redis.call('ZREMRANGEBYSCORE',KEYS[1],'-inf',now-tonumber(ARGV[1]))
if redis.call('ZCARD',KEYS[1])>=tonumber(ARGV[2]) then return 0 end
redis.call('ZADD',KEYS[1],now,ARGV[3])
redis.call('EXPIRE',KEYS[1],ARGV[1])
return 1
"""


def limit_for(kind):
    configured = int(os.getenv("GOOGLE_MAPS_" + kind.upper() + "_LIMIT", CAPS[kind]))
    return max(0, min(CAPS[kind], configured))


def usage():
    """Read the same rolling window as reserve without consuming quota."""
    enabled = bool(KEY) and os.getenv("GOOGLE_MAPS_FREE_CONFIRMED", "").lower() == "true"
    try:
        db = redis_db()
        cutoff = int(db.time()[0]) - WINDOW
        pipe = db.pipeline(transaction=False)
        for kind in CAPS:
            pipe.zcount("meal:google:v1:" + kind, f"({cutoff}", "+inf")
        limits = {kind: {"used": count, "limit": limit_for(kind)}
                  for kind, count in zip(CAPS, pipe.execute(), strict=True)}
    except (RedisError, ValueError, HTTPException):
        limits = None
    return {"enabled": enabled, "limits": limits}


def reserve(kind):
    import secrets

    if not KEY or os.getenv("GOOGLE_MAPS_FREE_CONFIRMED", "").lower() != "true":
        raise HTTPException(
            503, "Google Maps 키와 무료 사용량을 확인한 뒤 검색을 활성화하세요."
        )
    try:
        limit = limit_for(kind)
        ok = redis_db().eval(
            RESERVE, 1, "meal:google:v1:" + kind, WINDOW, limit, secrets.token_hex(16)
        )
    except (RedisError, ValueError):
        raise HTTPException(
            503, "지도 사용량 확인 실패로 호출을 중단했습니다."
        ) from None
    if not ok:
        raise HTTPException(429, "Google Maps 앱 사용 한도에 도달했습니다.")


def post(kind, url, body, fields):
    reserve(kind)
    try:
        response = client.post(
            url, json=body, headers={"X-Goog-Api-Key": KEY, "X-Goog-FieldMask": fields}
        )
        response.raise_for_status()
        data = response.json()
        if isinstance(data, dict):
            return data
    except (httpx.HTTPError, ValueError):
        pass
    raise HTTPException(
        502, "Google Maps 요청 실패. 키 제한, API 활성화와 할당량을 확인하세요."
    )


def coords(point):
    return {"latitude": point.y, "longitude": point.x}


def meters(a, b):
    lat1, lat2 = map(math.radians, (a.y, b.y))
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(math.radians(b.x - a.x) / 2) ** 2
    )
    return round(12742000 * math.asin(math.sqrt(h)))


def lookup(query, origin=None, radius=None, by_distance=False):
    body = dict(
        textQuery=query,
        languageCode="ko",
        regionCode="KR",
        pageSize=15 if origin else 5,
    )
    fields = "places.id,places.displayName,places.formattedAddress,places.location,places.attributions"
    if origin:
        body.update(
            includedType="restaurant",
            strictTypeFiltering=True,
            locationBias={"circle": {"center": coords(origin), "radius": radius}},
            rankPreference="DISTANCE" if by_distance else "RELEVANCE",
        )
        fields += ",places.primaryTypeDisplayName,places.nationalPhoneNumber,places.rating,places.userRatingCount"
    data = post(
        "places", "https://places.googleapis.com/v1/places:searchText", body, fields
    )
    rows = []
    for raw in data.get("places") or []:
        try:
            p = Point(x=raw["location"]["longitude"], y=raw["location"]["latitude"])
            name = raw["displayName"]["text"]
            gid = raw["id"]
            if not name or not gid:
                continue
            row = dict(
                name=name,
                address=raw.get("formattedAddress", ""),
                point=p.model_dump(),
                attributions=raw.get("attributions", []),
            )
            if origin:
                distance = meters(origin, p)
                if distance > radius:
                    continue
                # Provider-scoped stable reference within the existing 80-char SQL constraint.
                pid = "g" + hashlib.sha256(gid.encode()).hexdigest()
                phone = re.sub(r"[^0-9+ -]", "", raw.get("nationalPhoneNumber", ""))
                row.update(
                    id=pid,
                    google_id=gid,
                    google_rating=raw.get("rating"),
                    google_count=raw.get("userRatingCount"),
                    review_key="google:" + pid,
                    phone=phone,
                    category=raw.get("primaryTypeDisplayName", {}).get(
                        "text", "음식점"
                    ),
                    meters=distance,
                    minutes=None,
                )
            rows.append(row)
        except (ValidationError, KeyError, TypeError, AttributeError):
            continue
    return rows


def travel(mode, origin, target):
    def waypoint(p):
        return {"location": {"latLng": coords(p)}}

    data = post(
        "routes",
        "https://routes.googleapis.com/directions/v2:computeRoutes",
        dict(
            origin=waypoint(origin),
            destination=waypoint(Point(**target)),
            travelMode={"walk": "WALK", "transit": "TRANSIT"}[mode],
            languageCode="ko",
        ),
        "routes.duration",
    )
    durations = [
        float(r["duration"][:-1])
        for r in data.get("routes", [])
        if re.fullmatch(r"[0-9]+(?:[.][0-9]+)?s", r.get("duration", ""))
    ]
    return math.ceil(min(durations) / 60) if durations else None


def image(view):
    reserve("static")
    args = [
        ("size", "640x400"),
        ("scale", "2"),
        ("language", "ko"),
        ("key", KEY),
        ("markers", f"color:blue|{view.center.y},{view.center.x}"),
    ]
    for i, p in enumerate(view.markers):
        args.append(("markers", f"label:{(i + 1) % 10}|{p.y},{p.x}"))
    if not view.markers or view.level != 13:
        args.extend(
            [("center", f"{view.center.y},{view.center.x}"), ("zoom", str(view.level))]
        )
    try:
        r = client.get("https://maps.googleapis.com/maps/api/staticmap", params=args)
        r.raise_for_status()
        if r.content.startswith(b"\x89PNG\r\n\x1a\n") and not r.headers.get(
            "X-Staticmap-API-Warning"
        ):
            return r.content
    except httpx.HTTPError:
        pass
    raise HTTPException(502, "지도를 불러오지 못했어요. 목록에서 매장을 확인하세요.")
