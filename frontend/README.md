# MEALMATE 화면

[백엔드](../backend/README.md)를 실행한 뒤 이 폴더에서 시작합니다.

```powershell
uv sync --locked
uv run --locked streamlit run streamlit_app.py
```

- [홈](http://127.0.0.1:8502/)에서 메뉴 추천과 맛집 검색을 시작합니다. 포트와 테마는 [config.toml](.streamlit/config.toml)에 있습니다.
- [common.py](common.py)는 API 요청과 파일 전송, [browser.js](browser.js)는 브라우저 인증과 위치 요청을 담당합니다.
- [views](views/)에는 추천·지도, 회원·리뷰, 운영 센터와 대시보드가 있습니다.
- API 주소를 바꾸는 경우 [두 프로세스의 주소 설정](../guide/ENV_SETUP.md)을 맞추세요. 서버 비밀키는 이 폴더에 두지 않습니다.

[테스트](../guide/TESTING.md)
