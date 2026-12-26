# MEALMATE · 다른 PC의 Codex 인수인계

**기준 버전 0.9.4** · Windows PowerShell · [팀 기능·기술 명세 PDF](../docs/MEALMATE-v0.9.4.pdf)

## 새 Codex 세션에 바로 붙여 넣기

> MEALMATE 기존 작업을 이어서 진행해 줘. guide/CODEX_HANDOFF.md와 README.md를 먼저 읽고 현재 루트, 코드 버전, 실행 중인 서버, 가상환경, 테스트 상태를 확인해 줘. 누락된 환경변수 이름만 알려 줘. 운영 DB에 SQL이나 시드를 다시 넣지 말고 계정과 권한을 유지해 줘. 무료 플랜을 유지하고 실제 계정 위임은 하지 마. 내가 지정한 다음 기능을 구현한 뒤 테스트와 남은 사항을 한국어로 보고해 줘.

루트는 meal.code-workspace와 app이 있는 폴더입니다. [새 PC 설치](NEW_PC_SETUP.md)에 따라 Git 복제본 또는 v0.9.4 소스 ZIP을 사용합니다. 이전 ZIP에는 최신 기능이 없습니다. 비밀값은 별도로 복구합니다.

## 1. 재개 순서

1. `Get-Location`, `Get-ChildItem -Force -Name`, `Test-Path .\app\main.py`를 확인합니다. 원본 경로에 Git 이력이 있다고 가정하지 않습니다. 기존 파일과 사용자의 변경을 보존합니다.
2. [새 PC 설치](NEW_PC_SETUP.md) → [환경변수 목록](ENV_SETUP.md) → [VS Code·PowerShell 실행](../QUICKSTART.md). 기본 python이 3.15일 수 있습니다. 이 프로젝트는 3.14.6 가상환경에서 검증했습니다.
   - uv 환경은 루트에서 `uv sync --locked`로 복원합니다. Python 3.14와 dev 그룹을 사용하며, Node.js 의존성은 `npm.cmd ci --ignore-scripts`로 준비합니다. 기존 pip 방식과 혼용하지 않습니다.
3. 포트 8000 사용 중이면 `(Invoke-RestMethod 'http://127.0.0.1:8000/openapi.json').info`로 서비스와 버전을 확인합니다. 기존 서버 PID는 재사용하지 않습니다. 다른 PC로 프로세스나 쿠키는 이동하지 않습니다.
4. [검증 명령](TESTING.md)으로 테스트합니다. 서버와 테스트 실행에 사용하는 Python은 `.\.venv\Scripts\python.exe`입니다. 테스트용 Node.js와 npm 의존성도 필요합니다.
5. 사용자 요청과 관련된 파일만 수정합니다. 공유 운영 DB 변경, 영구 삭제, 계정 통합, 권한 변경, 과금 설정, 외부 배포 전에는 영향과 대상부터 확인합니다. 정기 보고는 짧게 합니다.

## 2. 구현 현황과 파일 지도

| 기능 | 구현 상태와 주요 파일 |
|---|---|
| 실행·화면 | FastAPI, Uvicorn, 빌드 없는 HTML/CSS/ES 모듈. `app/main.py`, `app/static/index.html`, `app/static/app.js`, `style.css`. 800px 이하 단열·하단 내비게이션 |
| 인증 | Supabase Auth 이메일 인증, PKCE, 비밀번호 복구, 프로필, 로그아웃·탈퇴. `app/accounts.py`, `sessions.py`, `app/static/reviews.js`. 브라우저에는 HttpOnly 세션 쿠키만 전달 |
| 소셜 | Google 실로그인과 네이버 기존 계정 연결 확인. app/naver.py, app/check_naver.py, app/static/providers.js. 네이버 단독 재로그인과 공개 검수는 추가 확인 |
| 리뷰 | 회원별 CRUD, 공개·비공개, 신고, 추천 메뉴·주문 메뉴·판매 응답·만족도. 프로필 사진은 지원, 리뷰 사진 저장은 미구현 |
| 운영 센터 | `app/admin.py`, `app/console/index.html`, `app/static/console.js`와 `console.css`. 운영 현황·회원·메뉴·예시 맛집·리뷰·시스템·작업 기록·추천 설정 8개 화면 |
| 추천 | `POST /api/chat`, `app/chat.py`, `menu.py`, `ai_providers.py`, `local_model.py`. Gemini → Ollama → 규칙 추천. 문맥·기피 음식·직전 순번·중복 회피, 채팅 일일 한도와 캐시 |
| 실검색 | `POST /api/places`와 `POST /api/places/map`, `app/restaurants.py`, `ranking.py`, `app/static/place-map.js`. 카카오 실검색·정적 지도·번호 마커·필터·경로 및 자체 리뷰 기반 점수. 구형 `GET /api/places`는 예시 전용 |
| 운영 저장소 | `app/operations.py`, `catalog_cache.py`, `supabase/operations.sql`. 메뉴·설정·통계·이력·신고는 Supabase. Redis는 세션·집계·캐시·요청 제한. 메뉴 캐시 60초, 관리 변경 시 무효화 |
| 테스트 | `tests/conftest.py`, `tests/operations.mjs` 및 `tests/test_*.py`, `tests/*.test.mjs`. 기준 Python 64개 및 npm 5단계 성공. 모의 검증과 실연동을 구분 |

