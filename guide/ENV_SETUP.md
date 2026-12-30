# 환경변수

[예시 파일](../backend/.env.example) · [빠른 시작](../QUICKSTART.md)

FastAPI는 셸 환경변수 → `backend/.env` → 루트 `.env` 순으로 먼저 설정된 값을 사용합니다. 빈 값도 뒤쪽 파일의 같은 키를 가립니다. 기존 루트 파일을 사용한다면 backend에 빈 예시를 복사하지 마세요. 설정을 변경한 뒤 해당 서버를 재시작합니다.

| 변수 | 용도 |
|---|---|
| SUPABASE_URL | 개발 프로젝트의 https 주소 |
| SUPABASE_PUBLISHABLE_KEY | sb_publishable_로 시작하는 인증용 키 |
| SUPABASE_SECRET_KEY | sb_secret_로 시작하는 서버 전용 키. 메뉴 RPC, 운영, Storage 등에 사용 |
| REDIS_URL | 세션·사용량 저장소. [연결 검사](REDIS_SETUP.md) |
| MEAL_API_ORIGIN | 기본 http://127.0.0.1:8001 |
| MEAL_UI_ORIGIN | 기본 http://127.0.0.1:8502 |

[추천 설정](AI.md)과 [지도 설정](PLACES.md)은 별도입니다. Google 로그인과 지도, Gemini는 서로 다른 인증 정보를 사용합니다.

## 포트를 바꾸는 경우

Streamlit은 백엔드의 dotenv 파일을 자동으로 읽지 않습니다. 두 터미널에서 아래처럼 주소를 동일하게 지정한 후 각각 실행합니다. 아래 주소는 변경 예시입니다.

```powershell
$env:MEAL_API_ORIGIN = "http://127.0.0.1:8101"
$env:MEAL_UI_ORIGIN = "http://127.0.0.1:8602"
```

- backend에서 `uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8101 --no-access-log`
- frontend에서 `uv run --locked streamlit run streamlit_app.py --server.port 8602`
- Supabase Redirect URLs에 `http://127.0.0.1:8101/`을 추가합니다.

두 앱의 스킴과 호스트를 일치시키세요. 프론트엔드에는 두 주소 외의 백엔드 비밀값을 복사하지 않습니다. Git에 올릴 수 있는 설정 예시는 실제 값이 없는 `.env.example`입니다.
