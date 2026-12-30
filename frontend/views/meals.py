import streamlit as st
from common import S, go, api
from components.food import artwork, picture

CATEGORIES = ["전체", "한식", "중식", "일식", "양식", "아시안", "분식"]


def ask(action, message=""):
    with st.spinner("메뉴를 고르고 있어요…"):
        answer = api("chat", "POST", dict(S.choice, action=action, message=message))
    history = [] if action == "start" else S.history
    history.append(
        (
            message or ("다른 메뉴 추천" if action == "again" else "오늘의 한 끼 추천"),
            answer["dishes"][0]["name"],
            answer.get("reason"),
        )
    )
    go("chat", answer=answer, history=history[-5:], selected=0, results=None)


def home():
    left, right = st.columns([1, 1.1], gap="large")
    with left, st.container(key="hero"):
        artwork()
    with right, st.container(border=True, key="preferences"):
        st.title("오늘은 어떤 한 끼가 좋을까요?")
        st.caption("로그인 없이 바로 시작할 수 있어요.")
        style = st.segmented_control(
            "오늘의 식사 스타일",
            ["자동", "가볍게", "든든하게"],
            default=S.get("choice", {}).get("style", "자동"),
        )
        category = st.pills(
            "음식 종류", CATEGORIES, default=S.get("choice", {}).get("category", "전체")
        )
        wish = st.text_input(
            "오늘 당기는 음식",
            placeholder="비가 와서 얼큰한 국물이 먹고 싶어",
            max_chars=200,
            value=S.get("wish", ""),
        )
        if st.button("메뉴 추천받기", type="primary", width="stretch"):
            S.wish = wish
            S.choice = dict(style=style or "자동", category=category or "전체")
            ask("start", wish)


def chat():
    if not S.get("answer"):
        go("home")
    a = S.answer
    left, right = st.columns(2)
    with left, st.container(border=True):
        st.header("AI와 메뉴 고르기")
        st.caption(a["source"] + ("  /  캐시" if a.get("cached") else ""))
        if len(S.history) > 2:
            with st.expander("이전 대화 보기"):
                for question, menu, reason in S.history[:-2]:
                    st.text(question)
                    st.text(menu + " · " + (reason or ""))
        for q, d, why in S.history[-2:]:
            st.chat_message("user").text(q)
            with st.chat_message("assistant"):
                st.text(f"오늘은 {d} 어때요?")
                if why:
                    st.text(why)
        if a.get("note"):
            st.info(a["note"])
        with st.container(horizontal=True):
            for label in ["맵지 않게", "국물 위주로", "첫 번째 빼고"]:
                if st.button(label):
                    ask("ask", label)
        if msg := st.chat_input("취향을 더 알려주세요", max_chars=200):
            ask("ask", msg)
        if st.button("새 대화"):
            go("home", answer=None, history=[], wish="", choice={})
    with right, st.container(border=True, key="dish_card"):
        opts = a["dishes"]
        with st.container(horizontal=True):
            for i, row in enumerate(opts):
                if st.button(
                    row["name"],
                    key=f"dish{i}",
                    type="primary" if i == S.selected else "secondary",
                ):
                    go("chat", selected=i, results=None)
        dish = opts[S.selected]
        picture(dish)
        st.header(dish["name"])
        st.caption(" / ".join([dish["category"], dish["style"], *dish["tags"]]))
        st.caption("알레르기 유발 재료는 식당에 직접 확인하세요.")
        if st.button("맛집 찾아보기", type="primary", width="stretch"):
            go(
                "places",
                dish=dish["name"],
                results=None,
                candidates=[],
                gps_point=None,
                place=None,
                decided=False,
                filters={},
                show_all=False,
                query="",
                verified=False,
            )
        if st.button("다시 추천", width="stretch"):
            ask("again")
