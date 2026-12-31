from app import sessions
from test_sessions import env,login,login_method
from test_google import google


def test_callback_sets_browser_cookie(google):
    client,_=google
    client.post('/api/auth/social',json={'provider':'google','keep':True})
    r=client.get('/?code=example',follow_redirects=False)
    assert r.status_code==303 and r.headers['location']==sessions.FRONTEND+'/?view=account'
    assert 'HttpOnly' in r.headers['set-cookie'] and login_method(client)=='google'
    assert client.get('/?code=example',follow_redirects=False).status_code==400


def test_streamlit_origin(env):
    c,_,_=env
    h={'Origin':sessions.FRONTEND,'Sec-Fetch-Site':'same-site'}
    response=c.post('/api/auth/login',json=login,headers=h)
    assert response.status_code==200 and response.headers['access-control-allow-origin']==sessions.FRONTEND
    assert response.headers['access-control-allow-credentials']=='true'
    assert c.get('/api/auth/session').json()['user']
    assert c.post('/api/auth/login',json=login,headers={'Origin':'http://localhost:9999'}).status_code==403
    assert c.post('/api/auth/logout',headers=h).is_success
    assert not c.get('/api/auth/session').json()['user']
