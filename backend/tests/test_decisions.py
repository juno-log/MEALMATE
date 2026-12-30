import json
from app import sessions as s
from test_restaurants import search, request
from test_sessions import env, login


def test_guest_decision(search):
    c, _ = search
    result = c.post("/api/places", json=request).json()
    (row,) = result["places"]
    body = {"search_id": result["search_id"], "place": row["review_key"]}
    url = "/api/places/decision"
    assert c.post(url, json=dict(body, place="google:g" + "a" * 64)).status_code == 403
    for _ in range(2):
        assert c.post(url, json=body).json() == {"saved": True}
    key = s.PREFIX + "decision:" + body["search_id"]
    assert 0 < s.store.ttl(key) <= 30 * 86400
    data = json.loads(s.store.get(key))
    assert data["owner"].startswith("guest:") and data["place"] == row["review_key"]
    assert not {"address", "origin", "point", "name"} & data.keys()
    c.cookies.clear()
    assert c.post(url, json=body).status_code == 403
    s.store.delete(s.PREFIX + "offer:" + body["search_id"])
    assert c.post(url, json=body).status_code == 410


def test_member_decision(search, monkeypatch):
    c, _ = search
    monkeypatch.setattr(s, "preferences", lambda user: {})
    assert c.post("/api/auth/login", json=login).is_success
    result = c.post("/api/places", json=request).json()
    body = {
        "search_id": result["search_id"],
        "place": result["places"][0]["review_key"],
    }
    assert c.post("/api/places/decision", json=body).is_success
    key = s.PREFIX + "decision:" + body["search_id"]
    assert json.loads(s.store.get(key))["owner"].startswith("member:")


def test_one_result_per_search(search):
    client, _ = search
    response = client.post("/api/places", json=request).json()
    sid = response["search_id"]
    key = s.PREFIX + "offer:" + sid
    offer = json.loads(s.store.get(key))
    other = "google:g" + "c" * 64
    offer["places"].append(other)
    s.store.set(key, json.dumps(offer), ex=1800)
    url = "/api/places/decision"
    assert client.post(
        url, json=dict(search_id=sid, place=offer["places"][0])
    ).is_success
    assert client.post(url, json=dict(search_id=sid, place=other)).status_code == 409
    from app import operations

    today = operations.totals()["daily"][-1]
    assert today["place_selected"] == 1 and today["place_found"] == 1
