from streamlit.testing.v1 import AppTest
import httpx


def app():
    return AppTest.from_file("../streamlit_app.py", default_timeout=15)


def test_home_and_account(monkeypatch):
    def request(method, url, **kw):
        assert url.endswith("/auth/providers")
        return httpx.Response(
            200,
            request=httpx.Request(method, url),
            json={"google": True, "custom:naver": True},
        )

    monkeypatch.setattr(httpx, "request", request)
    t = app().run()
    assert not t.exception and "한 끼" in t.title[0].value
    assert t.button(key="tab_account").label == "로그인"
    t.button(key="tab_account").click().run()
    t.radio(key="account_mode").set_value("회원가입").run()
    t.button(key="tab_account").click().run()
    assert t.radio(key="account_mode").value == "로그인"
    t.button(key="brand_home").click().run()
    assert not t.exception and t.session_state["view"] == "home"
    t.button(key="tab_account").click().run()
    assert not t.exception and t.header[0].value == "로그인"


def test_chat_to_places(monkeypatch):
    def request(method, url, **kw):
        assert url.endswith("/chat") and kw["json"]["action"] == "start"
        return httpx.Response(
            200,
            request=httpx.Request(method, url),
            json={
                "source": "rules",
                "dishes": [
                    {
                        "name": "갈비탕",
                        "style": "든든하게",
                        "category": "한식",
                        "tags": [],
                    }
                ],
            },
        )

    monkeypatch.setattr(httpx, "request", request)
    t = app().run()
    next(b for b in t.button if b.label == "메뉴 추천받기").click().run()
    assert not t.exception and t.session_state["view"] == "chat"
    next(b for b in t.button if b.label == "맛집 찾아보기").click().run()
    assert not t.exception and t.session_state["view"] == "places"


def test_member_navigation():
    t = AppTest.from_string("""
from common import S
from core.navigation import header
if "view" not in S:
    S.view = "places"
    S.user = {"id": "member"}
header()
""").run()
    assert t.button(key="tab_account").label == "내 정보"
    t.button(key="tab_account").click().run()
    assert t.session_state["view"] == "account"
    t.button(key="brand_home").click().run()
    assert not t.exception and t.session_state["view"] == "home"
    assert t.session_state["user"]["id"] == "member"
