-- 02 · schema.sql 이후. 서버가 회원 목록과 공개 리뷰 관리에 사용하는 권한.
begin;
grant select(id,nickname) on public.meal_profiles to service_role;
grant select,insert(user_id),delete on public.meal_admins to service_role;
grant select(id,owner_id,place,rating,body,published,created_at),update(published),delete on public.meal_reviews to service_role;
notify pgrst, 'reload schema';
commit;
