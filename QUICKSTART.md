# MEALMATE 빠른 실행

**기존 PC**에서는 아래 세 방법 중 하나만 사용하세요. **새 PC**에서는 먼저 [새 PC 설치](guide/NEW_PC_SETUP.md)를 진행합니다. 다른 Codex 세션에는 [인수인계 문서](guide/CODEX_HANDOFF.md)를 첫 번째로 읽도록 요청하세요.

## 0. 먼저 실행 여부 확인

[서비스 홈](http://127.0.0.1:8000/)이 열리면 [API 버전](http://127.0.0.1:8000/openapi.json)에서 `info.title`이 ‘MEALMATE’인지 확인합니다. 맞으면 이미 실행 중입니다. 앱을 두 번 시작하지 마세요. 브라우저 탭을 닫아도 서버는 계속 실행됩니다.

## 1A. VS Code로 실행

1. VS Code → **파일 → 파일에서 작업 영역 열기**에서 `C:\meal\meal.code-workspace`를 선택합니다. 파일 하나만 열어서는 실행 설정이 보이지 않을 수 있습니다.
2. 처음이라면 확장 탭에서 Microsoft **Python**과 **Python Debugger** 설치 상태를 확인합니다. Ctrl+Shift+P → Python: Select Interpreter → `C:\meal\.venv\Scripts\python.exe`를 선택합니다.
3. Ctrl+Shift+D → **MEALMATE · FastAPI** → **F5**. 터미널에서 `Uvicorn running on http://127.0.0.1:8000`을 확인합니다. 브라우저가 자동으로 열리지 않으면 [홈](http://127.0.0.1:8000/)을 누릅니다.
4. 종료는 **Shift+F5**입니다. 코드 또는 `.env`를 바꿨다면 중지 후 다시 F5를 누릅니다.

PowerShell에서 작업 영역을 여는 명령은 `code C:\meal\meal.code-workspace`입니다. `code`가 인식되지 않으면 1번의 메뉴로 여세요. [.vscode/launch.json](.vscode/launch.json) · [VS Code 디버깅](https://code.visualstudio.com/docs/python/debugging)

## 1B. PowerShell로 실행

아래 두 줄을 같은 창에 붙여 넣고 서버가 실행되는 동안 창을 열어 두세요. 별도 가상환경 활성화나 실행 정책 변경은 필요 없습니다.

```powershell
Set-Location -LiteralPath 'C:\meal'
.\.venv\Scripts\python.exe -B -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

서버가 시작되면 브라우저에서 [홈](http://127.0.0.1:8000/)을 엽니다. 종료하려면 이 창에서 **Ctrl+C**를 누릅니다. 개발 중 자동 재시작이 필요하면 기존 명령 맨 끝에 `--reload --reload-dir app`을 붙입니다. 인증 코드가 URL에 포함될 수 있어 접근 로그는 끈 상태로 둡니다.

## 1C. uv로 실행

[uv 설치](https://docs.astral.sh/uv/getting-started/installation/) 후 새 PowerShell에서 `uv --version`을 확인합니다. 기존 서버가 실행 중이면 먼저 종료하세요. 새 PC는 [설정 복구](guide/NEW_PC_SETUP.md) 후 시작합니다.

```powershell
Set-Location -LiteralPath 'C:\meal'
uv sync --locked
uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

개발 의존성까지 설치됩니다. 테스트 전에는 [Node.js 패키지 설치](guide/TESTING.md)도 필요합니다. VS Code에서는 동기화만 마치고 1A의 F5로 실행해도 됩니다.

## 2. 별도 PowerShell에서 확인

```powershell
Set-Location -LiteralPath 'C:\meal'
(Invoke-RestMethod 'http://127.0.0.1:8000/openapi.json').info
Invoke-RestMethod 'http://127.0.0.1:8000/api/auth/providers'
.\.venv\Scripts\python.exe -X utf8 -B -m app.check_redis
```

- 앱 버전 **0.9.4**. Google과 네이버 제공자를 설정했습니다. 제공자 설정 조회와 실계정 로그인은 구분해서 확인합니다.
- 홈 → 메뉴 추천에서 ‘갈비탕’ 입력 → 맛집 찾아보기 → 출발지 ‘독산역’으로 검색합니다. 실검색은 카카오 호출량이 차감됩니다. 검색 없이 자동 테스트만 하려면 [테스트 절차](guide/TESTING.md)를 참고하세요.
- [관리자](http://127.0.0.1:8000/admin)는 권한이 있는 기존 계정으로 로그인합니다. [API 문서](http://127.0.0.1:8000/docs)에서 실행한 쓰기 요청은 실제 데이터를 바꿀 수 있습니다.

## 3. 자주 막히는 지점

| 증상 | 확인 순서 |
|---|---|
| 10048, 포트 사용 중 | `Get-NetTCPConnection -LocalPort 8000 -State Listen`으로 PID 확인 → 기존 서비스면 그대로 사용 → 재시작이 필요하면 실행한 창에서 정상 종료. 모르는 프로세스는 중지하지 않기 |
| python.exe 없음, 모듈 오류 | [새 PC 설치](guide/NEW_PC_SETUP.md)에서 가상환경·의존성 확인 |
| 홈은 열리지만 추천 실패 | [Supabase](guide/SUPABASE_SETUP.md) 서버 키와 운영 함수, [환경변수](guide/ENV_SETUP.md) 확인 |
| 로그인 403, 인증 후 복귀 실패 | `localhost`와 `127.0.0.1` 혼용 금지. 포트와 끝 슬래시는 [주소표](guide/ENV_SETUP.md) 확인 |
| 세션 503 | [Redis 진단](guide/REDIS_SETUP.md) 후 서버 재시작 |
| 지도·AI만 실패 | [카카오](guide/KAKAO_SETUP.md) · [Gemini](guide/GEMINI_SETUP.md) · [Ollama](guide/OLLAMA_SETUP.md) 확인 |

[문서 목록](README.md) · [다른 PC로 옮기기](guide/NEW_PC_SETUP.md)
