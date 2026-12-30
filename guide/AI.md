# MEALMATE 챗봇 운영 안내

[Gemini 설정](GEMINI_SETUP.md) · [Ollama 설치](OLLAMA_SETUP.md) · [문서 목록](../README.md)

## 사용 방법

VS Code에서 meal.code-workspace를 열고 F5로 서버를 시작합니다. 이미 8000번 포트에서 실행 중이라면 서버를 중복 실행하지 않습니다.

1. http://127.0.0.1:8001/ 에서 음식 종류와 스타일을 고르고 원하는 음식을 입력합니다. 예를 들어 “매콤한 국물 요리가 먹고 싶어”라고 입력합니다.
2. 외부 AI에 요청하지 않으려면 시작 전 **로컬 전용**을 선택합니다. 이 경우에도 Redis와 회원 기능은 기존 서버에 연결됩니다.
3. 메뉴 추천받기를 누르면 최대 세 가지 후보와 첫 메뉴의 추천 이유가 표시됩니다. 메뉴 버튼을 누르면 해당 메뉴로 맛집 검색을 시작할 수 있습니다. 맛집 검색은 [카카오맵 키 설정](PLACES.md)이 필요합니다.
4. “그건 말고 가볍게”처럼 이어서 요청하거나 다시 추천을 누릅니다. 새 대화를 시작하면 이전 대화가 추천 문맥에서 제외됩니다.

## 동작 방식

- app/chat.py에서 활성 메뉴를 가져와 선택 조건과 등록된 비선호 음식, 최근 메뉴를 반영합니다. 취향 키워드와 메뉴명은 단순 매칭을 사용하며 알레르기 여부나 재료의 안전성을 판정하지 않습니다.
- app/ai_providers.py는 Gemini 3.1 Flash-Lite를 먼저 호출합니다. 실패하면 로컬 Ollama의 qwen3:4b를 호출하며 응답을 검증할 수 없거나 연결이 실패하면 규칙 추천을 반환합니다. 모델은 관리자가 등록한 후보에서만 선택합니다.
- POST /api/chat은 사이트와 같은 출처 및 X-Meal-Request 헤더를 요구합니다. action은 start, ask, again 중 하나이며 local_only로 외부 AI 호출을 끌 수 있습니다. 기존 POST /api/recommend는 규칙 추천용으로 유지합니다.
- 관리자 → 시스템에서 오늘의 Gemini·Ollama 요청과 실패 건수, Gemini 응답의 토큰 수, 캐시 사용, 규칙 추천 횟수와 로컬 모델 준비 여부를 볼 수 있습니다. 실제 이용 한도는 Google AI Studio에서 확인합니다.
- Redis에서 최근 5회 입력과 추천 메뉴를 세션별로 30분간 기억합니다. 결과 캐시는 세션과 조건, 후보 목록, 카탈로그 버전 및 제공자 설정에 따라 분리하며 최대 1시간 유지합니다. 캐시 재사용이나 두 AI가 모두 실패하면 일일 횟수가 차감되지 않습니다. 비회원은 IP 기준 3회, 회원은 계정 기준 20회이며 한국 시간 자정에 갱신됩니다. 서비스의 일일 한도에 도달하면 규칙 추천을 사용합니다.
- Gemini 무료 등급에서는 대화가 Google의 제품 개선에 활용될 수 있습니다. 서비스는 계정 ID, 이메일, 출발역, 프로필 원문을 프롬프트에 넣지 않습니다. 입력한 문장 자체는 전송되므로 개인정보를 입력하지 않습니다. 일부 연락처 패턴은 차단하지만 모든 민감한 내용을 검출할 수는 없습니다.

## 무료 사용 설정

C:\meal\.env에서 변경하고 서버를 재시작합니다. 키는 저장소에 커밋하지 않습니다.

| 변수 | 설정과 의미 |
|---|---|
| AI_ENABLED | false이면 규칙 추천만 사용 |
| AI_PROVIDER | gemini이면 Gemini 우선, ollama이면 로컬 모델만 사용 |
| GEMINI_API_KEY | 서버에서만 사용하는 키 |
| GEMINI_FREE_CONFIRMED | 미결제 Free Tier 프로젝트임을 확인한 뒤 true로 설정 |
| AI_ALLOW_PAID | false 유지. 다른 값이면 Gemini 호출을 차단 |
| AI_FALLBACK_ENABLED | true이면 Gemini 장애 시 Ollama 시도 |
| AI_GUEST_DAILY_LIMIT, AI_MEMBER_DAILY_LIMIT | 비회원 및 회원 일일 AI 요청 한도 |
| AI_CHAT_TTL, AI_CACHE_TTL | 대화와 결과 캐시 만료 시간(초) |

이 설정은 Google의 결제 상태를 실시간으로 조회하지 않습니다. 결제 계정을 연결하거나 API 키를 바꿀 때는 GEMINI_FREE_CONFIRMED를 false로 설정하고 재확인합니다. OpenAI 키는 사용하지 않습니다.

## Windows 로컬 모델

프로젝트 전용 실행 파일은 data\ollama\ollama.exe, 가중치는 data\ollama\models에 있습니다. 이 폴더는 Git에서 제외됩니다. 전역 PATH나 Windows 시작 프로그램을 수정하지 않습니다. 서버 시작 시 app/local_model.py에서 로컬 모델이 설치되어 있는지 확인하고, 실행 중이 아니면 127.0.0.1:11439에 Ollama를 시작합니다. 모델을 메모리에 처음 올리는 동안 지연이 생길 수 있습니다.

다른 PC에서 복구할 때는 공식 Windows amd64 ZIP을 data\ollama에 풀고 PowerShell에서 다음을 실행합니다.

```powershell
$env:OLLAMA_HOST = '127.0.0.1:11439'
$env:OLLAMA_MODELS = 'C:\meal\data\ollama\models'
$env:OLLAMA_NO_CLOUD = '1'
.\data\ollama\ollama.exe serve
```

다른 PowerShell에서 같은 호스트를 설정하고 모델을 받습니다.

```powershell
$env:OLLAMA_HOST = '127.0.0.1:11439'
.\data\ollama\ollama.exe pull qwen3:4b
.\data\ollama\ollama.exe list
```

## 검증

```powershell
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
npm.cmd test
```

자동 테스트는 모의 모델 응답과 테스트용 Redis를 사용합니다. 키와 회원의 실제 대화 내용은 로그에 남기지 않습니다.


## 후속 요청

직전 추천의 순서를 이용해 ‘두 번째 빼고’, ‘3번으로 할래’처럼 지정할 수 있습니다. 특정 메뉴를 직접 선택한 경우 AI를 추가 호출하지 않습니다. 다시 추천에서 새로운 후보가 3개보다 적으면 남은 개수만 제시합니다.
