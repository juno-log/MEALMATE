import base64
from urllib.parse import urlencode
import streamlit as st
from PIL import Image
from common import S, ROOT, go, api, browser

CATEGORIES = ["전체", "한식", "중식", "일식", "양식", "아시안", "분식"]
SORT = {
    "추천순": "accuracy",
    "가까운 순": "distance",
    "이동 시간순": "time",
    "자체 평점순": "rating",
    "평가 많은 순": "count",
    "판매 확인 우선": "verified",
}


def artwork(soup=False):
    im = Image.open(ROOT / "assets/design.png")
    width = im.width / (3.52 if soup else 3.26)
    height = width / (1.1 if soup else 1.23)
    x = (im.width - width) * (0.96 if soup else 0.0295)
    y = (im.height - height) * (0.2 if soup else 0.159)
    st.image(im.crop((x, y, x + width, y + height)), width="stretch")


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
    with left:
        artwork()
    with right:
        st.title("오늘은 어떤 한 끼가 생각나세요?")
        style = st.segmented_control(
            "오늘의 식사 스타일", ["자동", "가볍게", "든든하게"], default="자동"
        )
        category = st.pills("음식 종류", CATEGORIES, default="전체")
        wish = st.text_input(
            "오늘 당기는 음식",
            placeholder="비가 와서 얼큰한 국물이 먹고 싶어",
            max_chars=200,
        )
        local = st.checkbox("로컬 전용 · 외부 AI 전송 끄기")
        st.caption(
            "기본 모드에서는 Gemini에 요청이 전달될 수 있어요. 개인 정보는 입력하지 마세요."
        )
        if st.button("메뉴 추천받기", type="primary", width="stretch"):
            S.choice = dict(
                style=style or "자동", category=category or "전체", local_only=local
            )
            ask("start", wish)


def chat():
    if not S.get("answer"):
        go("home")
    a = S.answer
    left, right = st.columns(2)
    with left:
        st.header("메뉴 추천")
        st.caption(a["source"] + ("  /  캐시" if a.get("cached") else ""))
        for q, d, why in S.history:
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
            go("home", answer=None, history=[])
    with right:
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
        if dish.get("image"):
            st.image(base64.b64decode(dish["image"].split(",", 1)[1]))
        elif dish["name"] == "돼지국밥":
            artwork(True)
        else:
            st.title(
                {
                    "한식": "🍚",
                    "중식": "🥟",
                    "일식": "🍱",
                    "양식": "🍝",
                    "아시안": "🍜",
                    "분식": "🍢",
                }.get(dish["category"], "🍽️")
            )
        st.header(dish["name"])
        st.caption(" / ".join([dish["category"], dish["style"], *dish["tags"]]))
        st.caption("알레르기 유발 재료는 식당에 직접 확인하세요.")
        if st.button("다시 추천", width="stretch"):
            ask("again")
        if st.button("맛집 찾아보기", type="primary", width="stretch"):
            go("places", dish=dish["name"], results=None, candidates=[], gps=None)


def search(body):
    with st.spinner("주변 식당과 경로를 찾고 있어요…"):
        result = api("places", "POST", body, soft=True)
    if not result:
        return
    if result.get("origins"):
        go("places", candidates=result["origins"], pending=body, results=None)
    go("places", results=result, candidates=[], focus=0, zoom=13, map_bytes=None)


def credits(row):
    st.caption("Google Maps")
    for a in row.get("attributions", []):
        if a.get("providerUri", "").startswith("https://"):
            st.link_button(a.get("provider") or "출처", a["providerUri"])
        else:
            st.text(a.get("provider", ""))


def maps_url(name, gid=None):
    q = dict(api=1, query=name)
    if gid:
        q["query_place_id"] = gid
    return "https://www.google.com/maps/search/?" + urlencode(q)


