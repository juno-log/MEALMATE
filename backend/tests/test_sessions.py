import json
import time

import fakeredis
import httpx
import pytest
from fastapi.testclient import TestClient
from redis import RedisError

from app import main
from app import sessions as s

headers = {"Origin": s.ORIGIN, "X-Meal-Request": "1"}
login = {"email": "test@example.invalid", "password": "testpass"}
uid = "11111111-1111-4111-8111-111111111111"


@pytest.fixture
def env(monkeypatch):
    store = fakeredis.FakeRedis(decode_responses=True)
    calls = []

    def handler(r):
        calls.append(r)
        path = r.url.path
        body = json.loads(r.content) if r.content else {}
        if path.endswith('/token'):
            if body.get("password") == "wrong":
                return httpx.Response(400, json={"error_code": "invalid_credentials"})
            return httpx.Response(200, json={
                "user": {"id": uid, "email": login["email"], "user_metadata": {"nickname": "테스터"}},
                "access_token": "hidden_access", "refresh_token": "hidden_refresh",
                "expires_in": 3600,
            })
        if path.endswith('meal_name_free'):
            return httpx.Response(200,json=True)
        if path.endswith('meal_profiles'):
            return httpx.Response(200,json=[{"id":uid,"nickname":"테스터"}])
        if path.endswith('meal_reviews'):
            return httpx.Response(200,json=[{"id":"test"}])
        return httpx.Response(200,json={})

    monkeypatch.setattr(s, "store", store)
    monkeypatch.setattr(s, "client", httpx.Client(transport=httpx.MockTransport(handler)))
    monkeypatch.setattr(s, "BASE", "https://example.supabase.co")
    monkeypatch.setattr(s, "KEY", "sb_publishable_test")
    return TestClient(main.app, base_url=s.ORIGIN, headers=headers), store, calls


def key(c):
    return s.PREFIX+s.COOKIE+":"+s.digest(c.cookies[s.COOKIE])


def login_method(c):
    return json.loads(s.store.get(key(c)))['login_method']


def test_login_and_logout(env):
    c, db, calls = env
    assert c.get('/api/profile').status_code == 401
    r=c.post('/api/auth/login',json=login)
    assert r.status_code==200
    assert 'hidden_' not in r.text and 'hidden_' not in r.headers['set-cookie']
    cookie=r.headers['set-cookie'].lower()
    assert 'httponly' in cookie and 'samesite=lax' in cookie and 'max-age' not in cookie
    assert login_method(c)=='email' and 'login_method' not in r.text
    old=key(c)
    assert 1798<=db.ttl(old)<=1800
    db.expire(old,5)
    assert c.get('/api/profile').json()['nickname']=='테스터'
    assert db.ttl(old)>1790
    assert calls[-1].headers['authorization']=='Bearer hidden_access'
    assert c.post('/api/auth/login',json={**login,'keep':True}).status_code==200
    assert not db.exists(old)
    sid=key(c)
    assert db.ttl(sid)>2591900
    assert c.post('/api/auth/logout').is_success
    assert not db.exists(sid) and s.COOKIE not in c.cookies
    assert c.get('/api/auth/session').json()=={'user':None}


def test_csrf_and_invalid_input(env):
    c, db, calls=env
    assert c.post('/api/auth/login',headers={"Origin":"https://other.example"},json=login).status_code==403
    assert c.post('/api/auth/login',headers={"X-Meal-Request":""},json=login).status_code==403
    r=c.post('/api/auth/login',json={**login,'role':'admin'})
    assert r.status_code==422 and 'testpass' not in r.text
    assert not calls


def test_limits_and_failure(env,monkeypatch):
    c,db,_=env
    for _ in range(5):
        assert c.post('/api/auth/login',json={**login,'password':'wrong'}).status_code==400
    assert c.post('/api/auth/login',json=login).status_code==429
    monkeypatch.setattr(s,'store',None)
    assert c.post('/api/auth/login',json=login).status_code==503
    assert c.post('/api/recommend',json={}).is_success
    monkeypatch.setattr(s,'store',db)
    def fail(*args, **kwargs):
        raise RedisError("hidden credentials")
    monkeypatch.setattr(db,'pipeline',fail)
    r=c.post('/api/auth/login',json=login)
    assert r.status_code==503 and 'hidden' not in r.text


@pytest.mark.parametrize('operation',['password','logout?everyone=true','account'])
def test_global_revocation(env,operation):
    c,db,calls=env
    other=TestClient(main.app,base_url=s.ORIGIN,headers=headers)
    for browser in [c,other]:
        assert browser.post('/api/auth/login',json=login).is_success
    if operation=='password':
        r=c.put('/api/auth/password',json={'password':'newvalue'})
    elif operation=='account':
        r=c.delete('/api/auth/account')
    else:
        r=c.post('/api/auth/'+operation)
    assert r.is_success and s.COOKIE not in c.cookies
    assert other.get('/api/profile').status_code==401
    assert not db.exists(key(other))


def test_refresh_expiration_and_rls(env):
    c,db,calls=env
    c.post('/api/auth/login',json=login)
    k=key(c)
    data=json.loads(db.get(k))
    data['expires']=0
    db.set(k,json.dumps(data),ex=600)
    assert c.get('/api/reviews').status_code==200
    assert login_method(c)=='email'
    assert calls[-2].url.params['grant_type']=='refresh_token'
    assert calls[-1].url.params['owner_id']=='eq.'+uid
    assert calls[-1].headers['authorization']=='Bearer hidden_access'
    review = dict(body="abc", rating=3, place="google:g" + "a" * 64)
    assert c.post("/api/reviews", json=dict(review, owner_id="other")).status_code == 422
    assert c.post("/api/reviews", json=dict(review, place="123")).status_code == 422
    assert c.post("/api/reviews", json=review).is_success
    data['deadline']=int(time.time())-1
    db.set(k,json.dumps(data),ex=5)
    assert c.get('/api/reviews').status_code==401


@pytest.mark.parametrize('resend', [False, True])
def test_verification_method(env, resend):
    c,_,_=env
    if resend:
        assert c.post('/api/auth/mail',json={'email':login['email'],'reset':False}).is_success
    else:
        assert c.post('/api/auth/signup',json={**login,'nickname':'tester'}).is_success
    assert c.post('/api/auth/exchange',json={'code':'example'}).is_success
    assert login_method(c)=='email_verification'


def test_one_time_exchange(env):
    c,db,calls=env
    assert c.post('/api/auth/signup',json={**login,'nickname':'테스터'}).is_success
    assert json.loads(calls[-1].content)['code_challenge_method']=='s256'
    assert c.post('/api/auth/mail',json={'email':login['email'],'reset':True}).is_success
    assert calls[-1].url.params['redirect_to']==s.ORIGIN+'/'
    r=c.post('/api/auth/exchange',json={'code':'example'})
    assert login_method(c)=='password_recovery'
    assert r.json()['recovery'] and 'hidden' not in r.text
    assert json.loads(calls[-1].content)['code_verifier']
    assert c.post('/api/auth/exchange',json={'code':'example'}).status_code==400
