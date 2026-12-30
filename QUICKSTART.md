# 로컬 실행

기준 경로는 C:\meal\MEALMATE이다. Python 3.11과 uv가 필요하다. 두 터미널 모두 같은 호스트 이름 127.0.0.1을 사용한다.

## 1. API

```powershell
cd C:\meal\MEALMATE\backend
uv sync --locked
uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8001 --no-access-log
```

신규 환경은 backend/.env.example을 참고해 backend/.env를 구성한다. 기존 루트 .env도 읽는다. 우선순위는 셸, backend/.env, 루트 .env 순서다. 기존 APP_ORIGIN 대신 MEAL_API_ORIGIN과 MEAL_UI_ORIGIN을 사용한다. 포트를 변경할 경우 두 프로세스의 셸에서 동일하게 설정하고 실행 인자도 맞춘다. Supabase와 Redis 키는 frontend에 두지 않는다.

## 2. 화면

```powershell
cd C:\meal\MEALMATE\frontend
uv sync --locked
uv run --locked streamlit run streamlit_app.py
```

[사용자 화면](http://127.0.0.1:8502) / [API 상태](http://127.0.0.1:8001/health) / [API 문서](http://127.0.0.1:8001/docs)

로그인 유지와 OAuth에는 브라우저 쿠키가 필요하다. 이메일 인증, 비밀번호 복구, Google과 네이버 로그인 전에 Supabase Auth의 Redirect URLs에 http://127.0.0.1:8001/ 을 추가한다. 기존 주소는 demo용으로 유지한다. 공급자의 Supabase callback 주소는 유지한다. 인증 메일은 요청한 브라우저에서 연다. 실제 외부 배포에는 별도 HTTPS 설정과 점검이 필요하다.

추천에는 기존 Supabase 운영 데이터가 필요하다. 키가 없을 때 실제 DB에 시드를 다시 넣지 않는다. Gemini는 기존 무료 확인 정책을 유지한다. 지도는 [별도 설정](guide/PLACES.md)이 필요하다.
