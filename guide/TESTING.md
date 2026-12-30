# 변경 사항 검증

저장소 루트의 [빠른 시작](../QUICKSTART.md)을 기준으로 합니다. Python 3.11과 uv가 필요합니다. 백엔드는 Node.js와 npm으로 로컬 PGlite를 실행하므로 첫 설치와 package-lock.json 변경 후에 의존성을 준비합니다.

## 자동 테스트

아래 명령을 저장소 루트에서 순서대로 실행합니다. `npm.cmd`를 찾을 수 없다면 Node.js와 npm이 함께 설치되었는지 확인하고 PowerShell을 다시 엽니다. 이미 backend/node_modules에 PGlite가 설치돼 있다면 의존성 설치를 생략하고 backend 폴더에서 `node tests/schema.test.mjs`로 동일한 SQL 테스트를 실행할 수 있습니다.

```powershell
node --version
npm.cmd --version
Set-Location backend
uv sync --locked
npm.cmd ci --ignore-scripts
uv run --locked python -B -m pytest -q -p no:cacheprovider
npm.cmd test
Set-Location ..\frontend
uv sync --locked
uv run --locked python -B -m pytest -q -p no:cacheprovider
Set-Location ..
git diff --check
git status --short
```

| 명령 | 검사 범위 |
|---|---|
| backend pytest | 세션, 권한, 메뉴 추천, 검색·경로·지도, 이미지, 지도 한도와 운영 RPC |
| backend npm test | 스키마 재실행, 프로필 경로, 리뷰 권한과 매장 키, 최고 관리자 위임 및 보호 |
| frontend pytest | Streamlit 화면 전환, 사진 전송, 운영 센터 7개 화면, 경고와 설정 검증 |

SQL 테스트는 PGlite에서 별도의 역할과 auth 테이블을 만들어 실행합니다. Redis와 외부 API는 테스트 대역을 사용합니다. 테스트를 위해 운영 SQL을 재실행하거나 운영 계정의 권한을 바꿀 필요가 없습니다.

## 수동 점검

1. [화면](http://127.0.0.1:8502/)과 [API 상태](http://127.0.0.1:8001/health)를 확인합니다. 홈에서 추천 → 추가 질문 → 맛집 찾기까지 진행합니다.
2. 개발 계정으로 로그인·새로고침·로그아웃을 확인합니다. 소셜 로그인을 변경했다면 같은 브라우저로 인증 복귀도 확인합니다.
3. 테스트용 사진을 저장하고 새로고침합니다. 비공개 프로필과 공개 메뉴의 접근 범위를 [Storage 안내](SUPABASE_SETUP.md)와 대조합니다.
4. 지도 설정을 끈 상태의 안내를 확인합니다. 실제 호출은 [지도 설정](PLACES.md)을 확인한 개발 환경에서만 진행합니다.
5. 운영 센터의 역할별 접근과 좁은 화면 배치를 확인합니다. 실제 계정 삭제·위임이나 유료 서비스 활성화는 점검 대상에서 제외합니다.

[개발 브랜치에 반영](GIT_WORKFLOW.md)
