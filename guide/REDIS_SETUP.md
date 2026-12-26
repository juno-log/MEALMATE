# Redis 세션과 캐시 연결

기존 구성은 외부 Redis를 이용합니다. 새 PC에 Redis 서버를 설치할 필요가 없습니다. Python 패키지 `redis`는 접속 클라이언트입니다.

## 1. 연결 준비

- [ ] 기존 Redis 서비스의 관리 화면에서 DB의 연결 정보 또는 Connect 메뉴를 엽니다. Redis 6.2 이상과 GETDEL을 지원해야 합니다.
- [ ] TLS가 적용된 Redis 프로토콜 URI를 `.env`의 `REDIS_URL`에 입력합니다. HTTPS REST 주소나 관리 콘솔 주소를 붙여 넣지 않습니다.
- [ ] 제공된 전체 URI를 우선 사용합니다. 직접 조합한다면 사용자명, 비밀번호, 호스트, 포트, DB 번호를 확인하고 비밀번호의 URL 특수문자를 인코딩합니다. 아래는 형식 예시입니다.

```dotenv
REDIS_URL=rediss://default:URL_ENCODED_PASSWORD@HOST:PORT/0
```

로컬에서 **이미 실행 중인** 별도 Redis를 이용할 때만 `redis://127.0.0.1:6379/0`을 사용할 수 있습니다. 원격 평문 접속은 앱에서 기본 차단합니다.

## 2. 점검

```powershell
Set-Location -LiteralPath 'C:\meal'
.\.venv\Scripts\python.exe -X utf8 -B -m app.check_redis
```

점검기는 임시 키를 만들고 저장·조회·TTL·GETDEL·INCR을 확인한 후 해당 키만 정리합니다. 성공 시 ‘Redis 연결 … 삭제 정상’이 표시됩니다. 설정을 수정했다면 서버를 재시작하세요.

| 증상 | 확인할 내용 |
|---|---|
| 형식 오류 | 공백·URI 스킴·호스트·포트 |
| AuthenticationError | 계정명, 비밀번호 인코딩, 키 교체 여부 |
| Timeout 또는 ConnectionError | 외부망 접속 가능 여부, 제공자 일시 중지, TLS 포트 |
| 특정 명령 실패 | Redis 버전, 명령 허용 범위, 요금제 한도 |

## 3. 앱에서 확인

일반 로그인은 유휴 30분, 자동 로그인은 최대 30일입니다. 브라우저에는 HttpOnly 세션 쿠키를, Redis에는 토큰과 세션·활성 집계·캐시·단기 요청 제한을 둡니다. 공용 메뉴·설정 캐시는 최대 60초입니다. 관리자 화면의 캐시 무효화는 로그인 세션을 종료하지 않습니다.

로그인 후 새로고침 → 내 정보 확인 → 로그아웃으로 점검합니다. 공유 Redis에서 전체 삭제 명령이나 전체 키 조회로 점검하지 마세요.

[빠른 실행](../QUICKSTART.md) · [회원 인증](AUTH_SETUP.md) · [문서 목록](../README.md)
