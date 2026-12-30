from urllib.parse import urlencode
import streamlit as st
from common import S, go, api, browser
from components.place_card import stats, credits
from views.public_reviews import public_reviews

SORT = {
    "추천순": "accuracy",
    "가까운 순": "distance",
    "이동 시간순": "time",
    "자체 평점순": "rating",
    "평가 많은 순": "count",
    "판매 확인 우선": "verified",
}
MODES = {"대중교통": "transit", "도보": "walk", "사용 안 함": "none"}


def directions(row):
    return "https://www.google.com/maps/dir/?" + urlencode(
        dict(api=1, destination=row["name"], destination_place_id=row["google_id"])
    )


def search(body):
    with st.spinner("주변 식당과 이동 시간을 확인하고 있어요…"):
        result = api("places", "POST", body, soft=True)
    if not result:
        return
    if result.get("origins"):
        go("places", candidates=result["origins"], pending=body, results=None)
    rows = result["places"]
    go(
        "places",
        results=result,
        candidates=[],
        place=rows[0] if rows else None,
        map_bytes=None,
        show_all=False,
        decided=False,
        reviews_open=False,
        query="",
        verified=False,
    )


def conditions():
    st.subheader("검색 조건")
    st.caption("검색할 때 메뉴와 출발지가 Google Maps에 전달돼요.")
    if "station" not in S or S.get("station_user") != (S.user or {}).get("id"):
        S.station_user = (S.user or {}).get("id")
        S.station = (api("profile") or {}).get("station", "") if S.user else ""
    f = S.get("filters", {})
    gps = browser(data={"mode": "gps"}, key="gps_widget", on_point_change=lambda: None)
    if gps.point:
        S.gps_point = gps.point
        # A form may still submit its old browser-side draft after a GPS rerun.
        S.departure_version = S.get("departure_version", 0) + 1
    if S.get("gps_point"):
        st.caption("출발지를 비우면 현재 위치를 사용해요.")
    departure_key = f"departure_{S.get('departure_version', 0)}"
    if departure_key not in S:
        S[departure_key] = "" if gps.point else f.get("origin", S.station)
    with st.form("search"):
        origin = st.text_input(
            "출발지",
            key=departure_key,
            placeholder="역 또는 장소 입력",
            max_chars=50,
        ).strip()

        def select(label, values, key, default):
            return st.selectbox(label, values, index=values.index(f.get(key, default)))

        mode = select("이동 수단", list(MODES), "mode", "대중교통")
        minutes = select("최대 이동 시간 (분)", [10, 20, 30, 45], "minutes", 30)
        with st.expander("반경 · 정렬 설정"):
            radius = select(
                "반경 (m)", [500, 1000, 2000, 3000, 5000, 10000], "radius", 2000
            )
            sort = select("정렬 기준", list(SORT), "sort", "추천순")
        if st.form_submit_button("맛집 찾기", type="primary", width="stretch"):
            if not origin and not S.get("gps_point"):
                st.warning("출발지를 입력하거나 현재 위치를 허용하세요.")
            elif sort == "이동 시간순" and mode == "사용 안 함":
                st.warning("이동 수단을 선택하세요.")
            else:
                S.filters = dict(
                    origin=origin, mode=mode, minutes=minutes, radius=radius, sort=sort
                )
                S.results = None
                S.candidates = []
                search(
                    dict(
                        dish=S.dish,
                        origin=origin,
                        point=None if origin else S.gps_point,
                        radius=radius,
                        sort=SORT[sort],
                        include_map=True,
                        minutes=minutes,
                        mode=MODES[mode],
                    )
                )
    st.link_button(
        "Google Maps에서 직접 검색",
        "https://www.google.com/maps/search/?"
        + urlencode(dict(api=1, query=origin + " " + S.dish)),
        width="stretch",
    )
    if S.get("candidates"):
        st.subheader("출발지를 선택하세요")
        for i, item in enumerate(S.candidates):
            if st.button(
                item["name"] + "  " + item["address"], key=f"origin{i}", width="stretch"
            ):
                search(dict(S.pending, origin="", point=item["point"]))
            credits(item)


def choose(row):
    go("detail", place=row, map_bytes=None, reviews_open=False)


