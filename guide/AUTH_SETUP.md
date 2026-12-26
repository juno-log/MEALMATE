# MEALMATE 회원 인증 운영 가이드

[문서 목록](../README.md) · [빠른 실행](../QUICKSTART.md) · [Supabase](SUPABASE_SETUP.md)

## 지금 적용된 설정

- 프로젝트 MEALMATE에 회원 테이블 3개, 접근 정책 및 함수 4개가 생성됐습니다. SQL은 이미 실행했습니다. 기존 DB를 초기화할 필요가 없습니다.
- 앱 주소는 [http://127.0.0.1:8000/](http://127.0.0.1:8000/)입니다. 이 주소를 [인증 복귀 허용 목록](https://supabase.com/dashboard/project/kxvyfdfqfezkfrywfexo/auth/url-configuration)에 추가했습니다. 기존 기본 Site URL은 그대로입니다. localhost나 다른 포트로 시작하면 인증 링크가 다른 주소로 연결될 수 있습니다.
- .env에는 SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, SUPABASE_SECRET_KEY, REDIS_URL이 필요합니다. [Redis 연결 확인](REDIS_SETUP.md)을 참고하세요. 클라이언트 시크릿, 서비스 역할 키, DB 비밀번호는 앱의 공개 폴더나 채팅에 넣지 마세요.
- Supabase Auth가 이메일과 비밀번호를 처리합니다. 앱은 이메일 가입 시 닉네임을 가입 정보에 넣고 첫 로그인에서 프로필을 생성합니다. 닉네임은 이 시점에 확정됩니다. 먼저 등록된 경우 다른 닉네임을 선택하세요. 이메일 중복 여부는 계정 존재를 노출하지 않도록 가입 화면에 직접 표시하지 않습니다.
- 이메일 인증 후 프로필 완성 화면에서 선택 사항인 사진, 선호·비선호 음식, 출발역을 입력하세요. 사진은 브라우저에서 192px 정사각형 JPEG로 축소한 뒤 본인 프로필에 저장합니다. 선호·비선호 정보는 로그인한 회원의 메뉴 추천과 음식점 정렬에 반영됩니다.
- 일반 로그인은 브라우저 세션 쿠키와 30분 유휴 만료를 사용합니다. 자동 로그인은 최대 30일입니다. 비밀번호 변경과 전체 로그아웃, 탈퇴 시 사용자별 세션 버전을 폐기해 다른 기기의 기존 세션도 무효화합니다. 이전 브라우저 방식으로 로그인했다면 다시 로그인하세요. 공용 PC에서는 자동 로그인을 사용하지 말고 이용 후 로그아웃하세요. 탈퇴는 새로 로그인한 지 10분 안에 내 정보에서 ‘탈퇴’를 입력하고 계정 영구 삭제를 눌러야 처리됩니다. 이미 삭제한 계정은 복구할 수 없습니다.

## 이메일 인증 점검

1. 같은 브라우저에서 가장 최근에 요청한 인증 링크만 1시간 이내에 사용하세요. 먼저 프로젝트 팀원 주소로 로그인 → 회원가입 → 닉네임 중복 확인 → 인증 링크 받기를 진행합니다. 일반 고객 주소로 발송하려면 [사용자 지정 SMTP](https://supabase.com/docs/guides/auth/auth-smtp)를 먼저 설정하세요. 기본 발송 서비스는 팀원 주소로 제한됩니다.
2. 가입 요청을 보낸 PC의 같은 브라우저 프로필에서 최신 메일 링크를 여세요. 휴대폰의 메일 앱이나 다른 브라우저로 열면 PKCE 검증이 실패할 수 있습니다. 필요하면 로그인 → 인증 메일 재전송을 선택하세요.
3. 비밀번호 찾기도 동일한 브라우저에서 진행합니다. 인증 페이지를 닫았다면 새 링크를 요청하세요. 메일 템플릿을 직접 수정했다면 ConfirmationURL을 활용하고 RedirectTo가 올바르게 전달되는지 확인하세요.
4. 정식 배포 전에는 HTTPS 도메인을 등록하고 기본 사이트 주소도 배포 환경에 맞게 변경하세요. [인증 복귀 주소](https://supabase.com/docs/guides/auth/redirect-urls) · [PKCE](https://supabase.com/docs/guides/auth/sessions/pkce-flow)

## 소셜 로그인 공통

Google과 네이버 **개발자 콘솔**에 넣을 콜백 주소는 아래와 같습니다. 브라우저가 마지막에 돌아오는 앱 주소와 구분하세요.

```text
https://kxvyfdfqfezkfrywfexo.supabase.co/auth/v1/callback
```

Supabase 설정은 [Authentication → Sign In / Providers](https://supabase.com/dashboard/project/kxvyfdfqfezkfrywfexo/auth/providers)에서 진행합니다. 대시보드의 실제 Callback URL과 위 주소가 일치하는지 먼저 확인하세요.

### Google

기존 프로젝트는 로그인 동작을 확인했습니다. [Google 단독 가이드](GOOGLE_SETUP.md)를 참고하세요.

1. [Google Cloud Console](https://console.cloud.google.com/auth/clients)에서 프로젝트를 만들거나 선택하고 Google Auth Platform의 브랜딩과 대상 사용자 설정을 완료합니다. 테스트 모드라면 테스트 계정을 추가합니다.
2. 클라이언트 만들기 → 웹 애플리케이션을 선택합니다. 승인된 리디렉션 URI에 위 Supabase 콜백 주소를 정확히 등록합니다. 자바스크립트 원본이 필요하면 http://127.0.0.1:8000 을 입력합니다.
3. 발급된 Client ID와 Client Secret을 Supabase Google 제공자 설정에만 입력하고 활성화 후 저장합니다.
4. 앱을 새로고침하면 Supabase 인증 설정에서 Google 활성화 여부를 읽습니다. 로그인 후 프로필을 완성하고 로그아웃까지 확인하세요.
5. [Google 연동 공식 문서](https://supabase.com/docs/guides/auth/social-sign-in/auth-google)

#### Google 계정 연결 관리

- MEALMATE-WEB 웹 클라이언트를 사용합니다. Google 비밀 키는 Supabase Google 제공자 설정에서만 관리합니다.
- Google 로그인은 Supabase의 PKCE 인증을 거쳐 기존 Redis 세션으로 전환됩니다. 처음 가입할 때 닉네임을 입력하고 Google 사진을 저장 전에 확인하거나 제외할 수 있습니다.
- 기존 회원은 로그인 후 10분 안에 내 정보 → Google 계정 연결 관리에서 연결하거나 해제합니다. Supabase의 Allow manual linking이 필요합니다. 인증된 이메일 로그인 수단이 없으면 해제할 수 없습니다.
- Google과 이메일 주소가 같은 경우 Supabase의 인증된 계정 자동 연결 정책을 따릅니다. 회원 구분은 Supabase UUID를 사용합니다. 앱 연결 해제와 Google 계정의 외부 앱 권한 철회는 별개입니다.

### 네이버

[네이버 로그인 등록·연결 체크리스트](NAVER_SETUP.md)를 따르세요. 서버는 custom:naver 제공자 설정을 확인하며 프론트엔드 활성화 플래그와 네이버 전용 환경변수는 필요하지 않습니다.

## 관리자 권한

[운영 센터 설정과 권한표](ADMIN.md)를 참고하세요.

## 테스트 범위

- Python 테스트는 fakeredis와 모의 Supabase HTTP 응답으로 세션 발급, 만료, 토큰 갱신, 전체 로그아웃, 요청 출처와 Redis 장애 처리를 확인합니다.
- npm test는 모의 HTTP·DOM으로 회원 흐름을 검사하고 PGlite의 로컬 PostgreSQL 환경에서 역할별 접근과 계정 삭제를 검증합니다. 실제 계정이나 메일은 만들지 않습니다.
- 실서비스 전 팀원 이메일 인증, 비밀번호 재설정, 별도 테스트 계정의 탈퇴, 제공자별 로그인과 탈퇴 후 재가입을 실제 환경에서 검증하세요.
