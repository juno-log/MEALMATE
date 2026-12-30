# Google Maps 연동

backend/.env에 아래 값을 추가한다. API 키는 서버 전용이다. 기존 Google 소셜 로그인, Gemini 키와 별개다.

```dotenv
GOOGLE_MAPS_API_KEY=
GOOGLE_MAPS_FREE_CONFIRMED=false
GOOGLE_MAPS_PLACES_LIMIT=400
GOOGLE_MAPS_STATIC_LIMIT=400
GOOGLE_MAPS_ROUTES_LIMIT=500
```

1. Google Cloud 결제 계정의 기존 사용량과 [가격표](https://developers.google.com/maps/billing-and-pricing/pricing)를 확인한다. Places API (New), Maps Static API, Routes API를 사용할 수 있도록 프로젝트와 서버 키의 제한을 설정한다. 앱을 위해 결제 계정을 자동 생성하거나 API를 켜지 않는다.
2. API별 할당량과 사용량 알림을 설정한다. Places 검색은 전화번호 필드를 포함해 Enterprise가 적용될 수 있다. 검색당 출발지 1회, 음식점 최대 3회, 이동 시간은 상위 5곳까지, 정적 지도는 표시 및 재중심 시 호출한다. 국내 경로 지원은 실제 테스트가 필요하다.
3. 남은 무료량보다 낮게 한도를 정하고 확인한 경우에만 GOOGLE_MAPS_FREE_CONFIRMED=true로 변경 후 API를 재시작한다. 미확인 시 Google Maps 검색 링크만 사용한다. 무료 한도가 소진된 경우 false로 유지한다.
4. Redis에서 최근 32일간 시도한 요청을 종류별로 원자적으로 제한한다. 설정으로 기본 상한을 올릴 수 없다. 실패 시에도 차감하며 카운터 확인에 실패하면 요청을 보내지 않는다. Redis 삭제나 유실, 다른 프로젝트의 사용, 요금 변경은 앱에서 통제할 수 없다. 비용 0원을 보장하지 않는다.

## 식당 식별

기존 kakao 숫자 키의 리뷰와 설정을 보존한다. Google 매장은 google:g 뒤에 Place ID의 SHA-256을 붙인다. SQL 80자 제한을 지키고 식당 이름이나 주소를 저장하지 않는다. 내 리뷰에는 추천 메뉴와 식별자 일부를 표시한다. 다른 공급자의 동명 매장과 자동 통합하지 않는다. 관리자의 판매 확인, 차단에는 g로 시작하는 전체 매장 식별자를 사용한다. 검색 결과의 AI 재평가는 Google 정보의 외부 전송을 피하기 위해 건너뛴다.

장소 데이터는 해당 화면 세션에서만 이용하며 Google Maps 표기 및 제공자 정보를 유지한다. 공개 전 [데이터 및 표시 정책](https://developers.google.com/maps/documentation/places/web-service/policies), 공개 개인정보 처리방침과 이용약관을 점검한다.
