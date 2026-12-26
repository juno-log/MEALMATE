# Google 로그인 설정 및 연결

**기존 MEALMATE에서는 Google 로그인 및 신규 프로필 등록을 확인했습니다.** 같은 Supabase 프로젝트와 같은 로컬 주소를 사용하면 PC를 옮겨도 OAuth 클라이언트를 다시 만들 필요가 없습니다. Google 로그인과 Gemini API 키는 별도 설정입니다.

## 1. 기존 설정 확인 또는 새 환경 등록

- [ ] [Google 인증 플랫폼](https://console.cloud.google.com/auth/overview)에서 MEALMATE 프로젝트를 선택합니다. 새 프로젝트라면 브랜딩의 앱 이름과 지원 연락처, 대상 사용자와 테스트 계정을 설정합니다.
- [ ] 데이터 액세스는 기본 프로필·이메일·openid 범위만 사용합니다. [웹 클라이언트](https://console.cloud.google.com/auth/clients)에서 기존 `MEALMATE-WEB`을 확인합니다.
- [ ] 아래 주소를 확인합니다. 새 Supabase 프로젝트라면 해당 프로젝트의 Callback URL을 사용합니다.

| 설정 | 현재 값 |
|---|---|
| 앱 유형 | 웹 애플리케이션 |
| 승인된 JavaScript 원본 | `http://127.0.0.1:8000` |
| 승인된 리디렉션 URI | `https://kxvyfdfqfezkfrywfexo.supabase.co/auth/v1/callback` |
| Supabase 복귀 허용 주소 | `http://127.0.0.1:8000/` |

- [ ] [Supabase → Authentication → Sign In / Providers](https://supabase.com/dashboard/project/kxvyfdfqfezkfrywfexo/auth/providers)에서 Google을 선택합니다. 신규 설정일 때만 Client ID와 Client Secret을 직접 입력하고 활성화해 저장합니다. 기존 비밀값이 가려져 있어도 정상 동작하면 그대로 둡니다.
- [ ] 회원이 기존 계정에 연결·해제하려면 Allow manual linking이 필요합니다. [Supabase Google 가이드](https://supabase.com/docs/guides/auth/social-login/auth-google) · [계정 연결 정책](https://supabase.com/docs/guides/auth/auth-identity-linking)

## 2. 목적에 맞는 진입 경로

| 목적 | 순서 |
|---|---|
| 신규 가입 또는 이미 연결된 회원 | 로그인 → Google 계정으로 계속하기 → 본인 인증 → 처음이면 닉네임 입력 및 사진 선택 → 저장 |
| 기존 이메일 회원에 추가 | 이메일로 먼저 로그인 → 10분 내 내 정보 → Google 계정 연결 관리 → 현재 회원 확인 → Google 계정 연결 |
| 연결 해제 | 인증된 이메일 로그인 수단이 있는 회원만 로그인 후 10분 안에 연결 관리에서 해제 |

최고 관리자와 현재 Google 일반 회원은 별개이며 사용자가 삭제·통합을 중단했습니다. 기존 연결을 임의로 삭제하거나 관리자 권한을 부여하지 마세요. 예상과 달리 첫 프로필 화면이 나오면 저장하기 전 로그인 계정을 확인합니다.

## 3. 점검

[제공자 상태](http://127.0.0.1:8000/api/auth/providers)의 `google` 값이 true인지 확인합니다. 인증 후 기존 닉네임과 리뷰를 확인하고 로그아웃 후 다시 로그인합니다. 사진이 없는 경우 직접 업로드할 수 있습니다. 리디렉션 오류는 콜백 경로와 앱 복귀 주소를 구분하고, 만료 오류는 로그인 시작과 완료에 같은 브라우저를 썼는지 확인합니다.

[인증 가이드](AUTH_SETUP.md) · [네이버](NAVER_SETUP.md) · [문서 목록](../README.md)
