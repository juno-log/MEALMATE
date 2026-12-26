# .env 설정표

설정 파일은 프로젝트 루트의 `C:\meal\.env`입니다. 빈 양식은 [.env.example](../.env.example)에 있습니다. 기존 파일을 덮어쓰지 말고 값만 수정한 후 서버를 재시작합니다. 실행 중인 셸의 동일 이름 환경변수가 파일보다 우선할 수 있습니다.

## 연결과 권한

| 변수 | 넣을 값과 용도 |
|---|---|
| SUPABASE_URL | 기존 프로젝트의 HTTPS URL. `/rest/v1` 등 경로 제외 |
| SUPABASE_PUBLISHABLE_KEY | 같은 프로젝트의 공개 키. 회원 인증과 사용자 토큰 기반 요청 |
| SUPABASE_SECRET_KEY | 같은 프로젝트의 서버 전용 키. 운영 메뉴·추천 설정·관리자·네이버 설정 조회 |
| MEAL_OWNER_ID | 폐기된 설정입니다. 현재 최고 관리자는 Supabase에서 조회합니다. |
| REDIS_URL | Redis 연결 URI. 외부는 `rediss://` 사용 |
| APP_ORIGIN | `http://127.0.0.1:8000` |
| KAKAO_REST_API_KEY | 카카오 플랫폼 REST API 키. 실제 검색·지도용 |

## AI 설정

| 변수 | 기존 구성과 의미 |
|---|---|
| AI_ENABLED | `true`. `false`면 AI 호출 없이 규칙 추천 |
| AI_PROVIDER | `gemini` 우선. 로컬 모델만 쓰려면 `ollama` |
| GEMINI_API_KEY | Google AI Studio의 서버용 키 |
| GEMINI_FREE_CONFIRMED | 현재 PC는 `true`. 새 키·프로젝트의 무료 등급과 결제 미연결 확인 전에는 `false` |
| AI_ALLOW_PAID | `false` 유지. 이 코드에서 다른 값은 Gemini 호출을 막음 |
| AI_FALLBACK_ENABLED | `true`. Gemini 실패 시 Ollama 시도 |
| AI_CHAT_TTL | `1800`초. 세션별 대화 기록 |
| AI_CACHE_TTL | `3600`초. 대화 추천 결과 |
| AI_GUEST_DAILY_LIMIT | `3`. 비회원 대화 AI 일일 한도 |
| AI_MEMBER_DAILY_LIMIT | `20`. 회원 대화 AI 일일 한도 |

이 한도는 대화용이며 맛집 관련도 분석이나 공급자 전체 사용량을 제한하는 결제 차단 장치가 아닙니다. AI 제공자 상태는 각 콘솔에서 확인합니다. OpenAI 키, Google·네이버 OAuth 비밀값, PostgreSQL 비밀번호는 앱의 `.env`에 추가할 필요가 없습니다.

## 주소 입력 위치

| 용도 | 정확한 값 |
|---|---|
| FastAPI APP_ORIGIN, Google JavaScript 원본 | `http://127.0.0.1:8000` |
| Supabase 복귀 허용 URL, 앱 홈 | `http://127.0.0.1:8000/` |
| 기존 프로젝트의 Google·네이버 콜백 | `https://kxvyfdfqfezkfrywfexo.supabase.co/auth/v1/callback` |
| 로컬 Ollama API | `http://127.0.0.1:11439/api/` |

## 값 노출 없이 누락 확인

프로젝트 루트에서 실행합니다. 파일 내 입력 여부만 확인하며 키가 유효한지는 검증하지 않습니다.

```powershell
.\.venv\Scripts\python.exe -X utf8 -c "from dotenv import dotenv_values; d=dotenv_values('.env',interpolate=False); print([k for k in dotenv_values('.env.example') if not (d.get(k) or '').strip()])"
```

누락된 항목 중 사용하지 않는 선택 기능의 키는 비워 둘 수 있습니다. 비밀값은 비공개 저장소에서 직접 입력하며 채팅·스크린샷·커밋·공유 ZIP에 포함하지 않습니다.

[빠른 실행](../QUICKSTART.md) · [문서 목록](../README.md)
