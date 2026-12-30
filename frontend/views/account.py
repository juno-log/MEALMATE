import streamlit as st
from common import S, api, go, photo, auth_form


def recovery():
    if not S.user:
        go("account")
    st.header("새 비밀번호 설정")
    auth_form("password")


def account():
    if not S.user:
        with st.container(key="sign_in", border=True):
            sign_in()
        return
    member_view()


def sign_in():
    st.header("로그인")
    st.caption("취향을 저장하고 다녀온 식당의 리뷰를 남겨보세요.")
    if S.get("writing"):
        st.info("리뷰 작성에는 로그인이 필요해요.")
    chosen = st.radio(
        "계정 메뉴",
        ["로그인", "회원가입", "인증 메일 / 비밀번호 찾기"],
        key="account_mode",
        horizontal=True,
    )
    if chosen == "로그인":
        providers = api("auth/providers", soft=True) or {}
        auth_form(
            "login",
            google=providers.get("google"),
            naver=providers.get("custom:naver"),
        )
        st.caption("기존 회원은 먼저 로그인한 후 내 정보에서 소셜 계정을 연결하세요.")
    elif chosen == "회원가입":
        auth_form("signup")
    else:
        auth_form("mail")
    return


def member_view():
    member = api("profile")
    profile = member or {}
    st.header(profile.get("nickname") or "프로필 완성하기")
    with st.container(border=True):
        st.text(S.user.get("email") or "소셜 로그인")
        st.caption("기본 출발지 · " + (profile.get("station") or "미설정"))
        st.text("좋아하는 음식  " + (profile.get("likes") or "미설정"))
        st.text("피하는 음식  " + (profile.get("dislikes") or "미설정"))
    if st.button("로그아웃"):
        api("auth/logout", "POST")
        S.clear()
        go("home", flash="로그아웃했습니다.")
    with st.expander("내 정보 수정", expanded=not member):
        nickname = st.text_input(
            "닉네임",
            profile.get("nickname")
            or S.user.get("user_metadata", {}).get("nickname")
            or "",
            max_chars=16,
        )
        if st.button("중복 확인"):
            st.info(
                "사용 가능"
                if api("auth/nickname", params={"nickname": nickname})
                else "이미 사용 중입니다."
            )
        likes = st.text_input("좋아하는 음식", profile.get("likes", ""), max_chars=100)
        dislikes = st.text_input(
            "기피 음식", profile.get("dislikes", ""), max_chars=100
        )
        station = st.text_input("출발역", profile.get("station", ""), max_chars=50)
        avatar = photo(
            "프로필 사진", profile.get("avatar", ""), identity=S.user.get("id")
        )
        if (
            not member
            and S.user.get("google")
            and st.checkbox("Google 프로필 사진 가져오기")
        ):
            raw = api("auth/google/photo", binary=True)
            if raw:
                avatar = raw
                st.image(raw, width=96)
        if st.button("프로필 저장", type="primary"):
            api(
                "profile",
                "PATCH" if member else "POST",
                dict(
                    nickname=nickname,
                    likes=likes,
                    dislikes=dislikes,
                    station=station,
                    avatar=avatar,
                ),
            )
            S.station = station
            go(
                "review" if S.get("writing") and S.get("place") else "account",
                flash="저장했습니다.",
            )
    if not member:
        return
    if api("profile/admin", soft=True) and st.button("운영 센터 열기"):
        go("admin")
    with st.expander("계정 연결 및 보안"):
        if st.checkbox("연결 상태 조회"):
            for provider, label in [("google", "Google"), ("naver", "네이버")]:
                st.subheader(label)
                state = api("auth/" + provider, soft=True)
                if not state:
                    continue
                if state["connected"]:
                    if st.button(
                        label + " 연결 해제", disabled=not state["can_unlink"]
                    ):
                        api("auth/" + provider, "DELETE")
                        st.rerun()
                else:
                    auth_form("link_" + provider)
        if st.button("비밀번호 변경"):
            go("recovery")
        if st.button("모든 기기 로그아웃"):
            api("auth/logout", "POST", params={"everyone": True})
            S.clear()
            go("home")
        confirm = st.text_input("영구 탈퇴하려면 탈퇴 입력")
        if st.button("회원탈퇴", disabled=confirm != "탈퇴"):
            api("auth/account", "DELETE")
            S.clear()
            go("home")
    rows = api("reviews")
    st.subheader(f"내 리뷰 {len(rows)}건")
    for row in rows:
        with st.container(border=True):
            st.text(review_label(row))
            st.caption(
                f"{row['rating']}점 / " + ("공개" if row["published"] else "비공개")
            )
            st.text(row["body"])
            if st.button("수정", key="edit" + row["id"]):
                go("review", edit_review=row)
            if st.checkbox("삭제 확인", key="confirm" + row["id"]) and st.button(
                "영구 삭제", key="del" + row["id"]
            ):
                api("reviews/" + row["id"], "DELETE")
                st.rerun()


def review_label(row):
    value = row["place"]
    if value.startswith("google:"):
        return (
            (row.get("suggested_menu") or "식당") + " / Google Maps 매장 " + value[8:16]
        )
    return row.get("suggested_menu") or "이전 매장 리뷰"


def review():
    if not S.user or not api("profile"):
        go("account")
    r = S.get("edit_review") or {}
    if not r and not S.get("place"):
        go("account")
    if st.button("← 돌아가기"):
        go(
            "account" if r else ("decision" if S.get("decided") else "detail"),
            writing=False,
        )
    st.header("리뷰 수정" if r else "리뷰 작성")
    st.text(review_label(r) if r else S.place["name"])
    with st.form("review"):
        rating = st.slider("별점", 1, 5, r.get("rating", 5))
        ordered = st.text_input(
            "실제 주문 메뉴", r.get("ordered_menu") or "", max_chars=60
        )

        def vote(label, key):
            values = [None, True, False]
            return st.selectbox(
                label,
                values,
                index=values.index(r.get(key)),
                format_func=lambda v: {
                    None: "모름 / 미응답",
                    True: "예",
                    False: "아니요",
                }[v],
            )

        available = vote("추천 메뉴를 판매하나요?", "menu_available")
        helpful = vote("추천이 도움이 됐나요?", "recommendation_helpful")
        body = st.text_area("어떤 한 끼였나요?", r.get("body", ""), max_chars=500)
        published = st.checkbox(
            "닉네임과 리뷰를 전체 공개", value=r.get("published", False)
        )
        if st.form_submit_button("리뷰 저장", type="primary"):
            payload = dict(
                rating=rating,
                ordered_menu=ordered or None,
                menu_available=available,
                recommendation_helpful=helpful,
                body=body,
                published=published,
            )
            if r:
                api("reviews/" + r["id"], "PATCH", payload)
            else:
                api(
                    "reviews",
                    "POST",
                    dict(payload, place=S.place["review_key"], suggested_menu=S.dish),
                )
            go("account", writing=False, edit_review=None, flash="리뷰를 저장했습니다.")
