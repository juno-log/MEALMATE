# MEALMATE 개발 인수인계

**먼저 확인할 것**  이 문서를 작성한 PC에는 커밋하지 않은 구현과 테스트가 있습니다. 새로 클론했다면 아래 파일이 있는지 확인하세요. 빠진 파일이 있으면 담당자에게 작업본이 포함된 커밋을 확인한 뒤 이어서 개발합니다.

[실행](../QUICKSTART.md) · [Git 작업 순서](GIT_WORKFLOW.md) · [환경변수](ENV_SETUP.md) · [DB와 Storage](SUPABASE_SETUP.md) · [테스트](TESTING.md)

## 1. 작업본 확인

인수인계 시점의 로컬 경로는 `C:\meal\MEALMATE`입니다. 다른 PC에서는 클론한 폴더를 기준으로 합니다. 아래 명령은 저장소 루트의 PowerShell에서 실행합니다.

```powershell
git status -sb
git log -1 --oneline
git diff --stat
git diff --cached --stat
git ls-files --others --exclude-standard
```

- **현재 PC** — 로컬 main의 기준 커밋은 `ed5858d`입니다. 로컬에 기록된 origin/main보다 두 커밋 앞서며, 이후 변경은 아직 커밋하지 않았습니다. 원격의 최신 상태는 확인하지 않았습니다.
- **새 PC** — [Git 가이드](GIT_WORKFLOW.md)에서 팀이 공유한 기준 버전과 dev 유무를 확인합니다. dev는 이번 작업에서 생성하지 않았습니다. 기존 demo는 이전 버전 보관용입니다.
- **공유 전 확인** — 아래 7개는 작성 당시 미추적 파일입니다. `git diff`만으로는 보이지 않습니다. 특히 이미지 라우터와 대시보드 파일이 빠지면 앱이 시작되지 않을 수 있습니다.

| 영역 | 함께 전달할 파일 |
|---|---|
| 사진 API | [images.py](../backend/app/routers/images.py), [storage.py](../backend/app/services/storage.py) |
| 사진 테스트 | [백엔드](../backend/tests/test_images.py), [프론트엔드](../frontend/tests/test_images.py) |
| 운영 화면 | [dashboard.py](../frontend/views/dashboard.py) |
| DB와 협업 | [images.sql](../sql/images.sql), [GIT_WORKFLOW.md](GIT_WORKFLOW.md) |

같은 PC에서 이어받으면 기존 수정과 삭제를 보존합니다. 특히 `.vscode/settings.json` 변경과 `docs/MEALMATE-v0.9.4.pdf` 삭제는 별도 변경이므로 커밋 범위를 확인합니다. 비밀키·쿠키·세션 값은 문서나 Git에 포함하지 않습니다.

## 2. 로컬 실행과 첫 점검

인수인계 시점에는 8001과 8502가 모두 중지 상태입니다. Python 3.11과 uv를 사용하며 두 앱은 독립된 가상환경과 잠금 파일을 갖습니다.

1. **팀 개발 DB를 사용하면** 개발용 접속 정보를 받아 [환경 설정](ENV_SETUP.md)을 완료합니다. 기존 DB에 초기 SQL, 시드 또는 최초 관리자 등록을 반복하지 않습니다. **새 DB를 만들 때만** [신규 설치 순서](SUPABASE_SETUP.md)를 따릅니다.
2. FastAPI는 셸 → `backend/.env` → 루트 `.env` 순으로 설정을 읽습니다. 기존 루트 파일을 쓰는 PC에서 빈 backend 설정이 값을 가리지 않도록 주의하세요. 필수 항목은 SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, SUPABASE_SECRET_KEY, REDIS_URL입니다.
3. 아래 두 명령 묶음을 **저장소 루트에서 각각 새 터미널로** 시작합니다. [처음 설치하는 경우](../QUICKSTART.md)에는 Python과 설정 파일 준비부터 확인합니다.

**터미널 A · FastAPI**

```powershell
Set-Location backend
uv sync --locked
uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8001 --no-access-log
```

**터미널 B · Streamlit**

```powershell
Set-Location frontend
uv sync --locked
uv run --locked streamlit run streamlit_app.py
```

