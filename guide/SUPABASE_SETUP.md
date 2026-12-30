# Supabase 설치와 변경

[빠른 시작](../QUICKSTART.md) · [환경변수](ENV_SETUP.md) · [관리자](ADMIN.md)

## 기존 팀 개발 DB에 연결

이미 구성된 프로젝트를 쓰는 팀원은 [접속 정보](ENV_SETUP.md)만 설정합니다. 클론할 때마다 SQL이나 시드 명령을 실행할 필요가 없습니다. 기존 DB를 업그레이드하는 담당자는 아래 **기존 설치 변경**을 먼저 확인합니다.

## 신규 프로젝트 설치 순서

Supabase SQL Editor에서 **대상 프로젝트 이름을 확인**하고 각 파일 전체를 순서대로 실행합니다. 파일별로 트랜잭션이 있으므로 실패하면 다음 단계로 넘어가기 전에 오류를 해결합니다.

| 순서 | 실행 파일 | 만들어지는 항목 |
|---|---|---|
| 1 | [schema.sql](../sql/schema.sql) | 프로필, 리뷰, 관리자 테이블, 본인 데이터 정책, 닉네임·공개 리뷰·탈퇴 함수 |
| 2 | [admin.sql](../sql/admin.sql) | 백엔드 서비스 역할이 사용할 회원·리뷰 관리 권한 |
| 3 | [ranking.sql](../sql/ranking.sql) | 추천·주문 메뉴와 피드백 컬럼, 공개 리뷰 인덱스, 신규 리뷰 매장 키 정책 |
| 4 | [operations.sql](../sql/operations.sql) | 비공개 meal_ops 스키마, 메뉴·추천 설정·신고·작업 이력·통계 RPC |
| 5 | [ownership.sql](../sql/ownership.sql) | 최초 관리자 등록 후 최고 관리자 지정 및 위임 함수 |

5번은 인증을 마친 관리자 계정이 준비된 뒤 실행합니다. [최초 등록 절차](ADMIN.md)를 따르세요. 신규 설치에는 [images.sql](../sql/images.sql)을 별도로 실행할 필요가 없습니다.

### 메뉴 초기화

1~4번을 완료하고 개발용 환경변수를 작성합니다. **빈 신규 프로젝트**에서만 저장소 루트 기준으로 실행합니다.

```powershell
Set-Location backend
uv run --locked python -m app.seed
```

기본 메뉴 36개와 카탈로그 버전이 등록됩니다. 기존 메타데이터가 있으면 시드는 건너뜁니다. 카탈로그만 남아 있는 불완전한 설치에서는 먼저 상태를 확인하세요. 아래 쿼리는 SQL Editor에서 읽기 전용으로 실행할 수 있습니다.

```sql
select count(*) as menu_count from meal_ops.catalog where kind = 'menus';
select value as revision from meal_ops.meta where key = 'revision';
select to_regprocedure('public.meal_operations(text,jsonb)') as operations_rpc;
```

### 사진 저장소

Supabase Storage에서 다음 버킷을 만듭니다. 두 버킷에 허용 MIME 유형 `image/webp`, 파일 크기 제한 256000바이트를 설정합니다. API 요청의 원본 제한과 변환된 파일의 저장 한도는 다릅니다.

| 버킷 | 공개 설정 | DB 저장값 | 화면에서 확인 |
|---|---|---|---|
| meal-avatars | 비공개 | meal_profiles.avatar에 본인 UUID/파일명.webp | 내 정보 → 내 정보 수정 |
| meal-menus | 공개 | meal_ops.catalog의 content.image에 공개 URL | 운영 센터 → 추천 메뉴 |

- 업로드는 백엔드가 처리합니다. 공개 쓰기 권한을 추가할 필요가 없습니다. 프로필은 본인 세션으로만 조회하고 메뉴 사진은 주소를 아는 누구나 볼 수 있습니다.
- JPG·PNG·WebP 정지 사진은 최대 6MB, 2천만 화소입니다. 서버가 긴 변을 프로필 240px, 메뉴 400px 이내로 맞추고 WebP로 저장합니다.
- 교체 시 DB 저장에 성공하면 이전 파일을 정리합니다. 응답이 불확실하면 파일이 남을 수 있습니다. 서버 로그의 `Storage cleanup failed`와 DB 참조를 대조한 뒤 처리하세요.
- 테스트 계정으로 사진을 저장하고 새로고침한 뒤 버킷의 파일과 DB 값을 확인합니다. 앱에서 사진을 제거했을 때도 함께 확인합니다.

## 기존 설치 변경

변경 전 백업과 개발용 복제본을 준비하고, 해당 DB에 누락된 부분만 적용합니다. 현재 브랜치의 SQL 파일을 수정해도 이미 배포된 DB는 자동으로 바뀌지 않습니다.

- **사진 경로** — 이전 JPEG 문자열만 허용하는 프로필에는 [images.sql](../sql/images.sql)을 사용합니다. 버킷을 생성하거나 원본을 변환하는 SQL은 아닙니다. 남아 있는 JPEG는 앱에서 프로필을 다시 저장할 때 이전됩니다.
- **리뷰** — [ranking.sql](../sql/ranking.sql)은 인증 회원의 신규 등록에 `google:g`와 64자리 소문자 16진수를 요구합니다. 기존 리뷰의 조회·수정과 공개 여부는 유지합니다.
- **운영 기능** — 기존 운영 함수 변경은 [operations.sql](../sql/operations.sql)의 차이를 검토합니다. 현재 카탈로그 요청은 menus만 지원합니다. 이전 예시 매장 행은 삭제하지 않습니다. 시드를 재실행하지 마세요.
- **추천 설정** — 저장된 설정이 있는지 아래에서 확인합니다. 이전 6항목 가중치나 숫자 매장 ID가 있으면 [현재 형식](PLACES.md)으로 별도 변환이 필요합니다. SQL 실행만으로 기존 추천 설정이 변환되지는 않습니다.
- **관리자** — 이미 소유자가 있으면 최초 등록을 반복하지 않습니다. 위임은 운영 센터를 사용합니다.

```sql
select count(*) filter (where avatar like 'data:image/jpeg;base64,%') as legacy_avatars
from public.meal_profiles;
select config->'weights' as weights, config ? 'use_ai' as old_setting
from meal_ops.ranking where id = 1;
```

마지막으로 [인증 복귀 주소](AUTH_SETUP.md), 프로필 저장, 공개·비공개 리뷰, 운영 센터 연결 상태를 확인합니다.
