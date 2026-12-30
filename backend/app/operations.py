"""Server-only Supabase operations. Session indexes live in Redis."""
import logging
from contextvars import ContextVar
from . import catalog_cache
from datetime import datetime, timezone, timedelta

import httpx
from fastapi import HTTPException

KST = timezone(timedelta(hours=9))
log = logging.getLogger(__name__)


def today():
    return datetime.now(KST).date()


def rpc(op, **payload):
    from .routers import admin
    from . import sessions
    if not admin.SECRET.startswith('sb_secret_') or not sessions.BASE.startswith('https://'):
        raise HTTPException(503, 'Supabase 서버 설정을 확인하세요.')
    try:
        res = sessions.client.post(
            sessions.BASE + '/rest/v1/rpc/meal_operations',
            headers={'apikey': admin.SECRET}, json={'op': op, 'p': payload})
        if res.status_code == 409:
            conflict(res.json().get('code'))
        if res.status_code == 404 and res.json().get('code') == 'PT404':
            raise HTTPException(404, '이미 삭제된 항목입니다.')
        res.raise_for_status()
        return res.json() if res.content else None
    except (httpx.HTTPError, ValueError):
        raise HTTPException(503, '운영 DB 연결과 권한을 확인하세요.') from None


def conflict(code):
    if code == 'PT409':
        raise HTTPException(409, '각 음식 종류와 식사 스타일에 활성 메뉴가 한 개 이상 필요합니다.')
    raise HTTPException(409, '같은 이름이 이미 등록되었습니다.')


def catalog(kind):
    return catalog_cache.read(kind, lambda: rpc('catalog', kind=kind))


def revision():
    return catalog_cache.read('revision', lambda: rpc('revision'))


def audit(actor, action, target):
    rpc('audit', actor=actor, action=action, target=str(target))


def change(actor, kind, item_id=None, data=None):
    payload = dict(actor=actor, kind=kind, item_id=item_id)
    if data is not None:
        payload['data'] = data
    rpc('change', **payload)
    catalog_cache.invalidate()
    return {'ok': True}


def invalidate(actor):
    rpc('invalidate', actor=actor, action='검색 캐시 무효화', target='맛집 검색')
    catalog_cache.invalidate()


def ranking():
    return catalog_cache.read('ranking', lambda: rpc('ranking'))


def save_ranking(data, actor):
    rpc('save_ranking', data=data, actor=actor, action='음식점 추천 설정 변경', target='가중치 및 메뉴 규칙')
    catalog_cache.invalidate()


def telemetry(op, **payload):
    # A failed diagnostic write must not turn a successful request into a retry.
    try:
        rpc(op, **payload)
    except HTTPException:
        log.warning('운영 통계 저장 실패 (%s)', op)


def failure(route, status):
    telemetry('failure', route=route, status=status)


def failures():
    return rpc('failures')


# Only best-effort counters may be deferred. Quotas, audits and writes stay synchronous.
pending_counts = ContextVar('pending_counts', default=None)


def count(event, amount=1):
    payload = dict(day=today().isoformat(), event=event, amount=amount)
    pending = pending_counts.get()
    if pending is None:
        telemetry('count', **payload)
    else:
        pending.append(payload)


def reserve(event, cap):
    if not rpc('count', day=today().isoformat(), event=event, amount=1, cap=cap):
        raise HTTPException(429, '오늘의 검색 한도에 도달했어요.')


def totals():
    from .sessions import active_count
    start = today() - timedelta(days=6)
    daily = [dict(day=(start + timedelta(days=i)).isoformat()) for i in range(7)]
    by_day = {row['day']: row for row in daily}
    for row in rpc('metrics', since=daily[0]['day']):
        if row['day'] in by_day:
            by_day[row['day']][row['event']] = row['total']
    return {'daily': daily, 'sessions': active_count()}


def report(review, uid, reason):
    rpc('report', review=str(review), uid=uid, reason=reason)


def flags():
    return rpc('flags')


def resolve(review):
    rpc('resolve', review=str(review))


def history():
    return rpc('history')
