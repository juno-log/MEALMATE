from app import ranking as rank, operations as ops
from app.schemas import Search
from test_sessions import env
from test_admin import setup

def row(pid,name,category,meters=500):
    return dict(id=pid,name=name,category=category,minutes=None,meters=meters)

def test_rank_and_override(monkeypatch):
    config=rank.settings()
    cfg=config.rules['갈비탕']
    cfg.verified=['4']
    cfg.blocked=['5']
    monkeypatch.setattr(rank,'review_stats',lambda ids:{})
    q=Search(dish='갈비탕',origin='독산역')
    rows=rank.rank(q,[row('1','일반','한식',30),row('2','왕갈비탕','갈비탕'),
                         row('3','삼계탕집','삼계탕'),row('4','본점','한식'),
                         row('5','갈비탕','갈비탕')],config,{})
    assert {r['id'] for r in rows}=={'1','2','4'}
    assert rows[-1]['id']=='1'
    assert 0<rows[0]['score']<=100
    rank.order(rows,'verified')
    assert rows[0]['id']=='4'
    rank.order(rows,'distance')
    assert rows[0]['id']=='1'

def test_feedback_and_recency(monkeypatch):
    pid='g'+'7'*64
    review=dict(place='google:'+pid,suggested_menu='갈비탕',created_at=ops.today().isoformat(),
                rating=5,recommendation_helpful=True,menu_available=True,owner_id='one')
    d=rank.aggregate([review,dict(review,menu_available=False),dict(review,owner_id='two'),
                      dict(review,owner_id='old',created_at='2000-01-01')])
    assert d[pid]['menus']['갈비탕']==dict(yes=2,no=0,good=2,bad=0)
    assert len(d[pid]['stars'])==3
    monkeypatch.setattr(rank,'review_stats',lambda ids:d)
    settings=rank.settings()
    rows=rank.rank(Search(dish='갈비탕',origin='서울역'),[row(pid,'테스트','한식')],settings,{})
    assert rows[0]['confirmed'] and rows[0]['rating']==5

def test_google_feedback_filter(monkeypatch):
    from app.routers import admin
    seen = []
    monkeypatch.setattr(admin, 'read_table', lambda table, params: seen.append(params) or [])
    pid = "g" + "a" * 64
    rank.review_stats([pid, "7"])
    assert seen[-1]["place"] == f"in.(google:{pid})"
    rank.review_stats()
    assert seen[-1]["place"] == "like.google:g*"
    assert rank.aggregate([{"place":"unknown"}]) == {}


def test_ranking_permissions(env,monkeypatch):
    c,_=setup(env,monkeypatch,'MANAGER')
    assert c.get('/api/admin/ranking').status_code==403
    assert c.get('/admin/ranking').status_code==403

def test_ranking_settings(env,monkeypatch):
    c,_=setup(env,monkeypatch,'ADMIN')
    monkeypatch.setattr(rank,'review_stats',lambda:{})
    url='/api/admin/ranking'
    body=c.get(url).json()['settings']

    pid = "g" + "1"*64
    rule = body["rules"]["갈비탕"]
    rule["verified"] = ["123"]
    assert c.put(url,json=body).status_code == 422
    rule["verified"] = [pid]
    assert c.put(url,json=body).is_success
    assert pid in rank.settings().rules["갈비탕"].verified
    body["weights"]["menu"] -= 1
    assert c.put(url,json=body).status_code == 422
    body["weights"]["menu"] += 1
    rule["blocked"] = [pid]
    assert c.put(url,json=body).status_code == 422
