# MEALMATE

**v0.9.4** · FastAPI 기반 반응형 웹 앱 · Windows 개발 환경

| 지금 할 일 | 먼저 열 문서 |
|---|---|
| 기존 PC에서 즉시 실행 | [VS Code F5 / PowerShell 빠른 실행](QUICKSTART.md) |
| 다른 PC로 이동 | [설치와 소스 이전](guide/NEW_PC_SETUP.md) → [환경변수 표](guide/ENV_SETUP.md) |
| 새 Codex 세션 시작 | [인수인계 문서와 복사할 첫 메시지](guide/CODEX_HANDOFF.md) |
| 수정 후 검증 | [테스트 설정 및 명령](guide/TESTING.md) |

[팀 공유용 기능·기술 명세 PDF](docs/MEALMATE-v0.9.4.pdf) · [성능 측정과 검증](guide/TESTING.md)

설치와 실행 안내는 루트의 QUICKSTART.md, 세부 가이드와 인수인계 문서는 [guide](guide/), 팀 명세는 [docs](docs/)에서 확인하세요.

## 항목별 설정 가이드

| 항목 | 설정 | 추가 참고 |
|---|---|---|
| 서버와 개발 도구 | [Python · VS Code · PowerShell](QUICKSTART.md) | [새 환경 만들기](guide/NEW_PC_SETUP.md) |
| DB·인증 서버 | [Supabase 설정](guide/SUPABASE_SETUP.md) | [이메일 가입·복구·프로필](guide/AUTH_SETUP.md) |
| 로그인 세션·캐시 | [Redis 설정](guide/REDIS_SETUP.md) | [환경변수](guide/ENV_SETUP.md) |
| 로그인 제공자 | [Google 설정](guide/GOOGLE_SETUP.md) | [네이버 설정 및 검수](guide/NAVER_SETUP.md) |
| 운영 센터 | [관리자 설정](guide/ADMIN_SETUP.md) | [기능과 권한표](guide/ADMIN.md) |
| AI 메뉴 추천 | [Gemini](guide/GEMINI_SETUP.md) · [Ollama](guide/OLLAMA_SETUP.md) | [추천 동작과 한도](guide/AI.md) |
| 음식점과 지도 | [카카오맵 설정](guide/KAKAO_SETUP.md) | [검색·순위·판매 확인](guide/PLACES.md) |

## 실행

새 PC에서는 [설치 안내](guide/NEW_PC_SETUP.md)에 따라 프로젝트 루트에서 `uv sync --locked`로 Python 3.14 개발 환경을 준비하고 `.env`를 별도로 복구합니다. 일반 `uv sync`도 지원합니다. Git에는 `pyproject.toml`, `uv.lock`, `.python-version`을 함께 올립니다.

기존 PC에서 `meal.code-workspace`를 열고 **F5**를 누르거나 PowerShell에서 아래 명령을 실행합니다. 동시에 두 서버를 시작하지 않습니다.

```powershell
Set-Location -LiteralPath 'C:\meal'
.\.venv\Scripts\python.exe -B -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

[서비스](http://127.0.0.1:8000/) · [관리자](http://127.0.0.1:8000/admin) · [API 문서](http://127.0.0.1:8000/docs)

## 회원가입 및 이용

[Supabase 인증과 Google·네이버 등록 안내](guide/AUTH_SETUP.md)

1. http://127.0.0.1:8000/ 에서 로그인 → 회원가입을 누릅니다. 요청한 브라우저에서 이메일의 인증 링크를 연 뒤 프로필을 완성하세요.
2. 비회원도 메뉴를 추천받고 카카오맵 음식점과 공개 리뷰를 볼 수 있습니다. 출발역과 메뉴는 외부 지도 검색에 반영됩니다.
3. 회원은 식당 상세에서 리뷰를 작성하고 내 정보에서 수정하거나 삭제할 수 있습니다. 기본은 비공개이며 전체 공개를 선택하면 닉네임과 내용이 표시됩니다.

## 코드 구성

| 파일 | 역할 |
| --- | --- |
| app/main.py | FastAPI 진입점, 요청 검증, Redis 캐시, 정적 파일 제공 |
| app/sessions.py | Redis 세션 발급·갱신·폐기, Supabase 서버 통신 |
| app/accounts.py | 인증, 프로필, 리뷰, 관리자 권한 API |
| app/menu.py | 6개 분류 36개 메뉴, 키워드 점수와 재추천, 샘플 식당 필터 |
| app/static/index.html, style.css | 화면 틀, 색상, 반응형 레이아웃 |
| app/static/app.js | 화면 전환, 추천 및 맛집 검색 요청 |
| app/static/reviews.js | 동일 출처 FastAPI 호출과 브라우저 화면 상태 관리 |
| supabase/schema.sql | 리뷰 테이블, 소유자별 접근 정책 |
| tests | Python API 테스트와 별도 Node.js 리뷰 테스트 |

브라우저는 POST /api/chat 으로 대화형 추천을 요청하고 POST /api/places 로 주변 음식점을 조회합니다. [카카오맵 키 설정과 동작 방식](guide/PLACES.md)을 확인하세요. POST /api/recommend 는 기존 규칙 추천 전용입니다. 알레르기 안전 여부를 보장하지 않습니다. 장소 검색은 카카오맵 키를 사용합니다. 홈과 돼지국밥 사진은 첨부 시안에 포함된 첫 번째 화면 묶음을 CSS로 부분 표시했습니다. 다른 메뉴는 분류별 아이콘을 사용합니다.

## 운영 참고

- 기존 MEALMATE 데이터베이스는 초기화가 완료됐습니다. 새 PC에는 소스와 별도 연결 설정만 필요합니다.
- 실제 검색은 카카오 REST API를 사용하며 모바일은 800px 이하에서 한 열로 표시됩니다. 프런트엔드 빌드는 없습니다.
- Google 로그인과 기존 계정의 네이버 연결을 확인했습니다. 네이버 단독 재로그인과 공개 전 검수는 별도 점검 대상입니다. 세부 진행 상태는 [인수인계](guide/CODEX_HANDOFF.md)를 기준으로 확인하세요.