def places():
    if not S.get("dish"):
        go("home")
    if st.button("← 추천으로"):
        go("chat")
    st.header(S.dish + " 맛집 찾기")
    st.caption("검색 시 메뉴와 출발지 또는 좌표가 Google Maps에 전달돼요.")
    profile = api("profile") if S.user else {}
    gps = browser(data={"mode": "gps"}, key="gps", on_point_change=lambda: None)
    if gps.point:
        S.gps = gps.point
    if S.get("gps"):
        st.success("위치 확인 완료. 출발지 입력을 비워 두면 현재 위치를 사용해요.")
    with st.form("search"):
        origin = st.text_input(
            "출발지",
            value=(profile or {}).get("station", ""),
            placeholder="역 또는 장소 입력",
            max_chars=50,
        )
        c1, c2 = st.columns(2)
        radius = c1.selectbox("반경 (m)", [500, 1000, 2000, 3000, 5000, 10000], index=2)
        sort = c2.selectbox("정렬 기준", list(SORT))
        mode = c1.selectbox("이동 수단", ["사용 안 함", "도보", "대중교통"])
        minutes = c2.selectbox("최대 이동 시간 (분)", [10, 20, 30, 45], index=2)
        if st.form_submit_button("주변 음식점 검색", type="primary", width="stretch"):
            if not origin.strip() and not S.get("gps"):
                st.warning("출발지를 입력하거나 현재 위치를 허용하세요.")
            elif sort == "이동 시간순" and mode == "사용 안 함":
                st.warning("이동 수단을 선택하세요.")
            else:
                S.results = None
                S.candidates = []
                search(
                    dict(
                        dish=S.dish,
                        origin=origin.strip(),
                        point=None if origin.strip() else S.gps,
                        radius=radius,
                        sort=SORT[sort],
                        include_map=True,
                        minutes=minutes,
                        mode={"도보": "walk", "대중교통": "transit"}.get(mode, "none"),
                        local_only=S.choice["local_only"],
                    )
                )
    st.link_button("Google Maps에서 직접 검색", maps_url(origin + " " + S.dish))
    if S.get("candidates"):
        st.subheader("출발지를 선택하세요")
        for i, item in enumerate(S.candidates):
            if st.button(
                item["name"] + "  " + item["address"], key=f"origin{i}", width="stretch"
            ):
                search(dict(S.pending, origin="", point=item["point"]))
            credits(item)
    if not S.get("results"):
        return
    r = S.results
    if r["note"]:
        st.info(r["note"])
    rows = r["places"]
    if not rows:
        st.info("반경을 넓히거나 이동 시간 필터를 꺼 보세요.")
        return
    field = st.text_input("결과에서 상호 또는 주소 검색")
    only = st.checkbox("판매 확인만")
    left, right = st.columns(2)
    with left:
        focus = rows[S.focus]
        center = r["origin_point"] if S.zoom == 13 else focus["point"]
        if S.map_bytes is None:
            S.map_bytes = (
                api(
                    "places/map",
                    "POST",
                    dict(
                        center=center, level=S.zoom, markers=[x["point"] for x in rows]
                    ),
                    binary=True,
                    soft=True,
                )
                or b""
            )
        if S.map_bytes:
            st.image(S.map_bytes, width="stretch")
            st.caption(
                "파란색은 중심 위치, 빨간 번호는 아래 매장 순서입니다. 0은 열 번째 매장입니다."
            )
            if st.button("전체 지도 보기"):
                go("places", zoom=13, map_bytes=None)
            st.text(focus["name"])
        credits(focus)
    with right:
        found = 0
        for i, row in enumerate(rows):
            if (only and not row["confirmed"]) or field not in row["name"] + " " + row[
                "address"
            ]:
                continue
            found += 1
            with st.container(border=True):
                st.subheader(f"{i + 1}. {row['name']}")
                st.text(row["address"])
                st.caption(
                    f"직선 {row['meters']}m"
                    + (
                        f" / 이동 {row['minutes']}분"
                        if row["minutes"] is not None
                        else ""
                    )
                )
                st.text(row["availability"] + "  /  " + row["reason"])
                st.caption(
                    f"자체 평점 {row.get('rating') or '-'} / 리뷰 {row['count']}건"
                )
                credits(row)
                with st.container(horizontal=True):
                    if st.button("지도에서 보기", key=f"map{i}"):
                        go("places", focus=i, zoom=16, map_bytes=None)
                    if st.button("상세 보기", key=f"row{i}"):
                        go("detail", place=row)
        if not found:
            st.info("필터에 맞는 매장이 없어요.")


def detail():
    if not S.get("place"):
        go("home")
    row = S.place
    if st.button("← 목록으로"):
        go("places")
    st.header(row["name"])
    st.text(row["address"])
    st.text(row["availability"])
    if row["phone"]:
        st.markdown(f"[전화하기 {row['phone']}](tel:{row['phone'].replace(' ', '')})")
    credits(row)
    st.link_button("Google Maps에서 매장 확인", maps_url(row["name"], row["google_id"]))
    st.caption("영업시간과 판매 여부는 방문 전에 매장에 확인하세요.")
    if st.button("리뷰 작성", type="primary"):
        go("review" if S.user else "account", edit_review=None, writing=True)
    st.subheader("서비스 공개 리뷰")
    reviews = api("reviews/public", params={"restaurant": row["review_key"]})
    if not reviews:
        st.caption("첫 리뷰를 남겨 보세요.")
    for review in reviews:
        st.text(f"{review['nickname']}   {review['rating']}점")
        st.text(review["body"])
        if S.user:
            with st.expander("신고"):
                reason = st.selectbox(
                    "사유",
                    ["광고", "욕설", "허위 정보", "기타"],
                    key="reason" + review["review_id"],
                )
                if st.button("신고 접수", key="report" + review["review_id"]):
                    api(
                        "reviews/" + review["review_id"] + "/report",
                        "POST",
                        params={"reason": reason},
                    )
                    st.success("접수했습니다.")
