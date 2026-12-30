import json
from typing import Literal
from fastapi import APIRouter
from redis import RedisError
from .. import operations as ops
from ..menu import Choice, places, recommend
from . import admin

router = APIRouter(tags=["메뉴"])


@router.post("/api/recommend")
def suggest(choice: Choice):
    ops.count("recommend")
    return recommend(choice)


@router.get("/api/places", deprecated=True, summary="이전 버전 예시 목록")
def search(
    platform: Literal["네이버", "구글"],
    minutes: Literal["10", "20", "30", "45"],
    mode: Literal["도보", "버스", "지하철"],
    sort: Literal["rating", "count", "시간"],
):
    from ..main import cache

    ops.count("search")
    key = f"{admin.CACHE}{ops.revision()}:{platform}:{minutes}:{mode}:{sort}"
    if cache is not None:
        try:
            if hit := cache.get(key):
                return json.loads(hit)
        except (RedisError, ValueError):
            pass
    result = places(platform, int(minutes), mode, sort)
    if cache is not None:
        try:
            cache.setex(key, 300, json.dumps(result))
        except RedisError:
            pass
    return result
