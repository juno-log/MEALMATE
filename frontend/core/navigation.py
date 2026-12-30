import streamlit as st
from common import S, go


def header():
    with st.container(horizontal=True, vertical_alignment="center", key="brand"):
        if st.button("MEALMATE", key="brand_home", type="tertiary"):
            go("home")
        st.html('<small class="brand_tagline">오늘 뭐 먹지?</small>')
    account_label = "내 정보" if S.user else "로그인"
    current = (
        "chat"
        if S.view in ("places", "detail", "decision", "chat")
        else ("home" if S.view == "home" else "account")
    )
    with st.container(key="tabs"):
        for col, (page, text) in zip(
            st.columns(3),
            [("home", "홈"), ("chat", "메뉴 추천"), ("account", account_label)],
        ):
            if col.button(
                text,
                type="primary" if page == current else "secondary",
                width="stretch",
                key="tab_" + page,
            ):
                if page == "chat" and not S.get("answer"):
                    go(
                        "home",
                        flash="식사 스타일과 음식 종류를 고른 뒤 추천받기를 눌러주세요.",
                    )
                if page == "account" and not S.user:
                    go("account", account_mode="로그인")
                go(page)
