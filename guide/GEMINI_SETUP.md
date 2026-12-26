# Gemini 무료 등급 연결

## 1. 무료 사용 조건 확인

- [ ] 기존 키를 복구할 때는 [Google AI Studio](https://aistudio.google.com/apikey)에서 해당 프로젝트가 무료 등급이고 결제 계정이 연결되지 않았는지 확인합니다. [키 관리](https://ai.google.dev/gemini-api/docs/api-key) · [모델별 사용 조건](https://ai.google.dev/gemini-api/docs/pricing)
- [ ] 상태를 확인할 수 없으면 `GEMINI_FREE_CONFIRMED=false`를 유지합니다. 로컬 전용은 [Ollama](OLLAMA_SETUP.md), 규칙 추천만 사용하려면 `AI_ENABLED=false`를 선택합니다. 유료 API를 자동으로 켜지 않습니다.
- [ ] Google 로그인용 Client Secret과 Gemini API 키는 서로 다릅니다. 서버의 `.env`에서 `GEMINI_API_KEY`에만 발급값을 넣습니다.

## 2. 기존 설정 복구

무료 조건 확인 후 아래 항목을 맞추고 서버를 재시작합니다. 같은 변수는 한 번만 선언합니다.

```dotenv
AI_ENABLED=true
AI_PROVIDER=gemini
GEMINI_FREE_CONFIRMED=true
AI_ALLOW_PAID=false
AI_FALLBACK_ENABLED=true
AI_GUEST_DAILY_LIMIT=3
AI_MEMBER_DAILY_LIMIT=20
AI_CHAT_TTL=1800
AI_CACHE_TTL=3600
```

앱은 결제 상태를 조회하지 않습니다. `AI_ALLOW_PAID=false`는 코드의 호출 조건이며 공급자 측 지출 한도를 대신하지 않습니다. 키 변경 전에는 무료 여부를 다시 확인합니다.

## 3. 동작 확인

1. [관리자 시스템](http://127.0.0.1:8000/admin/system)에서 Gemini 설정 여부를 봅니다. ‘키 설정됨’은 실제 모델 응답 성공을 뜻하지 않습니다.
2. 홈의 로컬 전용을 끄고 새 대화에서 ‘따뜻한 국물이 먹고 싶어’를 요청합니다. 메뉴명을 직접 고르면 AI를 건너뛸 수 있습니다. 실제 호출은 쿼터를 사용하며 개인정보를 입력하지 않습니다.
3. 응답 출처가 Gemini인지 확인합니다. Ollama 또는 기본 추천이면 키·쿼터·모델 이용 가능 여부를 점검합니다. 현재 코드의 모델 ID는 `gemini-3.1-flash-lite`입니다. 앱의 일일 대화 횟수와 음식점 관련도 분석 호출은 별개입니다.

[AI 동작 상세](AI.md) · [환경변수](ENV_SETUP.md) · [문서 목록](../README.md)
