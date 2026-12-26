# 새 Windows PC에서 이어서 작업하기

목표는 새 PC의 `C:\meal`에서 **기존 MEALMATE 서버와 Redis에 연결**하는 것입니다. 기존 DB에 SQL을 재실행하거나 초기 데이터를 다시 넣을 필요가 없습니다.

## 1. v0.9.4 소스 준비

Git에 올린 뒤에는 새 PC에서 비어 있는 경로에 복제합니다. Git을 쓰지 않는 경우 전달받은 MEALMATE-v0.9.4-source.zip의 meal 폴더를 사용합니다. 두 방식 중 하나만 선택합니다.

```powershell
$repo = Read-Host '팀 저장소 주소'
git clone $repo C:\meal
Set-Location C:\meal
git log -1 --oneline
code .\meal.code-workspace
```

ZIP에서는 .vscode와 .env.example이 보이는지 확인하세요. 실행 후 /openapi.json의 info.version이 0.9.4인지 확인합니다. 다른 버전이라면 실행 중인 서버와 소스 위치를 먼저 확인합니다.

### 이동할 자료

- [ ] 소스 ZIP의 `meal` 폴더를 `C:\` 아래에 풀어 `C:\meal\app\main.py`가 되도록 합니다. 이미 같은 폴더가 있다면 덮어쓰지 말고 별도 폴더에서 변경 사항을 비교합니다. 이 경우 예시의 루트 경로를 바꿔 사용합니다.
- [ ] 소스를 직접 옮긴다면 `app`, `supabase`, `tests`, `.vscode`, 루트의 README.md, QUICKSTART.md, guide 폴더, `.env.example`, `.gitignore`, `meal.code-workspace`, `pyproject.toml`, `uv.lock`, `.python-version`, `requirements*.txt`, `package*.json`, `pytest.ini`를 포함합니다. 팀 문서 폴더 docs도 함께 옮깁니다.
- [ ] `.env`는 소스 ZIP에 없습니다. 본인이 관리하는 안전한 비밀 저장소를 통해 값을 복구합니다. `.venv`, `node_modules`, `work`, `__pycache__`, `data` 전체를 복사하지 않습니다. `data`에는 기존 백업과 PC별 Ollama 설치 정보가 있습니다. [Ollama 복구](OLLAMA_SETUP.md)는 선택입니다.
- [ ] Windows용 [Python 3.14](https://www.python.org/downloads/windows/), [VS Code](https://code.visualstudio.com/) 및 Microsoft Python·Python Debugger 확장을 설치합니다. 개발 테스트에는 [Node.js](https://nodejs.org/en/download)도 필요합니다. 확인한 버전은 Python 3.14.6, Node.js 26.13.1, npm 11.20.0입니다.

## 2. 가상환경과 패키지

### A. uv로 설치 (권장)

[uv 설치 안내](https://docs.astral.sh/uv/getting-started/installation/)에 따라 설치 후 새 PowerShell을 엽니다. 기존 서버를 중지하고 작업하세요. 동기화하면 프로젝트의 .venv가 잠금 파일에 맞춰지고 별도로 설치한 패키지가 제거될 수 있습니다.

```powershell
Set-Location -LiteralPath 'C:\meal'
uv --version
uv sync --locked
uv run --locked python --version
```

Python 3.14 계열을 사용합니다. 정상 실행되면 3단계로 이동합니다. 개발 의존성을 제외하려면 `uv sync --locked --no-dev`를 사용하고 실행할 때도 `uv run --locked --no-dev`를 사용하세요. 패키지를 변경할 때는 `uv sync`를 실행하고 잠금 파일 변경 사항을 함께 검토합니다.

### B. 기존 pip 방식

PowerShell에서 실행합니다. `py -3.14`가 없다면 3.14를 설치하거나 아래 대체 경로를 사용합니다. 기존 `.venv`가 있는 PC에서는 그대로 덮어쓰지 마세요. [Python 가상환경 공식 안내](https://docs.python.org/3.14/library/venv.html)

```powershell
Set-Location -LiteralPath 'C:\meal'
Test-Path -LiteralPath '.\app\main.py'
py -3.14 --version
```

첫 결과가 True이고 3.14.x가 확인되면 진행합니다.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

런처에서 찾지 못하지만 Anaconda 등으로 **Python 3.14**가 설치되어 있다면 다음 예시로 위 첫 줄만 대체합니다. 실제 경로가 맞는지 버전을 먼저 확인하세요.

```powershell
$PythonExe = Join-Path $env:USERPROFILE 'anaconda3\python.exe'
& $PythonExe --version
& $PythonExe -m venv .venv
```

기존 PC도 기본 `python`과 프로젝트의 Python이 서로 다릅니다. 이후 명령은 항상 `.\.venv\Scripts\python.exe`를 사용합니다. `pip check`에서 의존성 오류가 없으면 다음으로 넘어갑니다. 고정 버전이 설치되지 않으면 Python 버전과 패키지 저장소를 먼저 확인합니다.

## 3. 설정 복구

```powershell
Set-Location -LiteralPath 'C:\meal'
if (-not (Test-Path -LiteralPath '.env')) {
    Copy-Item -LiteralPath '.env.example' -Destination '.env'
}
code .env
```

`code` 명령이 없으면 VS Code 탐색기에서 `.env`를 여세요. [환경변수 전체표](ENV_SETUP.md)를 보고 입력합니다. 먼저 Supabase 3개 값과 Redis 연결 정보를 복구하세요. Gemini 결제 상태를 확인하기 전에는 `GEMINI_FREE_CONFIRMED=false`로 둡니다. Google OAuth 비밀값은 Supabase에 있으므로 새 PC의 앱에 복사하지 않습니다.

## 4. 개발 인계 완료 확인

1. [빠른 실행](../QUICKSTART.md)으로 시작하고 로그인·추천·관리자 접근을 확인합니다. 이전 브라우저의 로그인 쿠키를 옮기지 말고 다시 로그인합니다.
2. 개발을 이어간다면 [테스트 설치 및 실행](TESTING.md)도 진행합니다.
3. VS Code에서 이 프로젝트를 열고 새 Codex 세션에 [인수인계 첫 메시지](CODEX_HANDOFF.md)를 붙여 넣습니다.

새 PC의 `127.0.0.1`은 새 PC 자신을 가리킵니다. 두 PC가 같은 Supabase·Redis를 쓰면 회원·리뷰·운영 설정·캐시·호출 한도가 공유됩니다. 실제 계정 삭제나 테스트 데이터 삽입으로 확인하지 마세요.

[문서 목록](../README.md)