def candidates(rows):
    st.subheader("추천 식당" if S.show_all or len(rows) < 3 else "추천 TOP 3")
    st.caption(
        (S.filters.get("origin") or "현재 위치") + " 출발 · " + S.filters["mode"]
    )
    with st.expander("결과 내 검색"):
        S.query = st.text_input("상호 또는 주소", value=S.query)
        S.verified = st.checkbox("판매 확인만", value=S.verified)
    found = [
        r
        for r in rows
        if (not S.verified or r["confirmed"]) and S.query in r["name"] + r["address"]
    ]
    if not found:
        st.info("조건에 맞는 매장이 없어요. 필터를 변경해 보세요.")
        return None
    visible = found if S.show_all else found[:3]
    chosen = S.place if S.place in visible else visible[0]
    for i, row in enumerate(visible):
        with st.container(border=True, key="candidate_" + str(i)):
            if st.button(
                f"{i + 1}. {row['name']}   ›",
                key="pick_" + row["id"],
                type="primary" if chosen == row else "secondary",
                width="stretch",
            ):
                choose(row)
            distance = f"직선 {row['meters']:,}m"
            if row.get("minutes") is not None:
                distance = f"약 {row['minutes']}분　·　" + distance
            score = row.get("google_rating")
            rating = (
                f"Google Maps ★ {score:.1f}" if score is not None else "Google Maps"
            )
            count = row.get("google_count")
            if count is not None:
                rating += f"  ·  평가 {count:,}개"
            st.html(f'<div class="quick"><strong>{distance}</strong><br>{rating}</div>')
            if row.get("attributions"):
                credits(row)
    if len(found) > 3 and st.button(
        "접기" if S.show_all else f"나머지 {len(found) - 3}곳 더보기", width="stretch"
    ):
        go("places", show_all=not S.show_all)
    return chosen


def write_review():
    if st.button("리뷰 작성", width="stretch"):
        go("review" if S.user else "account", edit_review=None, writing=True)


def detail(row):
    st.subheader(row["name"])
    st.text(row["address"])
    stats(row)
    st.text(row["availability"] + " · " + row["reason"])
    credits(row)
    if st.button("여기로 결정", type="primary", width="stretch"):
        with st.spinner("선택을 저장하고 있어요…"):
            saved = api(
                "places/decision",
                "POST",
                dict(search_id=S.results["search_id"], place=row["review_key"]),
                soft=True,
            )
        if saved and saved.get("saved"):
            go("decision", place=row, decided=True)
    st.link_button("Google Maps 길찾기", directions(row), width="stretch")
    if row.get("phone"):
        st.markdown(f"[전화하기 {row['phone']}](tel:{row['phone'].replace(' ', '')})")
    st.caption("방문 전에 영업시간과 메뉴 판매 여부를 확인하세요.")
    if st.button("지도 닫기" if S.map_bytes else "지도 보기", width="stretch"):
        if S.map_bytes:
            S.map_bytes = None
            st.rerun()
        else:
            S.overview = False
            S.map_bytes = api(
                "places/map",
                "POST",
                dict(center=row["point"], level=16, markers=[row["point"]]),
                binary=True,
                soft=True,
            )
        if S.map_bytes:
            st.rerun()
    if S.map_bytes:
        st.image(S.map_bytes, width="stretch")
        if "origin_point" in S.results and st.button("전체 지도 보기", width="stretch"):
            overview = api(
                "places/map",
                "POST",
                dict(
                    center=S.results["origin_point"],
                    level=13,
                    markers=[place["point"] for place in S.results["places"]],
                ),
                binary=True,
                soft=True,
            )
            if overview:
                S.map_bytes = overview
                S.overview = True
                st.rerun()
        if S.get("overview"):
            st.caption(
                "파란색은 출발지입니다. 번호는 필터 적용 전 검색 순서이며 0은 열 번째입니다."
            )
    if st.button("리뷰 닫기" if S.reviews_open else "공개 리뷰 보기", width="stretch"):
        go("detail", place=row, reviews_open=not S.reviews_open)
    if S.reviews_open:
        public_reviews(row)
    write_review()


def show():
    if not S.get("dish"):
        go("home")
    with st.container(horizontal=True, vertical_alignment="center"):
        if st.button("← 추천으로"):
            go("chat")
        st.header(S.dish + " 맛집 찾기")
    if not S.get("results") or not S.results["places"]:
        with st.container(border=True, key="search_start"):
            if S.get("results"):
                st.info(S.results.get("note") or "검색 결과가 없어요.")
                st.write("반경을 넓히거나 이동 시간 조건을 바꿔보세요.")
            conditions()
        return
    if S.results.get("note"):
        st.caption(S.results["note"])
    stage = "detail" if S.view == "detail" else "list"
    with st.container(key="compare_" + stage):
        left, middle, right = st.columns([0.92, 1, 1.12])
        with left, st.container(key="conditions_card", border=True):
            conditions()
        if not S.results:
            return
        with middle:
            if st.button("검색 조건 변경", key="change_conditions", width="stretch"):
                go("places", results=None)
            row = candidates(S.results["places"])
        if row is None:
            if stage == "detail":
                go("places")
            return
        if row != S.place:
            S.place = row
            S.map_bytes = None
            S.reviews_open = False
        with right, st.container(key="detail_card", border=True):
            if st.button("← 목록으로", key="back_list"):
                go("places")
            detail(row)
