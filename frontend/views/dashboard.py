"""Read-only dashboard panels. No credentials or raw provider responses."""
from datetime import datetime, timedelta, timezone
from html import escape

import streamlit as st

KST = timezone(timedelta(hours=9))
ROLES = {"SUPER_ADMIN": "최고 관리자", "ADMIN": "관리자", "MANAGER": "운영자", "USER": "회원"}
LABELS = {
    "place_found": "후보 있음", "place_empty": "후보 없음", "place_error": "검색 오류",
    "place_selected": "식당 결정",
    "api": "API 요청", "search": "맛집 검색", "recommend": "메뉴 추천",
    "gemini_calls": "Gemini 호출", "ollama_calls": "Ollama 호출",
    "chat_cache": "캐시 사용", "chat_rules": "규칙 기반 추천",
    "gemini_errors": "Gemini 오류", "ollama_errors": "Ollama 오류",
    "gemini_success": "Gemini 성공", "ollama_success": "Ollama 성공",
}
COLS = {
    "name": "이름", "id": "번호", "category": "분류", "tags": "특징", "style": "스타일",
    "active": "활성",
    "email": "이메일", "nickname": "닉네임", "role": "권한", "verified": "이메일 인증",
    "blocked": "정지", "created": "가입일", "last": "최근 로그인", "stamp": "일시 (한국 시간)",
    "actor": "작업자", "action": "작업", "target": "대상", "status": "상태 코드",
    "route": "요청 경로", "pid": "매장 식별자", "dish": "메뉴", "yes": "판매 확인",
    "no": "미판매", "good": "도움 됨", "bad": "아쉬움", "day": "날짜", **LABELS,
}


def table(rows, empty="표시할 기록이 없습니다."):
    if not rows:
        st.caption(empty)
        return
    def display(k, v):
        if k == "stamp" and v:
            return datetime.fromtimestamp(v, KST).strftime("%Y-%m-%d %H:%M")
        if k in ("created", "last") and v:
            return datetime.fromisoformat(v.replace("Z", "+00:00")).astimezone(KST).strftime("%Y-%m-%d %H:%M")
        if k == "role":
            return ROLES.get(v, v)
        if isinstance(v, list):
            return " · ".join(v)
        return v

    st.dataframe([{COLS.get(k, k): display(k, v) for k, v in row.items()} for row in rows],
                 hide_index=True, width="stretch")


def header(role):
    st.html("""<style>
    .st-key-adminnav [role=radiogroup]{gap:6px;padding:5px;background:#f4ebdf;border-radius:17px}
    .st-key-adminnav [role=radiogroup] label{flex:1 0 auto;justify-content:center;margin:0;padding:9px 12px;border-radius:12px}
    .st-key-adminnav [role=radiogroup] label>div:first-child{position:absolute;opacity:0}
    .st-key-adminnav label:has(input:checked){background:#382a24;color:white}
    .st-key-adminnav label:focus-within{outline:2px solid #bf5028}
    .st-key-adminnav label:hover{box-shadow:inset 0 0 0 1px #c34c24}
    .mm-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:12px}
    .mm-card,.mm-panel{background:white;border:1px solid #ebdfd2;border-radius:18px;padding:18px;min-width:0}
    .mm-card{border-top:3px solid var(--tone);display:flex;flex-direction:column;gap:6px}
    .mm-card strong{font-size:clamp(22px,2.2vw,31px);letter-spacing:-.04em;line-height:1.35;font-variant-numeric:tabular-nums}
    .mm-card small,.mm-panel small{color:#756259;font-size:13px}
    .mm-card b,.mm-panel b{font-size:15px}
    .mm-row{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px}
    .mm-pair{display:grid;grid-template-columns:1.55fr 1fr;gap:14px}
    .mm-pill{display:inline-block;background:#f7eee5;color:#654832;font-size:13px;padding:5px 11px;border-radius:20px}
    .mm-bars{display:flex;gap:5px;height:164px;align-items:end;border-bottom:1px solid #e9ded4;background:repeating-linear-gradient(to top,transparent 0 40px,#f4efea 40px 41px)}
    .mm-day{flex:1;text-align:center;min-width:0;font-size:12px;font-variant-numeric:tabular-nums}
    .mm-day i{display:block;background:#efad86;border-radius:6px 6px 0 0;width:65%;max-width:45px;margin:5px auto 0}
    .mm-day:last-child i{background:#bf4821}
    .mm-track{height:8px;border-radius:8px;background:#f3eee9;overflow:hidden;margin:7px 0}
    .mm-track i{display:block;height:100%;border-radius:8px;background:var(--tone)}
    .mm-line{padding-top:15px}
    @media(max-width:760px){.mm-pair{grid-template-columns:1fr}.mm-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.mm-card,.mm-panel{padding:13px}.st-key-adminnav [role=radiogroup] label{flex-basis:28%;padding:8px 4px}}
    </style>""")
    left, right = st.columns([4, 1], vertical_alignment="center")
    left.header("운영 센터")
    left.caption(f"{ROLES.get(role, '운영자')}  ·  {datetime.now(KST):%Y.%m.%d %H:%M} 한국 시간")
    if right.button("새로고침", icon=":material/refresh:", width="stretch"):
        st.rerun()


def cards(items):
    colors = ["#c34c24", "#20766c", "#aa7724", "#775795", "#b34b54"]
    tiles = []
    for i, (label, value, hint) in enumerate(items):
        value = f"{value:,}" if type(value) is int else str(value)
        tiles.append(f'<div class="mm-card" style="--tone:{colors[i % len(colors)]}"><b>{escape(label)}</b><strong>{escape(value)}</strong><small>{escape(hint)}</small></div>')
    if tiles:
        st.html('<div class="mm-grid">' + "".join(tiles) + '</div>')


