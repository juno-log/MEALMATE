from concurrent.futures import ThreadPoolExecutor
from fastapi import HTTPException, Request
from .. import operations as ops, sessions, ranking
from ..schemas import Search, Point
from ..google_maps_client import lookup, travel

profile_reads = ThreadPoolExecutor(max_workers=4, thread_name_prefix="place-profile")


def restaurants(q: Search, request: Request, user):
    sessions.rate_limit(request, "places", 25, 60)
    origin = q.point
    label = ""
    if q.origin:
        matches = lookup(q.origin)
        if not matches:
            raise HTTPException(
                404, "출발지를 찾지 못했어요. 지역과 역 이름을 함께 입력해 보세요."
            )
        if len(matches) > 1:
            return {"origins": matches}
        origin = Point(**matches[0]["point"])
        label = matches[0]["name"]
    profile = profile_reads.submit(sessions.preferences, user) if user else None
    config = ranking.settings()
    q.dish = ranking.canonical_dish(q.dish, config.rules)
    rule = config.rules.get(q.dish, ranking.Rule())
    params = dict(origin=origin, radius=q.radius, by_distance=q.sort == "distance")
    items = {}
    terms = {}
    for word in [q.dish, *rule.aliases]:
        if ranking.norm(word):
            terms.setdefault(ranking.norm(word), word.strip())
    for term in list(terms.values())[:3]:
        try:
            for item in lookup(query=term, **params):
                items.setdefault(item["id"], item)
        except HTTPException:
            if term == q.dish:
                raise
            break
        strong = 0
        for item in items.values():
            direct, alias, cat, related, negative = ranking.features(q.dish, rule, item)
            if item["id"] in rule.blocked:
                continue
            if item["id"] in rule.verified or (
                (direct or alias or cat or related) and not negative
            ):
                strong += 1
        if strong >= 10:
            break
    rows, source = ranking.rank(
        q, list(items.values()), config, profile.result() if profile else {}
    )
    ops.count("search")
    note = ""
    sorted_by_time = False
    if q.mode != "none" and rows:
        shortlist = rows[:5]
        unknown = 0
        for row in shortlist:
            try:
                row["minutes"] = travel(q.mode, origin, row["point"])
            except HTTPException:
                note = "경로 조회가 중단되어 시간 필터를 적용하지 않았어요. 직선거리를 확인하세요."
                for p in rows:
                    p["minutes"] = None
                if q.sort == "time":
                    ranking.order(rows, "distance")
                break
            if row["minutes"] is None:
                unknown += 1
        else:
            rows = [
                r
                for r in shortlist
                if r["minutes"] is not None and r["minutes"] <= q.minutes
            ]
            for p in rows:
                ranking.score(p, q, config.weights)
            ranking.order(rows, q.sort)
            sorted_by_time = q.sort == "time"
            note = f"검색 상위 {len(shortlist)}곳의 예상 이동 시간을 확인했어요. {q.minutes}분 이내 결과만 표시합니다."
            if unknown:
                note += f" 경로 미확인 {unknown}곳은 제외했어요."
    rows = rows[:10]
    for row in rows:
        if not q.include_map:
            row.pop("point", None)
        row.pop("_factors", None)
    return dict(
        **({"origin_point": origin.model_dump()} if q.include_map else {}),
        places=rows,
        analysis=source,
        source="Google Maps",
        origin=label,
        note=note,
        sorted_by_time=sorted_by_time,
    )
