# MEALMATE 네이버 로그인 체크리스트

[문서 목록](../README.md) · [빠른 실행](../QUICKSTART.md)

v0.9.4 기준 기존 MEALMATE는 제공자 등록과 기존 회원 연결을 확인했습니다. 단독 재로그인과 공개 검수는 별도 확인이 필요합니다. 기존 프로젝트를 새 PC에서 사용할 때 아래 등록 과정을 반복하지 마세요.

기존 회원이면 **먼저 기존 방식으로 로그인한 뒤 내 정보에서 네이버를 연결**하세요. 로그인 화면에서 네이버로 시작하면 별도 회원이 생길 수 있습니다. 이메일 주소가 같아도 같은 회원이라고 가정하지 마세요.

## 1. 네이버 개발자센터에서 직접 등록

[애플리케이션 등록](https://developers.naver.com/apps/#/register) → Application → 애플리케이션 등록으로 이동합니다. 이미 이 서비스로 등록한 앱이 있다면 [내 애플리케이션](https://developers.naver.com/apps/#/list)에서 해당 앱을 확인합니다.

| 등록 항목 | 입력값 |
|---|---|
| 애플리케이션 이름 | MEALMATE |
| 사용 API | 네이버 로그인 |
| 환경 | PC 웹. 모바일 웹 항목이 따로 있다면 같은 웹 서비스도 등록 |
| 서비스 URL | http://127.0.0.1:8001/ |
| Callback URL | https://kxvyfdfqfezkfrywfexo.supabase.co/auth/v1/callback |
| OpenID Connect | 선택 항목이 보이면 사용 |
| 제공 정보 | 이용자 식별자만 사용. 이메일·별명·사진·실명·전화번호 등 추가 정보는 요청하지 않음 |

- [ ] 개발자 계정 로그인, 필요한 본인 확인 및 약관 동의를 직접 진행합니다.
- [ ] 등록 후 앱의 Client ID와 Client Secret을 확인합니다. Supabase 설정 화면에만 입력하세요. 채팅, Git, 자바스크립트, 프로젝트 .env에 넣을 필요가 없습니다.
- [ ] 개발 중에는 앱 등록 계정 또는 허용된 테스트 계정을 사용합니다. 다른 계정으로 시험할 때는 멤버 관리에서 테스트 계정 추가 가능 여부를 확인합니다.
- [ ] 로컬 주소 등록이 거절되면 임의 도메인을 입력하지 말고 실제 사용할 HTTPS 개발 주소를 준비합니다. 이때 FastAPI MEAL_API_ORIGIN, Supabase 복귀 주소, 네이버 서비스 URL을 함께 변경합니다. 모바일 실기기에서 127.0.0.1은 PC 주소가 아닙니다.

## 2. Supabase에 제공자 추가

[MEALMATE 인증 설정](https://supabase.com/dashboard/project/kxvyfdfqfezkfrywfexo/auth/providers) → Authentication → Sign In / Providers → Custom OAuth Providers → New Provider에서 설정합니다.

| 항목 | 입력값 |
|---|---|
| Configuration method | Auto-discovery (OIDC) |
| Identifier | custom:naver (접두사가 이미 보이면 naver만 입력) |
| Name | Naver |
| Issuer | https://nid.naver.com |
| Client ID / Client Secret | 네이버 개발자센터에서 확인한 값 |
| Scopes | openid (자동 포함되면 중복 입력하지 않음) |
| Email optional / Allow users without an email | 이 제공자에서만 켜기 |
| Skip nonce check | 끄기 |
| Enabled | 켜기 |

- [ ] 표시된 Callback URL이 네이버에 입력한 주소와 정확히 일치하는지 확인합니다. 끝에 슬래시를 추가하지 않습니다.
- [ ] Create and enable provider로 저장합니다. 이메일 옵션이 보이지 않으면 해당 제공자의 추가 설정을 확인합니다. 찾을 수 없다면 비밀값을 가리고 항목 이름만 공유하세요. 전체 회원의 이메일 인증을 끄지 마세요.
- [ ] [URL Configuration](https://supabase.com/dashboard/project/kxvyfdfqfezkfrywfexo/auth/url-configuration)에서 Redirect URLs에 http://127.0.0.1:8001/ 가 있는지 확인합니다. 기존 Google 설정과 Site URL은 그대로 둡니다.
- [ ] 기존 회원 연결에는 Allow manual linking이 필요합니다. 이전 Google 설정 때 활성화한 옵션입니다.

네이버 OIDC ID 토큰의 공개 명세에는 이메일과 사진이 없습니다. 회원은 Supabase 사용자 ID로 구분하고 닉네임은 직접 입력합니다. 사진은 앱에서 직접 올릴 수 있습니다. 네이버 비밀번호는 앱에서 받지 않습니다.

## 3. 연결 확인

설정 저장 후 최대 60초 뒤 [앱](http://127.0.0.1:8001/)을 새로고침합니다. 별도 코드 변경이나 서버 재시작은 필요 없습니다. [제공자 상태](http://127.0.0.1:8001/api/auth/providers)의 custom:naver 값이 true이면 설정 검사에 통과한 것입니다. 실제 로그인 및 토큰 교환은 다음 단계에서 확인합니다.

VS Code 터미널에서 아래 명령으로 설정과 네이버 인증 요청 주소를 확인할 수 있습니다. 사용자 인증 화면을 열거나 비밀값을 출력하지 않습니다.

    Set-Location C:\meal
    .\.venv\Scripts\python.exe -X utf8 -B -m app.check_naver

### 기존 회원으로 사용할 때

1. 이메일 또는 기존 Google 계정으로 로그인합니다. 관리자 연결은 기존 최고 관리자 이메일 계정으로 시작해야 합니다.
2. 로그인 후 10분 안에 내 정보 → 네이버 계정 연결 관리에서 표시된 회원을 확인하고 네이버 계정 연결을 선택합니다.
3. 본인 네이버 계정으로 인증하고 동의합니다. 돌아온 후 기존 닉네임·리뷰·권한이 유지되는지 확인합니다.
4. 로그아웃 후 네이버로 재로그인해 같은 회원인지 확인합니다. 예기치 않게 첫 프로필 화면이 뜨면 새 프로필을 저장하지 말고 중단합니다.

### 새 회원으로 사용할 때

1. 별도 테스트 계정으로 로그인 → 네이버 계정으로 계속하기 → 동의 → 닉네임 입력 → 저장 순서로 진행합니다.
2. 새로고침, 로그아웃, 재로그인을 확인합니다. 계정 연결 해제는 인증된 이메일 로그인 수단이 있는 회원만 가능합니다.
3. 앱의 계정 연결 해제와 네이버 쪽 외부 서비스 동의 철회는 별도입니다. 기존 회원을 삭제하거나 관리자 권한을 옮길 필요가 없습니다.

## 4. 공개 전 검수

- [ ] 서비스 소개, 로그인 버튼, 네이버 동의 화면, 가입 및 로그인 완료 화면을 순서대로 준비합니다. 개인정보와 인증 코드, 비밀값은 가립니다.
- [ ] 실제 배포 URL, 로그인 버튼 표시 기준, 연결 해제와 탈퇴 시 네이버 동의 철회 처리 요건을 확인합니다. 현재 앱에 네이버 제공자 토큰 자동 폐기 기능은 없습니다.
- [ ] 개발자센터에서 사전 검수를 신청합니다. 승인 전에는 일반 사용자 전체에게 로그인이 열리지 않습니다.

[네이버 개발 가이드](https://developers.naver.com/docs/login/devguide) · [검수 기준](https://developers.naver.com/docs/login/verify/verify.md) · [네이버 OIDC 메타데이터](https://nid.naver.com/.well-known/openid-configuration) · [Supabase Custom Provider](https://supabase.com/docs/guides/auth/custom-oauth-providers) · [계정 연결 안내](https://supabase.com/docs/guides/auth/auth-identity-linking)
