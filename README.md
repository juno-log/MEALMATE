# MEALMATE

취향에 맞는 메뉴를 고르고 Google Maps에서 주변 식당을 찾는 서비스입니다. Python 3.11 기반 FastAPI 서버와 Streamlit 화면을 별도 프로세스로 실행합니다.

**[빠른 시작](QUICKSTART.md) · [Git 개발 흐름](guide/GIT_WORKFLOW.md) · [테스트](guide/TESTING.md)**

## 처음 시작한다면

| 상황 | 읽을 문서 |
|---|---|
| 저장소를 클론하고 dev에서 개발 | [브랜치 생성·전환·커밋·푸시](guide/GIT_WORKFLOW.md) |
| 기존 팀 개발 환경에 합류 | [설치와 실행](QUICKSTART.md), [환경변수](guide/ENV_SETUP.md), [Redis](guide/REDIS_SETUP.md) |
| 새 Supabase 프로젝트 구성 | [SQL 순서와 Storage](guide/SUPABASE_SETUP.md), [회원 인증](guide/AUTH_SETUP.md) |
| 선택 기능 연결 | [Google 로그인](guide/GOOGLE_SETUP.md), [네이버 로그인](guide/NAVER_SETUP.md), [지도](guide/PLACES.md), [AI 추천](guide/AI.md) |
| 운영·유지보수 | [관리자 설정과 운영 센터](guide/ADMIN.md), [개발 인수인계](guide/CODEX_HANDOFF.md) |

## 서비스 흐름

1. 음식 종류와 식사 스타일, 원하는 음식을 입력합니다. 채팅은 등록 메뉴 안에서 후보를 고릅니다. AI를 꺼도 규칙 기반 추천을 사용할 수 있습니다.
2. 메뉴를 선택하고 출발지나 현재 위치를 지정합니다. Google Maps 연동 시 주변 음식점, 지도, 이동 시간과 자체 리뷰를 확인합니다.
3. 로그인한 회원은 프로필, 사진, 연결 계정과 리뷰를 관리합니다. 리뷰는 기본 비공개이며 공개한 리뷰만 매장별 집계에 들어갑니다.
4. 운영 권한이 있으면 **내 정보 → 운영 센터 열기**에서 회원·메뉴·리뷰 관리와 운영 지표를 확인합니다. 역할에 따라 보이는 화면이 다릅니다.

## 코드 위치

| 경로 | 담당 기능 |
|---|---|
| [frontend/](frontend/README.md) | Streamlit 화면, 서버 간 API 호출, 브라우저 인증 및 위치 요청 |
| [backend/app/main.py](backend/app/main.py) | FastAPI 생성, 라우터 등록, 요청 검증, 인증 복귀 |
| [routers](backend/app/routers/), [schemas.py](backend/app/schemas.py), [deps.py](backend/app/deps.py) | API, 입력 모델, 세션과 운영 권한 의존성 |
| [services](backend/app/services/) | 채팅, 주변 음식점 검색, WebP 저장과 정리 |
| [ranking.py](backend/app/ranking.py), [google_maps_client.py](backend/app/google_maps_client.py) | 매장 점수, Google 요청 및 호출 제한 |
| [sessions.py](backend/app/sessions.py), [operations.py](backend/app/operations.py) | Redis 세션, Supabase 운영 데이터와 통계 |
| [sql/](sql/) | 신규 설치 및 기존 DB 변경용 SQL |

백엔드 주소는 [API 문서](http://127.0.0.1:8001/docs), 사용자 화면은 [Streamlit](http://127.0.0.1:8502/)입니다. 현재 구조의 기준은 `main`입니다. `demo`는 이전 버전 보관용입니다.
