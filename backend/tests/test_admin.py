from test_sessions import env, login, uid
from app.routers import admin as a
from app import sessions as s

other='22222222-2222-4222-8222-222222222222'

def test_guard(env):
    c,_,_=env
    assert c.get('/admin',follow_redirects=False).status_code==303
    assert c.get('/api/admin/me').status_code==401
    c.post('/api/auth/login',json=login)
    assert c.get('/admin').status_code==403
    assert c.get('/api/admin/users').status_code==403

def setup(env,monkeypatch,role):
    c,db,calls=env
    c.post('/api/auth/login',json=login)
    monkeypatch.setattr(a,'owner_id',lambda: uid if role=='SUPER_ADMIN' else other)
    row=dict(id=uid,email_confirmed_at='yes',user_metadata={'meal_manager':True},
             app_metadata={'meal_manager':role=='MANAGER'})
    monkeypatch.setattr(s,'upstream',lambda method,path,*args,**kw:row if path.endswith('/user') else role in ('ADMIN','SUPER_ADMIN'))
    return c,db

def test_catalog(env,monkeypatch):
    c,_=setup(env,monkeypatch,'MANAGER')
    assert c.get('/admin',follow_redirects=False).status_code==303
    assert c.get('/admin/users').status_code==403
    assert c.get('/api/admin/logs').status_code==403
    url='/api/admin/catalog/menus'
    dish=dict(name='김치전',category='한식',style='가볍게',tags=['매콤'],active=True)
    assert c.put(url,json=dish,headers={'Origin':'https://another.invalid'}).status_code==403
    assert c.put(url,json=dish).status_code==200
    assert c.put(url,json=dish).status_code==409
    assert c.put(url,json=dict(dish,image='javascript:bad')).status_code==422
    assert c.post('/api/recommend',json={'message':'김치전'}).json()[0]['name']=='김치전'
    new=c.get(url).json()[-1]
    assert c.delete(url+'/'+str(new['id'])).status_code==200

def test_forged_role(env,monkeypatch):
    c,_=setup(env,monkeypatch,'USER')
    assert c.get('/api/admin/me').status_code==403

def test_owner(env,monkeypatch):
    c,db=setup(env,monkeypatch,'SUPER_ADMIN')
    assert c.get('/api/admin/me').json()['role']=='SUPER_ADMIN'
    assert c.post('/api/admin/users/'+uid,json={'action':'USER'}).status_code==403
    requests=[]
    def service(method,path,params=None,body=None,prefer=None):
        requests.append((method,path,body))
        if path==a.AUTH:return {'users':[]}
        if path.endswith('/'+other):return {'id':other,'email_confirmed_at':'yes'}
        return []
    monkeypatch.setattr(a,'service',service)
    for cmd in ['suspend','restore','logout','MANAGER','ADMIN']:
        db.set(s.generation(other),'active')
        assert c.post('/api/admin/users/'+other,json={'action':cmd}).status_code==200
        assert not db.exists(s.generation(other))
    assert ('PUT',a.AUTH+'/'+other,{'ban_duration':'720h'}) in requests
    assert ('POST',a.TABLE+'meal_admins',{'user_id':other}) in requests
    assert len(c.get('/api/admin/logs').json())==5
    assert c.get('/api/admin/system').json()['redis']
    assert c.get('/api/admin/summary').status_code==200

def test_admin_limits(env,monkeypatch):
    c,_=setup(env,monkeypatch,'ADMIN')
    monkeypatch.setattr(a,'owner_id',lambda: '')
    monkeypatch.setattr(a,'get_user',lambda x:{'id':x})
    monkeypatch.setattr(a,'service',lambda *args,**kwargs:[])
    assert c.post('/api/admin/users/'+other,json={'action':'ADMIN'}).status_code==403
    assert c.post('/api/admin/users/'+other,json={'action':'SUPER_ADMIN'}).status_code==422

def test_moderation(env,monkeypatch):
    c,_=setup(env,monkeypatch,'MANAGER')
    calls=[]
    def mock(*args):
        calls.append(args)
        return [{'owner_id':other}]
    monkeypatch.setattr(a,'service',mock)
    assert c.post('/api/reviews/'+other+'/report',params={'reason':'광고'}).status_code==200
    assert a.ops.flags()[other]=='광고'
    assert c.post('/api/admin/reviews/'+other+'/hide').status_code==200
    assert calls[-1][2]['published']=='eq.true'
    assert calls[-1][3]=={'published':False}
    assert not a.ops.flags()
 
def test_transfer(env,monkeypatch):
    c,db=setup(env,monkeypatch,'SUPER_ADMIN')
    path='/api/admin/users/'+other+'/transfer'
    payload=dict(email='admin@example.invalid',confirm='위임')
    calls=[]
    def service(method,path,params=None,body=None,prefer=None):
        if path.startswith(a.AUTH):
            return dict(id=path.split('/')[-1],email=payload['email'],email_confirmed_at='ok')
        if path.endswith('meal_admins'):
            return [{'user_id':other}]
        calls.append(body)
        return other
    monkeypatch.setattr(a,'service',service)
    db.set(s.generation(other),'existing')
    assert c.post(path,json=dict(payload,confirm='')).status_code==422
    assert c.post(path.replace(other,uid),json=payload).status_code==409
    assert c.post(path,json=dict(payload,email='wrong')).status_code==409
    assert not calls and db.exists(s.generation(other))
    import time
    with monkeypatch.context() as m:
        now = time.time()
        m.setattr(time, 'time', lambda: now+605)
        assert c.post(path,json=payload).status_code==403
    assert not calls and db.exists(s.generation(other))
    assert c.post(path,json=payload).status_code==200
    assert calls==[dict(expected=uid,successor=other,confirmed_email=payload['email'])]
    assert not db.exists(s.generation(other),s.generation(uid))
    assert c.get('/api/admin/me').status_code==401


def test_only_owner_can_transfer(env,monkeypatch):
    c,_=setup(env,monkeypatch,'ADMIN')
    r=c.post('/api/admin/users/'+uid+'/transfer',json=dict(email='a@b',confirm='위임'))
    assert r.status_code==403


def test_map_usage_is_read_only(env, monkeypatch):
    from app import google_maps_client as maps

    client, db = setup(env, monkeypatch, "ADMIN")
    monkeypatch.setattr(a, "users", lambda: [])
    monkeypatch.setenv("GOOGLE_MAPS_STATIC_LIMIT", "10")
    key = "meal:google:v1:static"
    now = db.time()[0]
    db.zadd(key, {"expired": now - maps.WINDOW, "recent": now})
    for path in ("summary", "system"):
        info = client.get("/api/admin/" + path).json()["maps"]
        assert info["limits"]["static"] == {"used": 1, "limit": 10}
    assert db.zcard(key) == 2


def test_manager_summary_has_no_map_usage(env, monkeypatch):
    client, _ = setup(env, monkeypatch, "MANAGER")
    assert "maps" not in client.get("/api/admin/summary").json()
    assert client.get("/api/admin/system").status_code == 403
