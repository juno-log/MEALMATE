import streamlit as st
from common import S, go
from views.places import directions, write_review


def show():
    if not S.get("decided") or not S.get("place"):
        go("home")
    row = S.place
    with st.container(key="done", border=True):
        st.success("식당 선택을 저장했어요.")
        st.header(row["name"] + "으로 결정했어요!")
        st.text(row["address"])
        st.caption(S.dish + " · Google Maps")
        st.link_button(
            "Google Maps 길찾기", directions(row), type="primary", width="stretch"
        )
        write_review()
        if st.button("다른 메뉴 추천받기", width="stretch"):
            go("chat", decided=False, place=None, results=None)
