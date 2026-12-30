# Google 로그인

이 문서는 Supabase Auth의 Google OAuth 설정입니다. [Google Maps](PLACES.md)와 [Gemini](AI.md)의 키는 로그인에 사용하지 않습니다.

1. Supabase Auth의 Google 제공자 화면에서 프로젝트 콜백 주소를 확인합니다. 기본 형식은 `https://<프로젝트 참조값>.supabase.co/auth/v1/callback`입니다.
2. Google Cloud의 웹 애플리케이션용 OAuth 클라이언트에서 승인된 리디렉션 URI에 해당 콜백을 등록합니다. 테스트 대상으로 제한된 앱이면 테스트 계정을 확인합니다.
3. 발급한 클라이언트 ID와 보안 비밀번호를 Supabase Google 제공자 설정에 입력하고 활성화합니다. 프론트엔드나 저장소에 복사하지 않습니다.
4. [인증 주소 설정](AUTH_SETUP.md)에 따라 Supabase Redirect URLs에 `http://127.0.0.1:8001/`을 등록합니다.
5. [제공자 상태](http://127.0.0.1:8001/api/auth/providers)의 `google` 값이 true인지 확인한 뒤 [내 정보](http://127.0.0.1:8502/?view=account)에서 로그인합니다.

신규 회원은 닉네임을 저장할 때 Google 사진을 가져올 수 있습니다. 사진은 앱 서버에서 WebP로 변환해 비공개 버킷에 저장합니다. 기존 회원은 원래 로그인 수단으로 접속해 연결한 뒤 양쪽 수단에서 같은 프로필이 보이는지 확인합니다.