## 3. 그대로 유지할 결정

- 기존 Supabase MEALMATE에는 [SQL 5개](SUPABASE_SETUP.md)가 적용됐습니다. 새 PC에서는 초기화하지 않습니다. SQLite는 제거됐습니다.
- 권한은 DB에서 실시간 판정합니다. app.admin.owner_id()가 현재 최고 관리자를 조회합니다. 기존 MEAL_OWNER_ID는 사용하지 않습니다. Google 별도 계정과 이메일 계정을 자동으로 합치지 않습니다.
- 무료 사용 우선입니다. Gemini는 미결제 프로젝트를 확인할 때만 사용합니다. 결제 계정 추가, 유료 API 활성화, OpenAI 대체 호출은 하지 않습니다. Ollama는 선택 사항이며 `127.0.0.1:11439`의 `qwen3:4b`를 사용합니다.
- 실제 `.env`, 인증 토큰, 개인 계정, 클라이언트 비밀키, 운영 백업, 모델 폴더, `work`의 임시 스크립트는 인계 ZIP에 포함하지 않습니다. 기존 앱은 `.env.example`에서 자동으로 키를 만들지 않습니다.
- 공개 URL이 아닌 로컬 개발 서비스입니다. 위치 좌표를 검색 기록으로 영구 저장하지 않습니다. 지도는 정적 이미지와 자체 마커를 사용합니다.

## 4. 최근 변경과 인수인계

- 서비스 표기는 MEALMATE로 통일합니다. 기존 시안 이미지는 유지합니다. README.md와 QUICKSTART.md는 루트, 나머지 안내서는 guide/, 팀 기능·기술 명세 PDF는 docs/에 보관합니다.

- v0.9.2에서 최고 관리자 위임과 이력 저장을 도입했습니다. v0.9.3부터 비밀번호 없이 로그인 후 10분 안에 기존 관리자로 위임합니다. 두 계정의 앱 세션이 종료됩니다. 운영 DB에서 위임 성공 여부는 추정하지 말고 [관리자 안내](ADMIN_SETUP.md)를 참고합니다.
- v0.9.4는 관리자 조회 병렬화, 회원 취향 조회와 장소 검색 동시 처리, 통계 후처리, 정적 파일 압축 및 재검증을 적용했습니다. [테스트와 측정 결과](TESTING.md)를 참고합니다.
- 서버 실행은 [빠른 실행](../QUICKSTART.md), 설정은 [환경변수 목록](ENV_SETUP.md)을 따릅니다. 새 PC에서는 Python 3.14 가상환경과 npm 패키지를 새로 설치합니다. npm 설치는 Python 테스트에도 필요합니다.

## 5. 다음 작업 후보

1. 검증용 계정으로 네이버 단독 재로그인 및 연결 해제, 모바일 GPS·터치 화면을 점검합니다. 운영 최고 관리자 위임은 사용자 결정 사항입니다.
2. 즐겨찾기와 최근 기록의 저장 기간·삭제 정책 및 접근 권한을 설계하고 마이페이지를 확장합니다. 이후 개인화 추천과 리뷰 사진 기능을 검토합니다.
3. 외부 배포 전 네이버 검수와 토큰 폐기 요건, 이미지 사용 권리, 개인정보 안내, HTTPS와 OAuth 복귀 주소, 비용 한도 및 로그를 확인합니다.

이 목록은 후속 후보입니다. 다음 작업은 사용자의 요청에 따라 선택합니다.
