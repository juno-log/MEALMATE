from urllib.parse import parse_qs, urlencode, urlsplit

import httpx
import pytest

from app import naver, sessions as s
from app.routers import admin
from app.check_naver import valid_redirect
from test_sessions import env, uid, login, login_method


@pytest.fixture
def provider(env, monkeypatch):
    c, db, calls = env
    cfg = dict(identifier='custom:naver', enabled=True, provider_type='oidc',
               issuer=naver.ISSUER, email_optional=True, client_id='private_client')
    user = dict(id=uid, email=None, identities=[dict(provider=naver.PROVIDER, identity_id=uid)],
                user_metadata={'nickname':'외부닉'})
    monkeypatch.setattr(naver, '_expires', 0)
    monkeypatch.setattr(naver, '_ready', False)
    monkeypatch.setattr(admin, 'SECRET', 'sb_secret_test')
    redirects = {'url':naver.ISSUER+'/oauth2/authorize?state=test'}

    def reply(r):
        calls.append(r)
        path = r.url.path
        if path.endswith('/admin/custom-providers/custom:naver'):
            assert r.headers['apikey'] == admin.SECRET
            return httpx.Response(200, json=cfg)
        assert r.headers['apikey'] == s.KEY
        if path.endswith('/settings'):
            return httpx.Response(200,json={'external':{'google':True}})
        if path.endswith('/token'):
            return httpx.Response(200,json=dict(user=user,access_token='hidden_access',
                                              refresh_token='hidden_refresh',provider_token='hidden_provider'))
        if path.endswith('/user'):
            return httpx.Response(200,json=user)
        if path.endswith('/identities/authorize'):
            assert r.url.params['provider']==naver.PROVIDER
            assert r.headers['authorization']=='Bearer hidden_access'
            return httpx.Response(200,json=redirects)
        if path.endswith('/identities/'+uid) and r.method=='DELETE':
            return httpx.Response(200,json={})
        raise AssertionError(path)

    monkeypatch.setattr(s, 'client', httpx.Client(transport=httpx.MockTransport(reply)))
    return c,cfg,user,redirects


def test_naver_email_optional_pkce(provider):
    c,_,_,_=provider
    assert c.get('/api/auth/providers').json()=={'google':True,'custom:naver':True}
    r=c.post('/api/auth/social',json={'provider':naver.PROVIDER,'keep':True})
    params=parse_qs(urlsplit(r.json()['url']).query)
    assert params['provider']==['custom:naver'] and params['code_challenge_method']==['s256']
    assert params['redirect_to']==[s.ORIGIN+'/'] and 'code_verifier' not in params
    r=c.post('/api/auth/exchange',json={'code':'example'})
    assert login_method(c)=='naver'
    assert r.json()['user']['naver'] and r.json()['user']['email'] is None
    assert 'hidden' not in r.text and '외부닉' not in r.text and 'HttpOnly' in r.headers['set-cookie']
    assert c.get('/api/auth/session').json()['user']['id']==uid
    assert c.post('/api/auth/exchange',json={'code':'example'}).status_code==400
    assert c.delete('/api/auth/naver').status_code==409


@pytest.mark.parametrize('change',[{'enabled':False},{'issuer':'https://invalid.example'},
                                  {'provider_type':'oauth2'},{'email_optional':False}])
def test_incomplete_config(provider,change):
    c,cfg,_,_=provider
    cfg.update(change)
    assert c.get('/api/auth/providers').json()=={'google':True,'custom:naver':False}
    assert c.post('/api/auth/social',json={'provider':'custom:naver'}).status_code==503
    assert not c.cookies.get(s.FLOW)


def test_link_unlink(provider):
    c,_,user,redirects=provider
    assert c.get('/api/auth/naver').status_code==401
    user.update(email=login['email'],email_confirmed_at='yes',identities=[{'provider':'email'}])
    assert c.post('/api/auth/login',json=login).is_success
    assert not c.get('/api/auth/naver').json()['connected']
    assert c.post('/api/auth/naver').is_success
    user['identities'].append(dict(provider=naver.PROVIDER,identity_id=uid))
    assert c.post('/api/auth/exchange',json={'code':'example'}).json()['user']['id']==uid
    assert login_method(c)=='email'
    assert c.get('/api/auth/naver').json()==dict(connected=True,can_unlink=True)
    assert c.delete('/api/auth/naver').is_success
    redirects['url']='https://nid.naver.com.example.invalid/oauth2/authorize?state=test'
    assert c.post('/api/auth/naver').status_code==502


def test_missing_identity(provider):
    c,_,user,_=provider
    user['identities']=[]
    c.post('/api/auth/social',json={'provider':naver.PROVIDER})
    assert c.post('/api/auth/exchange',json={'code':'mismatch'}).status_code==403
    assert not c.cookies.get(s.COOKIE)


def test_redirect_check(env):
    url=naver.ISSUER+'/oauth2/authorize?'+urlencode(dict(scope='openid',response_type='code',
        client_id='sample',state='example',redirect_uri=s.BASE+'/auth/v1/callback'))
    assert valid_redirect(url)
    assert not valid_redirect(url.replace('openid','profile'))
    assert not valid_redirect(url.replace('callback','other'))
