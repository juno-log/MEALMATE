import httpx
from test_ui import app


def test_choose_and_retry(monkeypatch):
    calls = []

    def request(method, url, **kw):
        path = url.split("/api/")[1]
        calls.append(path)
        code = 200
        if path == "chat":
            data = {
                "source": "rules",
                "dishes": [
                    dict(name="돼지국밥", category="한식", style="든든하게", tags=[])
                ],
            }
        elif path == "places":
            data = dict(
                search_id="x" * 32,
                places=[
                    dict(
                        id=str(i),
                        name=f"국밥집{i}",
                        address="서울",
                        reason="메뉴 일치",
                        minutes=10 + i,
                        meters=100,
                        availability="판매 확인",
                        confirmed=True,
                        google_id=str(i),
                        count=2,
                        review_key=str(i),
                    )
                    for i in range(5)
                ],
            )
        elif path == "places/decision":
            assert kw["json"]["place"] == "4"
            if calls.count(path) == 1:
                code = 503
                data = {"detail": "저장 실패"}
            else:
                data = {"saved": True}
        else:
            raise AssertionError(path)
        return httpx.Response(code, request=httpx.Request(method, url), json=data)

    monkeypatch.setattr(httpx, "request", request)
    t = app().run()

    def click(label):
        next(b for b in t.button if b.label == label).click().run()
        assert not t.exception

    for label in ["메뉴 추천받기", "맛집 찾아보기"]:
        click(label)
    next(v for v in t.text_input if v.label == "출발지").set_value("독산역")
    click("맛집 찾기")
    assert len([b for b in t.button if "국밥집" in b.label]) == 3
    click("나머지 2곳 더보기")
    t.button(key="pick_4").click().run()
    click("여기로 결정")
    assert t.warning and t.session_state["view"] == "detail"
    click("여기로 결정")
    assert t.session_state["view"] == "decision"
    assert calls.count("places") == 1 and "places/map" not in calls


def test_gps_then_manual_origin(monkeypatch):
    from types import SimpleNamespace
    from views import places

    point = {"x": 126.91, "y": 37.48}
    events = iter([point, None, None, None])
    sent = []

    def location(**kwargs):
        assert kwargs["key"] == "gps_widget"
        return SimpleNamespace(point=next(events))

    monkeypatch.setattr(places, "browser", location)
    monkeypatch.setattr(places, "search", sent.append)
    t = app()
    t.session_state["view"] = "places"
    t.session_state["dish"] = "짬뽕"
    t.session_state["station"] = "서울역"
    t.run()
    assert not t.exception and t.text_input(key="departure_1").value == ""
    for origin in ["", "독산역", ""]:
        t.text_input(key="departure_1").set_value(origin)
        next(b for b in t.button if b.label == "맛집 찾기").click().run()
        assert not t.exception
        assert sent[-1]["origin"] == origin
        assert sent[-1]["point"] == (None if origin else point)
