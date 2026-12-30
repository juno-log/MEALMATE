# MEALMATE

Python 3.11 기반 메뉴 추천 서비스. 현재 main은 FastAPI와 Streamlit을 독립적으로 실행한다. 기존 HTML 화면과 카카오 연동은 demo 브랜치에 보존했다.

- [실행과 환경 설정](QUICKSTART.md)
- [인수인계 및 테스트](guide/CODEX_HANDOFF.md)
- [Google Maps 설정과 사용량 관리](guide/PLACES.md)
- [이미지 저장 방식 검토](guide/STORAGE_DESIGN.md)

## 구조

| 위치 | 역할 |
|---|---|
| backend/app/main.py | FastAPI 초기화, 예외 처리, CORS, OAuth/이메일 인증 복귀 |
| backend/app/routers | auth, me, chat, menus, places, reviews, admin |
| backend/app/schemas.py | 공통 Pydantic 요청 모델. 추천 가중치 규칙은 ranking.py에서 검증 |
| backend/app/deps.py | Depends로 회원, 선택적 로그인, 운영 권한 확인 |
| backend/app/services | 대화와 음식점 검색 처리 |
| backend/app/db.py, sessions.py, redis_client.py | Supabase RLS 요청, HttpOnly 세션 발급과 갱신, Redis 연결 |
| frontend/streamlit_app.py, common.py | 화면 전환과 FastAPI 요청 |
| frontend/views | 추천, 지도, 프로필과 리뷰, 운영 센터 |
| frontend/browser.js | 브라우저 쿠키 발급에 필요한 인증 폼과 GPS 연동 |
| sql | 기존 DB 정의와 신규 환경용 SQL. 공유 DB에 재적용 금지 |

## 사용 흐름

홈에서 식사 스타일과 종류를 고르고 메뉴를 추천받는다. 다시 추천하거나 조건을 입력하고, 선택한 메뉴로 주변 음식점을 찾는다. 위치 또는 역 이름을 사용하며 지도 번호와 목록, 전화, 외부 지도를 제공한다. 리뷰는 기본 비공개다. 내 정보에서 프로필, 연결 계정, 리뷰를 관리한다.

운영 센터에는 운영 현황, 회원 관리, 추천 메뉴, 예시 맛집, 공개 리뷰, 시스템, 작업 기록, 음식점 추천 화면이 있다. 운영자는 허용된 화면만 보며 API도 권한을 다시 검사한다. 위임은 실제 계정의 세션을 종료하므로 테스트 용도로 사용하지 않는다.

이전 가이드와 PDF는 demo 기준 자료다. 현재 실행 명령, 인증 복귀 주소, 지도 설정은 위 링크를 우선한다.
