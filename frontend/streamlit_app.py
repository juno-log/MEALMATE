import streamlit as st
from common import S, go, api, COOKIE
from views import meals, account, admin

st.set_page_config(page_title="MEALMATE | 오늘의 한 끼", page_icon="🍲", layout="wide")
st.html("""<style>
.stMainBlockContainer{max-width:1120px;padding-top:3.4rem;padding-bottom:5rem}
.stButton button,.stLinkButton a,.stFormSubmitButton button{min-height:46px;border-radius:14px;white-space:normal}
[data-testid=stImage] img{border-radius:18px}
@media(max-width:800px){
.stMainBlockContainer{padding:3rem 1rem 6rem}
[data-testid=stHorizontalBlock]{flex-wrap:wrap;gap:0.55rem}
[data-testid=stColumn]{flex:1 1 100%!important;min-width:0!important}
.st-key-tabs{position:fixed;bottom:0;left:0;right:0;padding:.5rem 1rem calc(.5rem + env(safe-area-inset-bottom));background:#fffaf3;z-index:999}
.st-key-tabs [data-testid=stHorizontalBlock]{flex-wrap:nowrap}
.st-key-tabs [data-testid=stColumn]{flex:1 1 0!important}
.st-key-tabs button{padding:.25rem;font-size:.85rem}
}</style>""")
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
st.markdown("### :orange[MEALMATE]")
with st.container(key="tabs"):
    for col, (page, text) in zip(
        st.columns(3), [("home", "홈"), ("chat", "메뉴 추천"), ("account", "내 정보")]
    ):
        if col.button(
            text,
            type="primary" if page == S.view else "secondary",
            width="stretch",
            key="tab_" + page,
        ):
            go(page if page != "chat" or S.get("answer") else "home")
if "flash" in S:
    st.success(S.pop("flash"))
routes = {
    "home": meals.home,
    "chat": meals.chat,
    "places": meals.places,
    "detail": meals.detail,
    "account": account.account,
    "recovery": account.recovery,
    "review": account.review,
    "admin": admin.show,
}
routes.get(S.view, meals.home)()
