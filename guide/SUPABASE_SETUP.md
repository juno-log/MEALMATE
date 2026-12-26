# Supabase 연결과 DB 구성

## 기존 MEALMATE를 새 PC에서 사용

- [ ] [MEALMATE 대시보드](https://supabase.com/dashboard/project/kxvyfdfqfezkfrywfexo)에서 프로젝트를 확인합니다. 새 PC에서도 동일한 프로젝트를 선택합니다.
- [ ] Connect에서 프로젝트 URL, Settings → API Keys에서 Publishable key와 서버용 Secret key를 확인합니다. [키 안내](https://supabase.com/docs/guides/api/api-keys)
- [ ] [환경변수](ENV_SETUP.md)의 `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SECRET_KEY`를 채웁니다. 현재 코드는 각각 HTTPS, `sb_publishable_`, `sb_secret_` 형식을 기대합니다. 서버 키는 브라우저로 전달하지 않습니다.
- [ ] [인증 복귀 주소](https://supabase.com/dashboard/project/kxvyfdfqfezkfrywfexo/auth/url-configuration)에 `http://127.0.0.1:8000/`가 있는지 확인합니다. 같은 주소를 사용하는 PC가 늘어나도 새로 등록할 필요가 없습니다.
- [ ] [Redis](REDIS_SETUP.md)를 설정하고 [앱을 실행](../QUICKSTART.md)합니다. 가입 및 프로필은 [회원 인증](AUTH_SETUP.md), 관리자 계정은 [관리자 설정](ADMIN_SETUP.md)을 참고하세요.

**기존 프로젝트에는 아래 SQL과 초기화 작업이 이미 적용됐습니다.** 새 PC 이전 때문에 재적용하지 마세요.

## 별도 빈 프로젝트를 만들 때만

본인 소유의 별도 개발 DB인지 확인하고 SQL Editor에서 파일 단위로 실행합니다. 각 파일 성공 후 다음으로 진행합니다.

| 순서 | 파일 | 역할 |
|---|---|---|
| 1 | [schema.sql](../supabase/schema.sql) | 프로필, 리뷰, 관리자 명단과 접근 정책 |
| 2 | [admin.sql](../supabase/admin.sql) | 관리자 서버 역할에 필요한 접근 권한 |
| 3 | [ranking.sql](../supabase/ranking.sql) | 리뷰의 추천 메뉴·주문 메뉴·판매 여부·만족도 |
| 4 | [operations.sql](../supabase/operations.sql) | 비공개 meal_ops 스키마와 서버 전용 meal_operations 함수 |
| 5 | [ownership.sql](../supabase/ownership.sql) | [최초 관리자 한 명 등록](ADMIN_SETUP.md) 후 최고 관리자 보호 및 위임 적용 |

새 프로젝트 키로 설정했는지 확인하고 루트에서 초기 메뉴와 예시 음식점을 등록합니다.

```powershell
.\.venv\Scripts\python.exe -X utf8 -B -m app.seed
```

초기 데이터는 기본 메뉴 36개와 예시 매장 3개입니다. 새 프로젝트라면 OAuth 콜백의 프로젝트 주소도 변경하고 관리자 UUID를 새로 확인합니다. 기존 회원 데이터는 자동 복사되지 않습니다.

## 점검과 문제 해결

- [제공자 상태](http://127.0.0.1:8000/api/auth/providers)는 인증 설정만 표시합니다. 메뉴 DB는 실제 메뉴 추천, 관리자 명단은 관리자 화면에서 별도로 확인합니다.
- 회원 로그인만 되고 추천이 실패할 때는 서버 키와 `meal_operations` 적용 여부를 확인합니다. `meal_ops`는 일반 사용자 테이블 목록에서 보이지 않을 수 있습니다.
- 서버 역할 키를 공개 키로 대체하거나 오류를 없애기 위해 RLS를 끄지 마세요. 사용자별 리뷰·프로필 요청에는 사용자 토큰이 필요합니다.

[문서 목록](../README.md) · [다른 PC 준비](NEW_PC_SETUP.md)

새 프로젝트에서는 operations.sql과 최초 관리자 등록 후 supabase/ownership.sql을 실행하세요. [관리자 설정](ADMIN_SETUP.md)
