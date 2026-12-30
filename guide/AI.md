# 메뉴 추천 설정

[빠른 시작](../QUICKSTART.md) · [환경변수](ENV_SETUP.md) · [구현](../backend/app/services/chat.py)

## 동작 모드

| 원하는 동작 | backend/.env 설정 |
|---|---|
| 규칙 기반 추천만 사용 | AI_ENABLED=false |
| 로컬 모델 우선 | AI_ENABLED=true, AI_PROVIDER=ollama |
| Gemini 우선 | AI_ENABLED=true, AI_PROVIDER=gemini 및 아래 활성화 조건 |
| Gemini 실패 시 로컬 모델 시도 | AI_FALLBACK_ENABLED=true |

설정 변경 후 FastAPI를 재시작합니다. 화면에서 입력한 문장이 외부 모델로 전달될 수 있으므로 개인 정보는 입력하지 않습니다. 외부 AI를 사용하지 않으려면 서버에서 규칙 전용 또는 Ollama 모드를 선택합니다. Supabase와 Redis 연결은 계속 필요합니다.

### Gemini

[모델 클라이언트](../backend/app/ai_providers.py)의 모델명은 `gemini-3.1-flash-lite`입니다. 개발용 키와 해당 프로젝트의 사용 가능 범위를 확인하세요.

```dotenv
AI_ENABLED=true
AI_PROVIDER=gemini
GEMINI_API_KEY=
GEMINI_FREE_CONFIRMED=false
AI_ALLOW_PAID=false
AI_FALLBACK_ENABLED=true
```

키를 서버에 입력하고 무료 사용 가능 여부를 확인한 경우에만 `GEMINI_FREE_CONFIRMED=true`로 변경합니다. `AI_ALLOW_PAID=false`를 유지합니다. 앱은 외부 계정의 잔여 무료량을 자동으로 확인하지 않습니다. 조건이 맞지 않거나 요청이 실패하면 설정에 따라 로컬 모델 또는 기본 추천을 사용합니다.

### Ollama

앱은 `127.0.0.1:11439`에서 `qwen3:4b`를 찾습니다. Ollama 실행 파일이 PATH에 있는 경우 별도 PowerShell 창에서 아래처럼 실행합니다.

```powershell
$env:OLLAMA_HOST = "127.0.0.1:11439"
$env:OLLAMA_NO_CLOUD = "1"
ollama serve
```

다른 창에서 동일한 주소에 모델을 준비합니다. 모델 다운로드에는 네트워크와 디스크 여유가 필요합니다.

```powershell
$env:OLLAMA_HOST = "127.0.0.1:11439"
ollama pull qwen3:4b
(Invoke-RestMethod http://127.0.0.1:11439/api/tags).models.name
```

Windows에서 별도 설치를 사용하는 경우 [local_model.py](../backend/app/local_model.py)는 AI가 켜져 있고 `backend/data/ollama/ollama.exe`와 해당 폴더의 models 아래에 모델 매니페스트가 있으면 자동 시작을 시도합니다. 실행 파일과 모델은 Git에 포함되지 않습니다. 같은 포트에 서버를 중복 실행하지 마세요.

## 추천 확인

홈에서 취향을 입력하고 **메뉴 추천받기**를 누릅니다. 답변의 출처와 캐시 표시를 확인합니다. 후보가 하나뿐이거나 모델 응답 검증에 실패하면 규칙 추천이 나올 수 있습니다. 맛집 순위는 별도의 [매장 점수](PLACES.md)를 사용합니다.

- `POST /api/chat`은 start, ask, again 동작과 local_only 요청 옵션을 지원합니다. `POST /api/recommend`는 규칙 기반 API입니다.
- 최근 대화 5건을 Redis에 보관합니다. AI_CHAT_TTL 기본값은 1800초, AI_CACHE_TTL은 3600초입니다.
- AI_GUEST_DAILY_LIMIT 기본값은 3, AI_MEMBER_DAILY_LIMIT은 20입니다. 앱 한도는 비회원 요청 IP와 회원 계정 기준입니다.
- **운영 센터 → 운영 현황**에서 호출·실패·캐시 지표를, **시스템**에서 제공자 준비 상태를 확인합니다.
