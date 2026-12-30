from . import dashboard
import streamlit as st
from common import S, api, go, photo
from .meals import CATEGORIES
from .account import review_label

PAGES = {
    "summary": "운영 현황",
    "users": "회원 관리",
    "menus": "추천 메뉴",
    "reviews": "공개 리뷰",
    "system": "시스템",
    "logs": "작업 기록",
    "ranking": "음식점 추천",
}


def save(path, method="POST", body=None, params=None):
    api("admin/" + path, method, body, params)
    if path == "catalog/menus":
        S.menu_upload_version = S.get("menu_upload_version", 0) + 1
    go("admin", flash="처리했습니다.")


def catalog(rows):
    items = {r["id"]: r for r in rows}
    dashboard.cards([("전체", len(rows), "등록 항목"), ("활성", sum(bool(row.get("active")) for row in rows), "사용 중"),
                     ("비활성", sum(not row.get("active") for row in rows), "노출 중지")])
    dashboard.table([{k: v for k, v in r.items() if k != "image"} for r in rows])
    key = st.selectbox(
        "수정할 항목",
        [None, *items],
        format_func=lambda i: "새 항목" if i is None else items[i]["name"],
    )
    row = items.get(key, {})
    path = "catalog/menus"

    def choice(label, k, opts):
        return st.selectbox(label, opts, index=opts.index(row.get(k, opts[0])))

    with st.form("menus" + str(key)):
        body = dict(
            name=st.text_input("이름", row.get("name", ""), max_chars=36),
            active=st.checkbox("활성", row.get("active", True)),
            category=choice("분류", "category", CATEGORIES[1:]),
            style=choice("스타일", "style", ["가볍게", "든든하게"]),
            tags=st.multiselect(
                "특징", ["국물", "매콤", "시원"], default=row.get("tags", [])
            ),
            image=photo("메뉴 사진", row.get("image", ""), menu=True,
                        identity=(key, S.get("menu_upload_version", 0))),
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
    dashboard.cards([("검색 결과", len(items), "회원"), ("인증 완료", sum(bool(r.get("verified")) for r in items.values()), "이메일 인증"),
                     ("이용 정지", sum(bool(r.get("blocked")) for r in items.values()), "회원")])
    dashboard.table(list(items.values()))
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


def ranking(data):
    settings = data.get("settings") or {}
    if not settings.get("weights"):
        st.info("추천 설정이 아직 없습니다.")
        return
    labels = {"menu":"메뉴 일치", "category":"음식 분류",
              "travel":"이동 거리·시간", "reviews":"리뷰", "taste":"회원 취향"}
    st.subheader("추천 점수 배분")
    st.caption("전체 점수는 100점이며 메뉴 일치에 1점 이상 배정해야 합니다.")
    weights = {}
    cols = st.columns(3)
    for i, (k, v) in enumerate(settings["weights"].items()):
        weights[k] = cols[i % 3].number_input(labels.get(k, k), 0, 100, v, key="weight_" + k)
    total = sum(weights.values())
    st.progress(min(total, 100), text=f"배정한 점수  {total} / 100점")
    valid = total == 100 and weights.get("menu", 0) > 0
    if not valid:
        st.warning("합계와 메뉴 일치 점수를 확인하세요.")
    rules = dict(settings.get("rules", {}))
    st.subheader("메뉴별 검색 규칙")
    st.caption("여러 값은 쉼표로 구분하세요. 다른 메뉴로 이동하기 전에 변경 사항을 저장하세요.")
    choice = st.selectbox("편집할 메뉴", [*sorted(rules), None], format_func=lambda x: x or "새 규칙 추가")
    name = choice or st.text_input("새 메뉴 이름", max_chars=36).strip()
    rule = rules.get(choice, {})
    remove = bool(choice) and st.checkbox("선택한 메뉴의 검색 규칙 초기화", key=f"reset_{choice}")
    if remove:
        rules.pop(choice)
    elif name:
        if not choice and name in rules:
            st.warning("이미 등록된 메뉴입니다. 목록에서 선택하세요.")
            valid = False
        fields = {}
        for k, title in [("aliases","다른 메뉴 이름"), ("categories","관련 업종"),
                         ("exclude","제외할 단어"), ("verified","판매 확인 매장 ID"), ("blocked","제외 매장 ID")]:
            text = st.text_input(title, ", ".join(rule.get(k, [])), key=f"rule_{choice}_{k}")
            fields[k] = list(dict.fromkeys(t.strip() for t in text.split(",") if t.strip()))
        if set(fields["verified"]) & set(fields["blocked"]):
            st.error("같은 매장을 판매 확인과 제외 양쪽에 등록할 수 없습니다.")
            valid = False
        rules[name] = fields
    if st.button("추천 설정 저장", type="primary", disabled=not valid):
        save("ranking", "PUT", dict(weights=weights, rules=rules))
    st.subheader("회원 피드백")
    dashboard.table(data.get("feedback"), "아직 등록된 메뉴 피드백이 없습니다.")


def show():
    if not S.user:
        go("account")
    who = api("admin/me")
    options = [
        k
        for k in PAGES
        if who["role"] != "MANAGER" or k in ("summary", "menus", "reviews")
    ]
    dashboard.header(who["role"])
    key = st.radio(
        "화면",
        options,
        index=options.index(S.section) if S.section in options else 0,
        format_func=PAGES.get,
        horizontal=True,
        key="adminnav",
    )
    S.section = key
    data = api("admin/catalog/menus" if key == "menus" else "admin/" + key)
    if key == "menus":
        catalog(data)
    elif key == "users":
        users(data, who)
    elif key == "summary":
        dashboard.summary(data)
    elif key == "reviews":
        only = st.checkbox("신고 접수만")
        for row in data:
            if only and not row["reports"]:
                continue
            rid = row["id"]
            with st.expander(row["nickname"] + " / " + review_label(row)):
                st.text(row["body"])
                if row["reports"]:
                    st.warning("신고 사유 · " + str(row["reports"]))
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
        dashboard.system(data)
    elif key == "logs":
        st.subheader("관리자 작업 기록")
        dashboard.table(data)
    elif key == "ranking":
        ranking(data)
