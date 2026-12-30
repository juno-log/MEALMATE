# 환경변수

[backend/.env.example](../backend/.env.example)과 [실행 안내](../QUICKSTART.md)를 기준으로 한다.

- Supabase와 인증에는 SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, SUPABASE_SECRET_KEY, REDIS_URL이 필요하다.
- 앱 주소는 MEAL_API_ORIGIN과 MEAL_UI_ORIGIN이다. 같은 호스트와 스킴을 사용한다.
- 무료 Gemini 여부를 확인한 뒤 GEMINI_FREE_CONFIRMED를 설정한다. AI_ALLOW_PAID는 false를 유지한다.
- 장소와 경로 검색은 [Google Maps 설정](PLACES.md)을 확인한다. 비밀값은 backend에서만 관리한다.
