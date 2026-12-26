import httpx
import pytest
from app import restaurants as places
from test_sessions import env

point={'x':126.91,'y':37.48}
request={'dish':'갈비탕','origin':'독산역','radius':1000}


def item(uid=11,distance=530,category='FD6'):
    return {**point,'id':str(uid),'distance':str(distance),'place_name':'같은 이름',
            'category_group_code':category,'phone':'02-123-5678','road_address_name':'서울 금천구'}


@pytest.fixture
def search(env,monkeypatch):
    c,_,_=env
    monkeypatch.setattr(places.ranking,'ai_scores',lambda *args:({},''))
    monkeypatch.setattr(places.ranking,'review_stats',lambda *args:{})
    calls=[]
    def reply(req):
        assert req.headers['Authorization']=='KakaoAK dummy'
        calls.append(req)
        params=req.url.params
        if 'staticmap' in req.url.path:
            return httpx.Response(200,content=b'\x89PNG\r\n\x1a\nmock')
        if 'walk' in req.url.path:
            return httpx.Response(200,json={'status':'OK','route':{'properties':{'totalTime':610}}})
        if 'publictraffic' in req.url.path:
            return httpx.Response(200,json={'status':'OK','routes':[{'properties':{'totalTime':900}},
                                                    {'properties':{'totalTime':556}}]})
        if params.get('category_group_code')=='SW8':
            docs=[item(90,0,'SW8')]
        elif params.get('category_group_code')=='FD6':
            docs=[item(),item(12,200),item(13,1500),item(11),item(14,12,'CE7')]
        else:
            docs=[item(100),item(101)]
        return httpx.Response(200,json={'documents':docs})
    monkeypatch.setattr(places,'KEY','dummy')
    monkeypatch.setattr(places,'client',httpx.Client(base_url='https://example.invalid/v2/',transport=httpx.MockTransport(reply)))
    return c,calls


def test_real_search(search):
    c,calls=search
    r=c.post('/api/places',json={**request,'sort':'distance'})
    assert r.status_code==200 and r.headers['cache-control']=='no-store'
    assert 'dummy' not in r.text
    data=r.json()['places']
    assert [d['meters'] for d in data]==[200,530]
    assert data[0]['review_key']!=data[1]['review_key']
    assert 'rating' not in data[0] and 'point' not in data[0]
    assert calls[1].url.params['query']=='갈비탕'
    assert calls[1].url.params['x']=='126.91'


def test_ambiguous_and_gps(search):
    c,calls=search
    r=c.post('/api/places',json={'origin':'시청','dish':'국밥'})
    assert len(r.json()['origins'])==2 and len(calls)==1
    r=c.post('/api/places',json={'point':point,'dish':'국밥','radius':500})
    assert len(r.json()['places'])==1 and len(calls)==2


def test_routes(search):
    c,calls=search
    r=c.post('/api/places',json={**request,'mode':'walk','minutes':10})
    assert not r.json()['places']
    r=c.post('/api/places',json={**request,'mode':'transit','minutes':10})
    assert r.json()['places'][0]['minutes']==10
    assert calls[-1].url.params['start_x']=='126.91'


def test_limits_and_invalid(search,monkeypatch):
    c,calls=search
    assert c.post('/api/places',json={**request,'point':point}).status_code==422
    assert c.post('/api/places',json=request,headers={'Origin':'https://other.invalid'}).status_code==403
    monkeypatch.setitem(places.LIMITS,'walk',0)
    result=c.post('/api/places',json={**request,'mode':'walk'}).json()
    assert result['places'] and '중단' in result['note']
    monkeypatch.setitem(places.LIMITS,'keyword',0)
    assert c.post('/api/places',json=request).status_code==429
    monkeypatch.setattr(places,'KEY','')
    assert c.post('/api/places',json=request).status_code==503


def test_provider_quota(search,monkeypatch):
    c,_=search
    def quota(req):
        return httpx.Response(400,json={'code':-10,'message':'private provider detail'})
    monkeypatch.setattr(places,'client',httpx.Client(base_url='https://example.invalid/',transport=httpx.MockTransport(quota)))
    r=c.post('/api/places',json=request)
    assert r.status_code==429 and 'private provider detail' not in r.text


def test_map_opt_in(search):
    c,calls=search
    result=c.post('/api/places',json={**request,'include_map':True}).json()
    assert result['origin_point']==result['places'][0]['point']==point
    r=c.post('/api/places/map',json={'center':point,'level':5})
    assert r.status_code==200 and r.headers['content-type']=='image/png'
    assert r.headers['cache-control']=='no-store'
    assert calls[-1].url.params['size']=='500x400'
    count=len(calls)
    for level in (0,14,True):
        assert c.post('/api/places/map',json={'center':point,'level':level}).status_code==422
    assert len(calls)==count
