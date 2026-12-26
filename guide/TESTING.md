# 개발 환경 검증

## uv로 검증

루트에서 실행합니다. Node.js와 npm이 필요하며, npm 의존성이 이미 설치되어 있다면 `npm.cmd ci`는 생략할 수 있습니다.

```powershell
uv sync --locked
npm.cmd ci --ignore-scripts
uv run --locked python -B -m pytest -q -p no:cacheprovider --tb=short
npm.cmd test
```

아래 두 절은 pip 방식입니다.

## 최초 설치

[새 PC 설정](NEW_PC_SETUP.md)으로 `.venv`를 만들고 Node.js와 npm을 설치합니다. 앱 서비스 실행은 Python만으로 가능하지만 Python 테스트도 PGlite를 실행하므로 Node.js가 필요합니다.

```powershell
Set-Location -LiteralPath 'C:\meal'
node --version
npm.cmd --version
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
npm.cmd ci --ignore-scripts
```

`npm.cmd ci`는 현재 프로젝트의 node_modules를 잠금 파일 기준으로 다시 설치합니다. 이미 설치된 상태에서는 다음 절만 실행합니다.

## 변경 후 반복 실행

```powershell
Set-Location -LiteralPath 'C:\meal'
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --tb=short
npm.cmd test
```

0.9.4 기준 Python 64개와 npm의 5개 실행 단계가 통과했습니다. Starlette TestClient의 httpx 관련 지원 중단 경고 1건이 남아 있습니다. 의존성 교체는 별도 호환성 작업으로 다룹니다.

- Python은 FastAPI API, 세션, 권한, 추천, 검색과 지도 등을 다룹니다. fakeredis와 테스트용 PGlite, 모의 인증·외부 응답을 사용합니다.
- npm은 화면 흐름, Google 및 네이버 콜백, SQL·접근 정책, 관리자 화면을 검사합니다. JSDOM은 실제 브라우저 레이아웃이나 휴대폰 GPS를 검증하지 않습니다.
- 특정 작업만 확인할 때는 `.\.venv\Scripts\python.exe -B -m pytest -q tests/test_naver.py` 또는 `node tests/google.test.mjs --naver`를 사용합니다.

## 실연동 점검과 구분

| 점검 | 영향 |
|---|---|
| `python -m app.check_redis` | 실제 Redis에 만료되는 테스트 키를 만들고 정리 |
| `python -m app.check_naver` | 제공자 설정과 인증 이동 주소 조회. 미등록이면 종료 코드 1, 주소 확인 실패는 2 |
| [빠른 실행 점검](../QUICKSTART.md) | 앱과 외부 연결 상태 확인. 실검색과 AI 호출은 쿼터 사용 |

위 모듈 실행 시 `python`은 가상환경 실행 파일을 가리킵니다. 375px·800px·1280px에서 긴 상호, 하단 메뉴 가림, 지도 마커, 채팅 입력을 확인하세요. 운영 회원의 삭제·정지·권한 변경은 회귀 테스트에 사용하지 않습니다.

[문서 목록](../README.md) · [Codex 인수인계](CODEX_HANDOFF.md)


## v0.9.4 성능 기록

동일 PC에서 운영 데이터를 읽기만 하는 관리자 함수의 경과 시간을 측정했습니다. 예열 후 중앙값이며 브라우저 렌더링, 인증 의존성 및 실제 로그인은 포함하지 않습니다.

| 구간 | 0.9.3 | 0.9.4 | 조건 |
|---|---:|---:|---|
| 운영 현황 | 654 ms | 348 ms | 각 3회 |
| 시스템 | 1,842 ms | 354 ms | 각 3회 |
| 리뷰 목록 | 927 ms | 331 ms | 순차·병렬 교대 각 7회 |
| 홈 JS·CSS 전송 | 57,735 B | 20,967 B | 본문 원본과 gzip 요청 비교, 이미지 제외 |

리뷰 1차 측정은 931 → 1,138 ms로 느려져 두 방식을 교대로 재측정했습니다. 네트워크 편차가 있어 서비스 응답 시간을 보장하는 숫자는 아닙니다.
홈 파일은 app.js, reviews.js, providers.js, place-map.js, style.css입니다. 개발자 도구 Network에서 캐시를 비우고 최초 로드와 재방문의 304 응답을 구분합니다.
사용량 통계는 응답 후 기록하므로 프로세스 강제 종료 시 누락될 수 있습니다. 요청 한도, 위임, 리뷰 수정은 요청 처리 중 완료합니다.
