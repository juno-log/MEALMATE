from urllib.parse import urlsplit, parse_qs

import httpx
import pytest

from test_sessions import env, uid, login, login_method
from app import sessions as s


@pytest.fixture
def google(env, monkeypatch):
    c, db, calls = env
    identity = {'provider':'google', 'identity_id':uid,
                'identity_data':{'picture':'https://lh3.googleusercontent.com/a/photo'}}
    user = dict(id=uid, email=login['email'], email_confirmed_at='2026-01-01',
                user_metadata={'nickname':'외부닉'}, identities=[identity])

    def reply(r):
        calls.append(r)
        if r.url.path.endswith('/token'):
            return httpx.Response(200, json={'user':user, 'access_token':'private_access',
                                             'refresh_token':'private_refresh','provider_token':'private_google'})
        if r.url.path.endswith('/identities/authorize'):
            assert r.headers['authorization']=='Bearer private_access'
            assert r.url.params['skip_http_redirect']=='true'
            assert r.url.params['code_challenge_method']=='s256'
            return httpx.Response(200, json={'url':'https://accounts.google.com/o/oauth2/v2/auth'})
        if r.url.path.endswith('/user'):
            return httpx.Response(200,json=user)
        if r.url.host=='lh3.googleusercontent.com':
            assert 'authorization' not in r.headers and 'apikey' not in r.headers
            return httpx.Response(200,content=b'photo',headers={'Content-Type':'image/jpeg'})
        if r.method=='DELETE' and r.url.path.endswith('/identities/'+uid):
            return httpx.Response(200,json={})
        raise AssertionError(r.url.path)

    monkeypatch.setattr(s,'client',httpx.Client(transport=httpx.MockTransport(reply)))
    return c,user


def test_google_callback(google):
    c,user=google
    response=c.post('/api/auth/social',json={'provider':'google','keep':True})
    url=urlsplit(response.json()['url'])
    params=parse_qs(url.query)
    assert url.hostname=='example.supabase.co'
    assert params['provider']==['google'] and params['redirect_to']==[s.ORIGIN+'/']
    assert params['code_challenge_method']==['s256'] and 'code_verifier' not in params
    r=c.post('/api/auth/exchange', json={'code':'example'})
    assert login_method(c)=='google'
    assert r.json()['user']['google'] and 'private_' not in r.text and '외부닉' not in r.text
    assert 'HttpOnly' in r.headers['set-cookie'] and 'Max-Age=2592000' in r.headers['set-cookie']
    assert c.post('/api/auth/exchange', json={'code':'example'}).status_code==400
    assert c.get('/api/auth/google/photo').content==b'photo'
    user['identities'][0]['identity_data']['picture']='https://lh3.googleusercontent.com.example.invalid/'
    assert c.get('/api/auth/google/photo').status_code==204


def test_google_link_and_unlink(google):
    c,user=google
    assert c.post('/api/auth/google').status_code==401
    assert c.post('/api/auth/login',json=login).is_success
    assert c.delete('/api/auth/google').status_code==409
    user['identities'].append({'provider':'email'})
    assert c.get('/api/auth/google').json()=={'connected':True,'can_unlink':True}
    assert c.delete('/api/auth/google').is_success
    assert c.post('/api/auth/google').is_success
    user['id']='22222222-2222-4222-8222-222222222222'
    assert c.post('/api/auth/exchange',json={'code':'other'}).status_code==403
    assert c.get('/api/auth/session').json()['user']['id']==uid
