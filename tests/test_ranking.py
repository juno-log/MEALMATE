from app import ranking as rank, operations as ops
from app.restaurants import Search
from test_sessions import env
from test_admin import setup
import json
import pytest

def row(pid,name,category,meters=500):
    return dict(id=pid,name=name,category=category,minutes=None,meters=meters)

def test_rank_and_override(monkeypatch):
    config=rank.settings()
    config.use_ai=False
    cfg=config.rules['갈비탕']
    cfg.verified=['4']
    cfg.blocked=['5']
    monkeypatch.setattr(rank,'review_stats',lambda ids:{})
    q=Search(dish='갈비탕',origin='독산역')
    rows,_=rank.rank(q,[row('1','일반','한식',30),row('2','왕갈비탕','갈비탕'),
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
    review=dict(place='kakao:7|테스트',suggested_menu='갈비탕',created_at=ops.today().isoformat(),
                rating=5,recommendation_helpful=True,menu_available=True,owner_id='one')
    d=rank.aggregate([review,dict(review,menu_available=False),dict(review,owner_id='two'),
                      dict(review,owner_id='old',created_at='2000-01-01')])
    assert d['7']['menus']['갈비탕']==dict(yes=2,no=0,good=2,bad=0)
    assert len(d['7']['stars'])==3
    monkeypatch.setattr(rank,'review_stats',lambda ids:d)
    settings=rank.settings()
    settings.use_ai=False
    rows,_=rank.rank(Search(dish='갈비탕',origin='서울역'),[row('7','테스트','한식')],settings,{})
    assert rows[0]['confirmed'] and rows[0]['rating']==5

def test_ai_batch_privacy_and_cache(env,monkeypatch):
    def fake(payload,**kw):
        args=json.loads(payload)
        assert args==['갈비탕',[['갈비집','고기'],['식당','한식']]]
        return '{"scores":[2,1]}'
    monkeypatch.setattr(rank.ai,'gemini',lambda *a,**k:pytest.fail('local only'))
    monkeypatch.setattr(rank.ai,'ollama',fake)
    rows=[row('1','갈비집','고기'),row('2','식당','한식')]
    scores,model=rank.ai_scores('갈비탕',rows,True)
    assert model=='ollama' and scores['1']>scores['2']
    monkeypatch.setattr(rank.ai,'ollama',lambda *a,**k:pytest.fail('expected cache'))
    assert rank.ai_scores('갈비탕',rows,True)[0]==scores

def test_ranking_permissions(env,monkeypatch):
    c,_=setup(env,monkeypatch,'MANAGER')
    assert c.get('/api/admin/ranking').status_code==403
    assert c.get('/admin/ranking').status_code==403

def test_ranking_settings(env,monkeypatch):
    c,_=setup(env,monkeypatch,'ADMIN')
    monkeypatch.setattr(rank,'review_stats',lambda:{})
    url='/api/admin/ranking'
    body=c.get(url).json()['settings']
    body['rules']['갈비탕']['verified']=['123']
    assert c.put(url,json=body).is_success
    assert '123' in rank.settings().rules['갈비탕'].verified
    body['weights']['ai']=5
    assert c.put(url,json=body).status_code==422
    body['weights']['ai']=15
    body['rules']['갈비탕']['blocked']=['123']
    assert c.put(url,json=body).status_code==422
