import json
from redis import RedisError
from app.services import chat
from app import operations as ops, ranking, sessions
from test_sessions import env, login, key


def test_cache_invalidation_and_fallback(env, monkeypatch):
    _, db, _ = env
    original = ops.rpc
    calls = []

    def observe(op, **payload):
        calls.append(op)
        return original(op, **payload)

    monkeypatch.setattr(ops, 'rpc', observe)
    for _ in range(3):
        ranking.settings()
        ops.revision()
    assert calls == ['ranking', 'catalog', 'revision']
    assert 0 < db.ttl(sessions.PREFIX+'catalog:menus') <= 60
    menu = ops.catalog('menus')[0]
    item_id = menu.pop('id')
    menu['name'] = '신규메뉴'
    assert ops.catalog('menus')[0]['name'] != '신규메뉴'
    ops.change('test', 'menus', item_id, menu)
    assert ops.catalog('menus')[0]['name'] == '신규메뉴'
    assert ops.revision() == 2
    db.set(sessions.PREFIX+'catalog:menus', 'broken')
    assert ops.catalog('menus')[0]['name'] == '신규메뉴'
    monkeypatch.setattr(db,'mget',lambda *args: (_ for _ in ()).throw(RedisError()))
    assert ops.catalog('menus')[0]['name'] == '신규메뉴'


def test_chat_references_and_remaining_items():
    history=[dict(text='한식',names=['갈비탕','콩국수','비빔밥'])]
    pool,_,_=chat.prepare(chat.Chat(message='두 번째랑 세 번째는 빼줘'),history,{})
    assert not {'콩국수','비빔밥'} & {p['name'] for p in pool}
    pool,_,_=chat.prepare(chat.Chat(message='2번으로 할래'),history,{})
    assert pool[0]['name']=='콩국수'
    history[0]['names']=['갈비탕','돼지국밥']
    pool,_,_=chat.prepare(chat.Chat(action='again',style='든든하게'),history,{})
    assert [r['name'] for r in pool]==['들깨수제비']


def test_refresh_after_revocation(env,monkeypatch):
    c, db, _=env
    c.post('/api/auth/login',json=login)
    k=key(c)
    data=json.loads(db.get(k))
    data['expires']=0
    db.set(k,json.dumps(data),ex=200)
    refresh=sessions.upstream

    def revoke(*args,**kwargs):
        db.delete(sessions.generation(data['user']['id']))
        return refresh(*args,**kwargs)

    monkeypatch.setattr(sessions,'upstream',revoke)
    assert c.get('/api/reviews').status_code==401
    assert not db.exists(k)


def test_private_errors_and_limits(env):
    c,_,_=env
    r=c.post('/api/recommend',json={},headers={'Sec-Fetch-Site':'cross-site'})
    assert r.status_code==403 and r.headers['cache-control']=='no-store'
    assert r.headers['x-frame-options']=='DENY'
    assert 'geolocation=(self)' in r.headers['permissions-policy']
    assert c.post('/api/chat',json={'message':'x'*260000}).status_code==413
    assert c.get('/api/reviews/public',params={'restaurant':'x'*81}).status_code==422


def test_canonical_menu_and_feedback(monkeypatch):
    from app.schemas import Search
    config=ranking.settings()
    config.use_ai=False
    assert ranking.canonical_dish('갈비 탕',config.rules)=='갈비탕'
    assert ranking.canonical_dish('중화요리',config.rules)=='중화요리'
    votes={'yes':0,'no':0,'good':4,'bad':0}
    stats={'2':{'menus':{'갈비탕':votes}}}
    monkeypatch.setattr(ranking,'review_stats',lambda ids:stats)
    rows=[dict(id=i,name='갈비집',category='한식',meters=30,minutes=None) for i in ['1','2']]
    result,_=ranking.rank(Search(dish='갈비탕',origin='서울역'),rows,config,{})
    assert result[0]['id']=='2' and not result[0]['confirmed']
