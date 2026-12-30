# MEALMATE API

Python 3.11, FastAPI, Pydantic, Redis를 사용합니다. [빠른 시작](../QUICKSTART.md)에서 환경변수를 먼저 구성하세요.

이 폴더에서 실행합니다.

```powershell
uv sync --locked
uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8001 --no-access-log
```

- [Swagger UI](http://127.0.0.1:8001/docs)에서 경로와 요청 모델을 확인할 수 있습니다.
- 화면의 주요 쓰기 요청은 허용된 Origin과 `X-Meal-Request: 1`을 사용합니다. 회원·운영 API에는 해당 권한의 세션도 필요합니다.
- `POST /api/chat`은 대화형 추천, `POST /api/recommend`는 규칙 추천, `POST /api/places`와 `POST /api/places/map`은 식당 검색과 지도입니다.
- 사진은 `/api/profile/photo`와 `/api/admin/catalog/menus/photo`에서 처리합니다. 업로드 요청의 multipart 필드는 `file`과 `payload`입니다.

[SQL 및 Storage](../guide/SUPABASE_SETUP.md) · [테스트](../guide/TESTING.md)
