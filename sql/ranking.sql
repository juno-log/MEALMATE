-- 03 · schema.sql 및 admin.sql 이후. Google 매장별 리뷰와 추천 피드백.
begin;
alter table public.meal_reviews
  add column if not exists suggested_menu text check (length(suggested_menu) between 1 and 36),
  add column if not exists ordered_menu text check (length(ordered_menu) between 1 and 60),
  add column if not exists menu_available boolean,
  add column if not exists recommendation_helpful boolean;
grant insert(suggested_menu,ordered_menu,menu_available,recommendation_helpful),
  update(ordered_menu,menu_available,recommendation_helpful)
  on public.meal_reviews to authenticated;
grant select(suggested_menu,menu_available,recommendation_helpful)
  on public.meal_reviews to service_role;
-- 기존 리뷰 조회와 수정은 유지하고 앱 사용자의 새 등록에만 매장 키 형식을 적용한다.
drop policy if exists meal_google_review_insert on public.meal_reviews;
create policy meal_google_review_insert on public.meal_reviews
  as restrictive for insert to authenticated
  with check (place ~ '^google:g[0-9a-f]{64}$');

-- 공개 리뷰를 최신순으로 집계할 때 같은 시각은 id로 구분한다.
create index if not exists meal_reviews_public_recent
  on public.meal_reviews(created_at desc, id desc) where published;
notify pgrst, 'reload schema';
commit;