[API 상태](http://127.0.0.1:8001/health)와 [화면 상태](http://127.0.0.1:8502/_stcore/health)를 확인합니다. [홈](http://127.0.0.1:8502/)에서 국밥 입력 → 메뉴 추천받기 → 맛집 찾아보기까지 진행합니다. 외부 호출 없이 기본 추천을 점검하려면 시작 전 백엔드 셸에서 `$env:AI_ENABLED="false"`로 설정하고 지도 검색 전까지만 진행합니다. 종료는 각 터미널에서 Ctrl+C입니다.

## 3. 기능별 진입점

| 작업 | 첫 확인 위치 | 동작과 주의사항 |
|---|---|---|
| API와 화면 연결 | [main.py](../backend/app/main.py), [common.py](../frontend/common.py), [Swagger](http://127.0.0.1:8001/docs) | 라우터 등록, 요청 출처와 크기 제한, 쿠키 전달을 확인합니다. 입력은 [schemas.py](../backend/app/schemas.py), 권한은 [deps.py](../backend/app/deps.py)에서 검증합니다. |
| 로그인과 세션 | [auth.py](../backend/app/routers/auth.py), [sessions.py](../backend/app/sessions.py), [browser.js](../frontend/browser.js) | 이메일·Google·네이버 인증 후 FastAPI가 Redis 세션을 발급합니다. login_method는 현재 세션의 로그인 수단입니다. [인증 주소](AUTH_SETUP.md)와 [Redis 검사](REDIS_SETUP.md)를 확인하세요. |
| 메뉴 추천 | [chat.py](../backend/app/services/chat.py), [menu.py](../backend/app/menu.py), [AI 설정](AI.md) | POST /api/chat은 대화형, POST /api/recommend는 규칙 기반입니다. 홈의 로컬 전용 스위치는 제거됐고 서버 설정에 따라 Gemini에 입력이 전달될 수 있습니다. |
| 매장 검색 | [places.py](../backend/app/services/places.py), [지도 클라이언트](../backend/app/google_maps_client.py), [ranking.py](../backend/app/ranking.py) | POST /api/places와 POST /api/places/map을 사용합니다. 예시 매장 GET API와 매장 AI 재평가는 제거했습니다. 새 리뷰 키는 google:g 뒤에 소문자 16진수 64자입니다. |
| 프로필·메뉴 사진 | [사진 API](../backend/app/routers/images.py), [저장 처리](../backend/app/services/storage.py), [회원 화면](../frontend/views/account.py) | multipart의 file과 payload를 받습니다. 프로필은 비공개 경로, 메뉴는 공개 URL을 저장합니다. DB 저장 성공 후 이전 파일을 정리합니다. |
| 운영 센터 | [관리 API](../backend/app/routers/admin.py), [관리 화면](../frontend/views/admin.py), [대시보드](../frontend/views/dashboard.py) | 내 정보 → 운영 센터 열기. [역할별 접근](ADMIN.md), 최근 7일 활동, 최근 32일 지도 사용량을 확인합니다. |

## 4. DB 적용 상태와 검증 범위

- **기존 프로젝트에서 확인한 작업** — 비공개 meal-avatars와 공개 meal-menus 버킷을 생성했습니다. 프로필 경로 제약을 적용했고 기존 사진 2건을 WebP로 이전해 픽셀 일치와 DB 갱신을 확인했습니다. 다른 프로젝트에서는 버킷 설정을 별도로 확인합니다.
- **로컬에만 반영된 변경** — 이후 정리한 [SQL 파일 6개](../sql/)는 운영 DB에 일괄 적용하지 않았습니다. 특히 [신규 리뷰 등록 정책](../sql/ranking.sql), [메뉴 전용 운영 RPC](../sql/operations.sql), [최초 소유자 검사](../sql/ownership.sql)는 대상 DB와 비교한 뒤 적용 범위를 결정하세요.
- **마지막 자동 검증** — 백엔드 73개, 프론트엔드 12개와 PGlite SQL 테스트가 통과했습니다. 두 uv.lock 검사도 통과했습니다. 당시 PC에는 npm.cmd가 없어 설치된 PGlite로 backend에서 `node tests/schema.test.mjs`를 실행했습니다. 새 PC에서는 [테스트 설치 절차](TESTING.md)를 따릅니다.
- **실제 호출 확인** — 서울역 주변 돼지국밥 검색, 식당 목록과 지도 표시, 매장 중심 이동·전체 지도 복귀, 대중교통 응답을 확인했습니다. 이후 매장 점수와 SQL 정리까지 반영한 버전은 자동 테스트로 검증했습니다.

## 5. 다음 작업 후보

| 우선 확인할 항목 | 재현 및 완료 기준 |
|---|---|
| 실제 로그인 화면의 사진 저장 | 개발 계정으로 프로필 등록 → 교체 → 새로고침 → 제거를 진행합니다. 본인만 조회되는지, 이전 파일과 DB 참조가 함께 정리되는지 확인합니다. 실제 회원 사진은 테스트에 사용하지 않습니다. |
| 관리자 화면과 권한 | 예시 데이터로 화면을 확인한 상태입니다. 개발용 관리자 계정에서 7개 화면이 열리고 운영자에게는 허용된 4개만 보이는지 확인합니다. 운영 계정의 권한 변경·탈퇴·위임은 시험하지 않습니다. |
| 도보 경로가 없는 경우 | 서울역 주변에서 도보 요청이 HTTP 200이어도 시간이 없었습니다. 현재 경로 미확인 매장은 시간 필터에서 제외됩니다. 이동 수단을 ‘사용 안 함’으로 바꿔 비교하세요. 직선거리 기반 시간 추정은 보류한 상태입니다. |

**지도 호출 차단 시** 이 PC의 루트 설정은 인수인계 당시 `GOOGLE_MAPS_FREE_CONFIRMED=false`였습니다. 이전 실연동은 서버 프로세스에서만 임시 활성화했습니다. 재시작 후 차단되면 [지도 설정](PLACES.md)과 Redis 연결을 먼저 점검하세요. 앱 카운터는 Google 결제 계정 전체의 무료 잔여량을 보장하지 않습니다.

## 6. 다음 인수인계 전

작업한 브랜치와 커밋, 미커밋 파일, 실제 DB 적용 여부, 실행한 테스트와 미검증 항목, 서버 실행 상태를 갱신합니다. `git diff --check`와 `git status -sb`를 확인하고 [Git 가이드](GIT_WORKFLOW.md)에 따라 공유합니다.
