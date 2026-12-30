# Redis 연결과 세션 확인

[환경 설정](ENV_SETUP.md) · [세션 구현](../backend/app/sessions.py) · [지도 한도](PLACES.md)

## 연결

- 로컬 Redis가 실행 중이면 `REDIS_URL=redis://127.0.0.1:6379/0`을 사용합니다.
- 외부 서버는 제공받은 TLS 주소를 사용합니다. 형식은 `rediss://default:인코딩된비밀번호@호스트:포트/0`입니다. 제공된 URI를 다시 인코딩하지 마세요.
- 개발용 Redis를 운영 환경과 분리합니다. GETDEL, 만료, 정렬 집합, Lua 실행을 지원해야 합니다.

backend 폴더에서 다음을 실행합니다. 검사기는 자체 임시 키로 저장·조회·만료·삭제를 점검합니다.

```powershell
uv run --locked python -m app.check_redis
```

이 검사기는 `backend/.env`와 현재 셸을 읽습니다. 루트 `.env`만 사용하는 경우 다음 명령으로 서버와 같은 설정을 먼저 불러옵니다.

```powershell
uv run --locked python -c "from app.main import app; from app.check_redis import check; raise SystemExit(check())"
```

## RedisInsight

사용 중인 REDIS_URL과 같은 호스트·포트·TLS·DB 번호로 연결하고 Browse에서 검색합니다.

| 검색 패턴 | 의미 |
|---|---|
| `meal:v2:*:*meal_sid:*` | 로그인 세션. HTTPS의 __Host- 접두사도 포함 |
| `meal:v2:*:chat:*` | 대화 이력과 추천 캐시 등 |
| `meal:v2:*:catalog:*` | 카탈로그 캐시 |
| `meal:google:v1:*` | 지도 API별 최근 32일 호출 시도 |

로그인한 후 세션 JSON의 `login_method` 필드에서 email, google, naver 등을 확인합니다. 키 검색만으로 JSON 필드가 추출되지는 않습니다. 세션에 인증 토큰도 포함되므로 전체 값을 공유하지 마세요.

일반 세션은 30분 유휴 만료, 로그인 유지는 최대 30일입니다. 만료·로그아웃 후에는 검색되지 않을 수 있습니다. Redis를 비우면 로그인과 호출 제한에 영향이 있으므로 연결 점검에 전체 삭제 명령을 사용하지 마세요.
