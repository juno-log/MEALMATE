import json
import streamlit as st
from common import S, api, go, photo
from .meals import CATEGORIES
from .account import review_label

PAGES = {
    "summary": "운영 현황",
    "users": "회원 관리",
    "menus": "추천 메뉴",
    "places": "예시 맛집",
    "reviews": "공개 리뷰",
    "system": "시스템",
    "logs": "작업 기록",
    "ranking": "음식점 추천",
}


def save(path, method="POST", body=None, params=None):
    api("admin/" + path, method, body, params)
    go("admin", flash="처리했습니다.")


def catalog(kind, rows):
    menu = kind == "menus"
    items = {r["id"]: r for r in rows}
    st.dataframe(
        [{k: v for k, v in r.items() if k != "image"} for r in rows], hide_index=True
    )
    key = st.selectbox(
        "수정할 항목",
        [None, *items],
        format_func=lambda i: "새 항목" if i is None else items[i]["name"],
    )
    row = items.get(key, {})
    path = "catalog/" + kind

    def choice(label, k, opts):
        return st.selectbox(label, opts, index=opts.index(row.get(k, opts[0])))

    with st.form(kind + str(key)):
        body = dict(
            name=st.text_input("이름", row.get("name", ""), max_chars=36),
            active=st.checkbox("활성", row.get("active", True)),
        )
        if menu:
            body.update(
                category=choice("분류", "category", CATEGORIES[1:]),
                style=choice("스타일", "style", ["가볍게", "든든하게"]),
                tags=st.multiselect(
                    "특징", ["국물", "매콤", "시원"], default=row.get("tags", [])
                ),
                image=photo("메뉴 사진", row.get("image", ""), 400),
            )
        else:
            for k, label in [("walk", "도보"), ("bus", "버스"), ("rail", "지하철")]:
                body[k] = st.number_input(label + " (분)", 1, 300, int(row.get(k, 10)))
            for k in ["naver", "google"]:
                body[k] = st.number_input(
                    k + " 평점", 0.0, 5.0, float(row.get(k, 0)), 0.1
                )
                body[k + "_count"] = st.number_input(
                    k + " 평가 수", 0, 10000000, int(row.get(k + "_count", 0))
                )
        if st.form_submit_button("저장", type="primary"):
            save(path, "PUT", body, {"item_id": key} if key else None)
    if key and st.checkbox("선택 항목 삭제 확인") and st.button("삭제"):
        save(path + "/" + str(key), "DELETE")


def users(rows, who):
    q = st.text_input("닉네임, 이메일, ID 검색")
    items = {r["id"]: r for r in rows if q.lower() in str(r).lower()}
    if not items:
        st.info("검색 결과 없음")
        return
    st.dataframe(list(items.values()), hide_index=True)
    uid = st.selectbox(
        "대상 회원",
        list(items),
        format_func=lambda i: (items[i]["email"] or i) + " / " + items[i]["role"],
    )
    target = items[uid]
    if uid == who["id"] or target["role"] == "SUPER_ADMIN":
        return
    owner = who["role"] == "SUPER_ADMIN"
    if target["role"] != "USER" and not owner:
        return
    commands = {"logout": "세션 종료"}
    if target["role"] == "USER":
        commands.update(restore="정지 해제") if target["blocked"] else commands.update(
            suspend="30일 정지"
        )
    if owner:
        commands.update(USER="일반 회원", MANAGER="운영자", ADMIN="관리자")
    action = st.selectbox("작업", list(commands), format_func=commands.get)
    if st.checkbox("대상 및 작업 확인", key=uid + action) and st.button(
        "회원 작업 실행"
    ):
        save("users/" + uid, body={"action": action})
    if owner and target["role"] == "ADMIN":
        with st.expander("최고 관리자 위임"):
            st.warning(
                "로그인 후 10분 이내에 실행할 수 있습니다. 두 계정의 세션이 종료됩니다."
            )
            email = st.text_input("대상 관리자 이메일", key="mail" + uid)
            confirm = st.text_input("위임 입력", key="confirm" + uid)
            if st.button(
                "최고 관리자 위임 실행", disabled=confirm != "위임" or not email
            ):
                api(
                    "admin/users/" + uid + "/transfer",
                    "POST",
                    dict(email=email, confirm=confirm),
                )
                S.clear()
                go("account")


def show():
    if not S.user:
        go("account")
    who = api("admin/me")
    options = [
        k
        for k in PAGES
        if who["role"] != "MANAGER" or k in ("summary", "menus", "places", "reviews")
    ]
    st.header("운영 센터")
    key = st.radio(
        "화면",
        options,
        index=options.index(S.section) if S.section in options else 0,
        format_func=PAGES.get,
        horizontal=True,
    )
    S.section = key
    data = api("admin/" + ("catalog/" if key in ("menus", "places") else "") + key)
    if key in ("menus", "places"):
        catalog(key, data)
    elif key == "users":
        users(data, who)
    elif key == "summary":
        with st.container(horizontal=True):
            for k, label in [
                ("users", "회원"),
                ("reviews", "공개 리뷰"),
                ("reports", "신고"),
                ("menus", "메뉴"),
                ("places", "예시 맛집"),
            ]:
                if k in data:
                    st.metric(label, data[k])
        st.dataframe(data.get("daily", []))
        st.json({k: v for k, v in data.items() if k != "daily"})
    elif key == "reviews":
        only = st.checkbox("신고 접수만")
        for row in data:
            if only and not row["reports"]:
                continue
            rid = row["id"]
            with st.expander(row["nickname"] + " / " + review_label(row)):
                st.text(row["body"])
                st.text(str(row["reports"]))
                action = st.selectbox(
                    "처리",
                    ["resolve", "hide", "delete"],
                    format_func={
                        "resolve": "신고 처리",
                        "hide": "비공개",
                        "delete": "영구 삭제",
                    }.get,
                    key="action" + rid,
                )
                if st.checkbox("처리 확인", key=rid + action) and st.button(
                    "실행", key="apply" + rid
                ):
                    save("reviews/" + rid + "/" + action)
    elif key == "system":
        st.json(data)
        if st.button("예시 맛집 캐시 초기화"):
            save("cache/clear")
    elif key == "logs":
        st.dataframe(data, hide_index=True)
    elif key == "ranking":
        st.dataframe(data["feedback"], hide_index=True)
        st.caption(
            "가중치 합계는 100입니다. verified와 blocked에는 매장 식별자를 입력하세요."
        )
        value = st.text_area(
            "가중치와 메뉴별 규칙",
            json.dumps(data["settings"], ensure_ascii=False, indent=2),
            height=440,
        )
        if st.button("추천 설정 저장"):
            try:
                save("ranking", "PUT", json.loads(value))
            except ValueError:
                st.error("JSON 형식을 확인하세요.")
