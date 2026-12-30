import streamlit as st
from common import S, go, api, COOKIE
from views import meals, account, admin, places, decision
from core.navigation import header
from common import ROOT

st.set_page_config(page_title="MEALMATE | 오늘의 한 끼", page_icon="🍲", layout="wide")
st.html(ROOT / "styles" / "theme.css")
if "view" not in S:
    S.view = st.query_params.get("view", "home")
    S.section = st.query_params.get("section", "summary")
    if st.query_params.get("error"):
        st.warning("인증이 취소되었거나 만료됐어요.")
    st.query_params.clear()
if COOKIE in st.context.cookies.to_dict():
    S.user = api("auth/session").get("user")
else:
    S.user = None
if not S.user:
    for key in ("profile", "personal", "edit_review"):
        S.pop(key, None)
header()
if "flash" in S:
    st.success(S.pop("flash"))
routes = {
    "home": meals.home,
    "chat": meals.chat,
    "places": places.show,
    "detail": places.show,
    "decision": decision.show,
    "account": account.account,
    "recovery": account.recovery,
    "review": account.review,
    "admin": admin.show,
}
routes.get(S.view, meals.home)()
