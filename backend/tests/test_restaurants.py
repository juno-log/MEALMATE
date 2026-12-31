import json
import httpx
import pytest
from fastapi import HTTPException
from app import google_maps_client as maps, ranking, sessions
from test_sessions import env

point={'x':126.91,'y':37.48}
request={'dish':'갈비탕','origin':'독산역','radius':1000,'include_map':True}


@pytest.fixture
def search(env,monkeypatch):
    c,_,_=env
    calls=[]
    def reply(req):
        calls.append(req)
        if req.url.host=='maps.googleapis.com':
            assert req.url.params['key']=='dummy'
            return httpx.Response(200,content=b'\x89PNG\r\n\x1a\nmock')
        assert req.headers['X-Goog-Api-Key']=='dummy'
        body=json.loads(req.content)
        if req.url.host=='routes.googleapis.com':
            assert body['travelMode'] in ('WALK','TRANSIT')
            return httpx.Response(200,json={'routes':[{'duration':'610s'}]})
        assert req.url.host=='places.googleapis.com'
        row=dict(location={'latitude':37.48,'longitude':126.91},id='ChIJ'+'x'*120,displayName={'text':'갈비탕'})
        if 'locationBias' in body:
            assert body['includedType']=='restaurant'
            row['location']['longitude']+=0.001
            rows=[row,dict(row,id='far',location=dict(latitude=34,longitude=127))]
        else:rows=[row,row] if body['textQuery']=='동명' else [row]
        return httpx.Response(200,json={'places':rows})
    monkeypatch.setattr(ranking,'review_stats',lambda *a:{})
    from app import ai_providers
    for provider in ("gemini", "ollama"):
        monkeypatch.setattr(ai_providers, provider, lambda *a, **kw: pytest.fail("Google content must not reach AI"))
    monkeypatch.setattr(maps,'client',httpx.Client(transport=httpx.MockTransport(reply)))
    monkeypatch.setattr(maps,'KEY','dummy')
    monkeypatch.setenv('GOOGLE_MAPS_FREE_CONFIRMED','true')
    monkeypatch.setattr(maps,'reserve',lambda kind:None)
    return c,calls


def test_real_search(search):
    c,calls=search
    data=c.post('/api/places',json=request).json()
    row,=data['places']
    assert row['review_key'].startswith('google:g') and len(row['review_key'])<=80
    assert row['google_id'].startswith('ChIJ') and 70<row['meters']<100
    assert data['source']=='Google Maps' and len(calls)>=2


def test_ambiguous_and_gps(search):
    c,_=search
    assert len(c.post('/api/places',json=dict(request,origin='동명')).json()['origins'])==2
    row=c.post('/api/places',json={'dish':'갈비탕','point':point}).json()['places'][0]
    assert 'point' not in row


@pytest.mark.parametrize('mode',['walk','transit'])
def test_routes(search,mode):
    c,_=search
    data=c.post('/api/places',json=dict(request,mode=mode,sort='time')).json()
    assert data['sorted_by_time'] and data['places'][0]['minutes']==11
    assert not c.post('/api/places',json=dict(request,mode=mode,minutes=10)).json()['places']


def test_invalid(search):
    c,calls=search
    for body in (dict(request,radius=300),dict(request,point=point),dict(request,sort='time')):
        assert c.post('/api/places',json=body).status_code==422
    assert not calls


def test_provider_quota(monkeypatch):
    monkeypatch.setattr(maps,'KEY','dummy')
    monkeypatch.delenv('GOOGLE_MAPS_FREE_CONFIRMED',raising=False)
    with pytest.raises(HTTPException) as e:maps.reserve('places')
    assert e.value.status_code==503
    monkeypatch.setenv('GOOGLE_MAPS_FREE_CONFIRMED','true')
    monkeypatch.setenv('GOOGLE_MAPS_PLACES_LIMIT','999999')
    def full(script,num,key,window,cap,nonce):
        assert cap==400 and window>31*86400
        return 0
    monkeypatch.setattr(sessions.store,'eval',full)
    with pytest.raises(HTTPException) as e:maps.reserve('places')
    assert e.value.status_code==429


def test_map(search):
    c,calls=search
    r=c.post('/api/places/map',json={'center':point,'markers':[point],'level':13})
    assert r.headers['content-type']=='image/png' and 'no-store' in r.headers['cache-control']
    assert len(calls[0].url.params.get_list('markers'))==2
    assert c.post('/api/places/map',json={'center':point,'markers':[point]*11,'level':13}).status_code==422
