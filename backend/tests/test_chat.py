from test_sessions import env,login
from app.services import chat
from app import ai_providers as provider
import pytest
import httpx
from redis import RedisError

@pytest.fixture
def bot(env,monkeypatch):
    c,db,calls=env
    monkeypatch.setattr(chat,'ENABLED',True)
    monkeypatch.setattr(chat,'PRIMARY','gemini')
    monkeypatch.setattr(chat,'FALLBACK',True)
    monkeypatch.setattr(provider,'CONFIRMED',True)
    monkeypatch.setattr(provider,'KEY','test-only')
    monkeypatch.setenv('AI_GUEST_DAILY_LIMIT','3')
    monkeypatch.setenv('AI_MEMBER_DAILY_LIMIT','20')
    monkeypatch.setenv('AI_ALLOW_PAID','false')
    requests=[]
    def response(source):
        def call(prompt):
            requests.append((source,prompt))
            return '{"ids":[0,1,2],"reason":"맛있는 한 끼예요."}'
        return call
    monkeypatch.setattr(provider,'gemini',response('gemini'))
    monkeypatch.setattr(provider,'ollama',response('ollama'))
    return c,db,requests

def send(c,**kw):
    r=c.post('/api/chat',json=kw)
    assert r.status_code==200,r.text
    assert 'no-store' in r.headers['cache-control']
    return r.json()

def test_chat_memory_cache_and_limits(bot):
    c,db,calls=bot
    first=send(c,action='start',message='국물')
    assert first['source']=='gemini'
    assert send(c,action='start',message='국물')['cached']
    assert len(calls)==1
    second=send(c,action='again')
    assert '국물' in calls[-1][1]
    assert not {r['name'] for r in first['dishes']}&{r['name'] for r in second['dishes']}
    assert send(c,message='일식')['source']=='gemini'
    assert send(c,message='중식')['source']=='rules'
    assert len(calls)==3
    assert 0<db.ttl(db.keys(chat.PREFIX+'history:*')[0])<=chat.TTL

def test_local_only_and_new_session(bot):
    c,db,calls=bot
    send(c,local_only=True,message='냉면')
    send(c,message='기타')
    assert [x[0] for x in calls]==['ollama','ollama']
    c.post('/api/auth/login',json=login)
    send(c,message='한식')
    assert calls[-1][0]=='gemini'
    assert '기타' not in calls[-1][1] and login['email'] not in calls[-1][1]

def test_fallback(bot,monkeypatch):
    c,db,calls=bot
    def timeout(*a):raise httpx.ReadTimeout('offline')
    monkeypatch.setattr(provider,'gemini',timeout)
    assert send(c,message='매운 국물')['source']=='ollama'
    monkeypatch.setattr(provider,'ollama',lambda prompt:'{"ids":[99],"reason":"잘못된 답변"}')
    assert send(c,message='가볍게')['source']=='rules'
    assert int(db.get(db.keys(chat.PREFIX+'limit:*')[0]))==1
    monkeypatch.setattr(db,'incr',lambda *a:(_ for _ in ()).throw(RedisError()))
    assert send(c)['source']=='rules'

def test_guard(bot,monkeypatch):
    c,_,calls=bot
    assert c.post('/api/chat',json={},headers={'origin':'https://other.invalid'}).status_code==403
    assert c.post('/api/chat',json={'message':'me@example.invalid'}).status_code==422
    assert c.post('/api/chat',json={'model':'custom'}).status_code==422
    assert not calls
    monkeypatch.setattr(provider,'CONFIRMED',False)
    assert send(c)['source']=='ollama'

def test_profile_and_avoid(bot,monkeypatch):
    c,_,calls=bot
    c.post('/api/auth/login',json=login)
    monkeypatch.setattr(chat.s,'upstream',lambda *a,**kw:[{'likes':'갈비탕','dislikes':'돼지국밥'}])
    r=send(c,message='한식 중에 비빔밥 말고')
    assert r['dishes'][0]['name']=='갈비탕'
    assert all(d['name'] not in ['비빔밥','돼지국밥'] for d in r['dishes'])
    assert '돼지국밥' not in calls[0][1]


def test_quota_response_pauses_gemini(bot,monkeypatch):
    c,db,calls=bot
    def rate_limited(prompt):
        calls.append(('limited',prompt))
        res=httpx.Response(429,request=httpx.Request('POST','https://example.invalid'))
        res.raise_for_status()
    monkeypatch.setattr(provider,'gemini',rate_limited)
    assert send(c,action='start',message='국물')['source']=='ollama'
    assert send(c,action='again')['source']=='ollama'
    assert [item[0] for item in calls]==['limited','ollama','ollama']
    assert db.ttl(chat.PREFIX+'pause:gemini')>0


def test_no_automatic_paid_route(bot,monkeypatch):
    c,_,calls=bot
    monkeypatch.setenv('AI_ALLOW_PAID','true')
    assert send(c)['source']=='ollama'
    assert all(source=='ollama' for source,_ in calls)
    monkeypatch.setattr(chat,'ENABLED',False)
    assert send(c,action='start',message='매운 분식')['dishes'][0]['name']=='떡볶이'


def test_guest_isolation_and_seen_items(bot):
    c,db,calls=bot
    send(c,action='start',message='한식으로 부탁해')
    c.cookies.clear()
    send(c,action='ask',message='다른 거')
    assert '한식으로 부탁해' not in calls[-1][1]
    assert len(db.keys(chat.PREFIX+'history:*'))==2


def test_short_or_mismatched_reason(bot,monkeypatch):
    for reason in ['돼지국밥','다른 메뉴의 튀김 설명입니다']:
        monkeypatch.setattr(provider,'ollama',lambda prompt:'{"ids":[0],"reason":"'+reason+'"}')
        result=provider.select('ollama',[],[{'name':'돼지국밥','tags':['국물'],'style':'든든하게'}])
        assert '돼지국밥' in result['reason'] and '국물' in result['reason']


def test_direct_selection_skips_ai(bot):
    c,db,calls=bot
    first=send(c,action='start',message='한식')
    second=send(c,message='두 번째로 할래')
    assert second['dishes'][0]['name']==first['dishes'][1]['name']
    assert len(calls)==1
    assert int(db.get(db.keys(chat.PREFIX+'limit:*')[0]))==1
