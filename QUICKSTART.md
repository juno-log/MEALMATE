# 빠른 시작 · Windows PowerShell

[저장소 클론 및 dev 작업](guide/GIT_WORKFLOW.md) 후 `backend`와 `frontend`가 보이는 저장소 루트에서 시작합니다. 각 폴더의 Python 환경과 잠금 파일은 독립적입니다.

## 1. 설치

Git과 uv를 준비합니다. Python 3.11이 없으면 아래 설치 명령으로 준비할 수 있습니다. Node.js와 npm은 [백엔드 테스트](guide/TESTING.md)에 필요합니다.

```powershell
git status -sb
uv --version
uv python install 3.11
uv sync --locked --project backend
uv sync --locked --project frontend
```

## 2. 개발 환경 연결

**기존 팀 DB를 사용한다면** 담당자에게 개발용 Supabase와 Redis 접속 정보를 받아 사용합니다. SQL 실행, 초기 메뉴 등록, 관리자 재지정은 건너뜁니다.

**독립 환경을 새로 만든다면** [Supabase 설치 절차](guide/SUPABASE_SETUP.md)에 따라 스키마와 버킷을 만들고, 아래 환경변수를 채운 뒤 신규 DB에만 초기 메뉴를 등록합니다.

루트와 backend에 모두 설정 파일이 없을 때만 예시를 복사합니다.

```powershell
if (!(Test-Path .\backend\.env) -and !(Test-Path .\.env)) {
    Copy-Item .\backend\.env.example .\backend\.env
}
```

- [환경변수 안내](guide/ENV_SETUP.md)에 따라 `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SECRET_KEY`, `REDIS_URL`을 채웁니다.
- 처음에는 `AI_ENABLED=false`, `GEMINI_FREE_CONFIRMED=false`, `GOOGLE_MAPS_FREE_CONFIRMED=false`로 두고 기본 추천부터 확인합니다.
- [Redis 연결](guide/REDIS_SETUP.md)과 [인증 복귀 주소](guide/AUTH_SETUP.md)를 확인합니다. 로그인에 사용하는 브라우저에서도 호스트를 127.0.0.1로 통일합니다.

## 3. 서버 실행

PowerShell 창 두 개를 **각각 저장소 루트**에서 시작합니다. 현재 작업 폴더가 다르면 먼저 `Set-Location C:\meal\MEALMATE`처럼 자신의 클론 경로로 이동합니다.

**터미널 A · FastAPI**

```powershell
Set-Location backend
uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8001 --no-access-log
```

**터미널 B · Streamlit**

```powershell
Set-Location frontend
uv run --locked streamlit run streamlit_app.py
```

[화면 열기](http://127.0.0.1:8502/) · [API 상태](http://127.0.0.1:8001/health) · [Swagger UI](http://127.0.0.1:8001/docs)

## 4. 확인과 종료

```powershell
Invoke-RestMethod http://127.0.0.1:8001/health
Invoke-RestMethod http://127.0.0.1:8502/_stcore/health
```

상태 응답은 프로세스가 실행 중임을 나타냅니다. 홈에서 **메뉴 추천받기**까지 확인해야 DB와 Redis를 사용하는 경로를 점검할 수 있습니다. 실제 [지도](guide/PLACES.md)와 [AI](guide/AI.md)는 각각 설정합니다. 종료할 때는 두 창에서 각각 Ctrl+C를 누릅니다.

| 증상 | 먼저 확인할 내용 |
|---|---|
| uv sync --locked 실패 | 현재 브랜치, 실행 폴더, Python 3.11, 해당 폴더의 pyproject.toml과 uv.lock 일치 여부 |
| 로그인 후 돌아오지 않음 | Supabase 복귀 URL 끝의 /, 동일 브라우저, 127.0.0.1과 localhost 혼용 여부 |
| 메뉴 조회 실패 | 개발용 서버 키, meal_operations 설치, 메뉴 초기화 여부, Redis 연결 |
| 지도 호출 차단 | 무료 사용 확인 스위치와 API별 남은 한도, 설정 변경 후 백엔드 재시작 여부 |
