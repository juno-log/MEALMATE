# 네이버 로그인

네이버는 Supabase의 사용자 정의 OIDC 제공자로 연결합니다. 앱이 검사하는 값은 [naver.py](../backend/app/naver.py)에 있습니다.

## 등록

1. [네이버 개발자센터](https://developers.naver.com/apps/#/list)에서 사용할 애플리케이션을 확인합니다. 서비스 주소는 사용자가 접속할 화면 주소입니다. 로컬 주소를 등록할 수 없는 환경에서는 팀에서 사용하는 개발 도메인을 준비합니다.
2. 콜백 URL에는 Supabase 프로젝트에서 확인한 `https://<프로젝트 참조값>.supabase.co/auth/v1/callback`을 등록합니다.
3. 네이버의 Client ID와 Client Secret은 Supabase Auth의 사용자 정의 제공자 설정에 입력합니다.

| 설정 | 앱이 기대하는 값 |
|---|---|
| 유형 | OIDC 자동 검색 |
| 식별자 | custom:naver |
| 발급자 | https://nid.naver.com |
| 범위 | openid |
| 이메일 선택 허용 | 켜짐 |
| 제공자 활성화 | 켜짐 |

4. [인증 안내](AUTH_SETUP.md)에 따라 FastAPI 복귀 주소를 Supabase에 허용합니다. 다른 제공자의 이메일 인증 설정은 유지합니다.

## 검증

backend 폴더에서 다음을 실행합니다. 개발 프로젝트의 제공자 설정과 인증 요청 주소를 확인하며 로그인 완료까지 수행하지는 않습니다.

```powershell
uv run --locked python -m app.check_naver
```

[제공자 상태](http://127.0.0.1:8001/api/auth/providers)에서 `custom:naver`를 확인하고 실제 브라우저에서 테스트 계정으로 로그인합니다. 처음이면 닉네임을 저장하고, 재로그인 후 같은 프로필이 유지되는지 확인합니다. 기존 회원은 **내 정보 → 계정 연결 및 보안**을 사용합니다.
