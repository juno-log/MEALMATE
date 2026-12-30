# 테스트

두 폴더에서 각각 uv sync --locked를 먼저 실행한다. 백엔드 테스트에서는 Node.js와 PGlite를 사용한다. 별도의 테스트용 데이터베이스에서 실행되며 운영 SQL을 적용하지 않는다.

```powershell
cd C:\meal\MEALMATE\backend
npm.cmd ci --ignore-scripts
uv run --locked python -B -m pytest -q -p no:cacheprovider
npm.cmd test

cd ..\frontend
uv run --locked python -B -m pytest -q -p no:cacheprovider
```

- API 검증은 모의 Supabase 인증, fakeredis, PGlite와 httpx 모의 Google 응답을 사용한다.
- Streamlit AppTest로 홈, 로그인, 추천 및 검색 진입, 운영 센터 8개 화면을 점검한다. JS, 모바일 브라우저, 실계정과 실제 지도 호출을 대신하지 않는다.
- 수동 점검은 로컬 테스트 계정으로 로그인 유지와 새로고침, 로그아웃, 소셜 계정 연결, 비밀번호 복구, 위치 거절, GPS, 도보와 대중교통을 확인한다. 운영 데이터 삭제, 권한 변경이나 최고 관리자 위임은 하지 않는다.
