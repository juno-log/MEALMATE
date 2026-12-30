from fastapi.testclient import TestClient
from redis import RedisError

from app import main

client = TestClient(main.app)
filters = dict(platform="네이버", minutes="30", mode="버스", sort="rating")


def test_home():
    assert client.get("/",follow_redirects=False).headers["location"]==main.sessions.FRONTEND+"/"
    assert client.get("/health").json()["service"]=="MEALMATE"


def test_recommend():
    data = {"category": "한식", "style": "든든하게"}
    rows = client.post("/api/recommend", json=data).json()
    assert all(r["category"] == "한식" and r["style"] == "든든하게" for r in rows)
    assert client.post("/api/recommend", json=dict(data, turn=1)).json()[0] == rows[1]


def test_message():
    res = client.post("/api/recommend", json={"message": "매운 분식"})
    assert res.json()[0]["name"] == "떡볶이"


def test_validation():
    assert client.post("/api/recommend", json={"turn": -1}).status_code == 422
    assert client.get("/api/places", params=dict(filters, mode="차")).status_code == 422


def test_places(monkeypatch):
    monkeypatch.setattr(main, "cache", None)
    assert client.get("/api/places", params=dict(filters, minutes=10)).json() == []
    rows = client.get("/api/places", params=dict(filters, minutes=20)).json()
    assert len(rows) == 2 and rows[0]["rating"] > rows[1]["rating"]


def test_cache_offline(monkeypatch):
    class Offline:
        def fail(self, *args):
            raise RedisError()
        get = setex = fail

    monkeypatch.setattr(main, "cache", Offline())
    assert len(client.get("/api/places", params=filters).json()) == 3


def test_no_public_config():
    assert client.get("/api/config").status_code == 404
    assert "supabase.js" not in client.get("/",follow_redirects=False).text

def test_private_headers():
    assert 'no-store' in client.get('/api/auth/session').headers['cache-control']


def test_response_counts_once(monkeypatch):
    events=[]
    monkeypatch.setattr(main.ops,'telemetry',lambda op,**payload: events.append(payload.get('event')))
    assert client.post('/api/recommend',json={'message':'한식'}).status_code==200
    assert sorted(events)==['api','recommend']
    assert main.ops.pending_counts.get() is None
