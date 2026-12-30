# MEALMATE main 인수인계

[실행](../QUICKSTART.md) / [테스트](TESTING.md) / [지도](PLACES.md) / [이미지 저장 제안](STORAGE_DESIGN.md)

- 기존 demo 브랜치는 Python 3.11, Redis login_method, 카카오 연동 및 정적 웹 버전이다. main은 FastAPI 8001과 Streamlit 8502를 분리했다. dev, 원격 main을 임의로 변경하지 않는다.
- 로컬 기존 .env 파일은 보존한다. 새 환경은 backend/.env를 사용한다. API 비밀키와 Supabase 토큰을 UI, Git, 로그에 남기지 않는다.
- Supabase 운영 데이터와 계정 권한을 보존한다. SQL이나 시드를 재실행하지 않는다. 실제 계정 위임과 영구 삭제는 테스트하지 않는다.
- Google Maps는 사용자별 결제 설정과 무료량 확인이 필요하다. 테스트는 외부 호출을 모의한다. 기존 리뷰와 Google 리뷰는 식별 체계가 달라 자동 통합하지 않는다.
- Streamlit UI는 브라우저 인증과 GPS에만 JS 컴포넌트를 사용한다. 쿠키는 동일 호스트에서 전달되므로 신뢰하는 로컬 서비스만 실행한다. 배포 전 HTTPS, 도메인, 인증 복귀, 모바일 실기기, 국내 경로, 지도 약관을 재검토한다.
- 0.9.4 PDF와 이전 설치 안내는 demo 자료다. 신규 프로젝트에서 guide/PLACES.md와 QUICKSTART.md를 우선한다.