def activity(days):
    if not days:
        st.info("일별 사용 기록이 아직 없습니다.")
        return
    keys = list(dict.fromkeys(["api", "recommend", "search"] + [k for d in days for k in d if k != "day"]))
    key = st.selectbox("활동 지표", keys, format_func=lambda k: LABELS.get(k, k))
    values = [d.get(key, 0) for d in days]
    peak = max(values) or 1
    bars = "".join(f'<div class="mm-day">{n:,}<i style="height:{126*n/peak:.1f}px"></i></div>' for n in values)
    dates = "".join(f'<div class="mm-day">{escape(d["day"][5:].replace("-", "/"))}</div>' for d in days)
    totals = {k: sum(d.get(k, 0) for d in days) for k in keys}
    top = sorted((k for k in keys if k != "api"), key=totals.get, reverse=True)[:4]
    compare = ""
    for k in top:
        pct = 100 * totals[k] / max(1, totals[top[0]])
        compare += f'<div class="mm-line mm-row"><small>{escape(LABELS.get(k,k))}</small><b>{totals[k]:,}회</b></div><div class="mm-track"><i style="--tone:#26776b;width:{pct}%"></i></div>'
    st.html(f"""<div class="mm-pair"><div class="mm-panel">
    <div class="mm-row"><b>{escape(LABELS.get(key,key))} · {sum(values):,}회</b><span class="mm-pill">오늘 {values[-1]:,}회</span></div>
    <div class="mm-bars">{bars}</div><div style="display:flex;gap:5px;padding-top:8px">{dates}</div>
    </div><div class="mm-panel"><b>활동별 누적 횟수</b>{compare}</div></div>""")
    with st.expander("일별 세부 내역"):
        table([dict(day=d["day"], **{k: d.get(k, 0) for k in keys}) for d in days])


def maps(info):
    if not info:
        return
    st.subheader("Google Maps 사용량")
    st.caption("최근 32일 동안 MEALMATE가 시도한 호출입니다. Google 결제 계정 전체의 무료 잔여량은 별도로 확인하세요.")
    if not info.get("enabled"):
        st.warning("지도 호출이 꺼져 있습니다. 서버의 키와 무료 사용 확인 설정을 점검하세요.")
    if not info.get("limits"):
        st.warning("지도 사용량을 조회하지 못했습니다.")
        return
    parts = []
    for k, name in [("places","장소 검색"), ("static","지도 이미지"), ("routes","경로 탐색")]:
        item = info["limits"][k]
        used, cap = item["used"], item["limit"]
        pct = min(100, 100 * used / cap) if cap else 100
        color, state = ("#b03636","한도 도달") if pct >= 100 else ("#a7610c","한도 임박") if pct >= 80 else ("#217064","여유")
        parts.append(f"""<div class="mm-panel"><div class="mm-row"><b>{name}</b><small style="color:{color}">{state}</small></div>
        <div class="mm-line"><strong>{used:,}회</strong> <small>/ {cap:,}회</small></div>
        <div class="mm-track"><i style="--tone:{color};width:{pct}%"></i></div>
        <div class="mm-row"><small>잔여 {max(0,cap-used):,}회</small><b>{pct:.1f}%</b></div></div>""")
    st.html('<div class="mm-grid">' + "".join(parts) + '</div>')


def summary(data):
    tiles = []
    if "users" in data:
        tiles.append(("전체 회원", data["users"], f"오늘 가입 {data.get('joined',0):,}명"))
    tiles.extend([(title, data[k], hint) for k, title, hint in [
        ("sessions", "활성 세션", "현재 유지 중"), ("reviews", "공개 리뷰", "전체 공개 건수"),
        ("reports", "미처리 신고", "신고된 공개 리뷰"), ("menus", "추천 메뉴", "활성 메뉴 수")
    ] if k in data])
    cards(tiles)
    if data.get("reports"):
        st.warning(f"신고된 리뷰 {data['reports']}건이 있습니다. 공개 리뷰에서 신고 접수만 선택해 확인하세요.")
    st.subheader("최근 7일 활동")
    days = data.get("daily", [])
    def total(key):
        return sum(day.get(key, 0) for day in days)
    def ratio(n, d):
        return f"{100*n/d:.1f}%" if d else "N/A"
    found = total("place_found")
    requests = found + total("place_empty") + total("place_error")
    chosen = total("place_selected")
    cards([("식당 검색 성공률", ratio(found, requests), f"후보 있음 {found} / 요청 {requests}"),
           ("식당 선택률", ratio(chosen, found), f"결정 {chosen} / 후보 있음 {found}"),
           ("후보 없음", total("place_empty"), f"검색 오류 {total('place_error')}건")])
    st.caption("검색일 기준 · 같은 검색에서 한 번만 집계합니다. 선택은 실제 방문을 의미하지 않습니다.")
    activity(days)
    maps(data.get("maps"))


def system(data):
    data = data or {}
    ai = data.get("ai", {})
    st.subheader("서비스 상태")
    cards([(name, "정상" if ok else "점검 필요", "연결 상태") for name, ok in
           [("Redis", data.get("redis")), ("Supabase", data.get("supabase"))]] +
          [(name, "준비됨" if ai.get(key) else "미준비", "AI 제공자") for name,key in
           [("Gemini","gemini"), ("Ollama","ollama")]])
    st.caption(f"AI {'사용 중' if ai.get('enabled') else '꺼짐'}  ·  일일 한도   비회원 {ai.get('guest','–')}회  /  회원 {ai.get('member','–')}회  ·  활성 세션 {data.get('sessions','–')}개")
    maps(data.get("maps"))
    st.subheader("최근 요청 오류")
    table(data.get("failures"), "기록된 오류가 없습니다.")
