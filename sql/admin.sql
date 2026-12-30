begin;
grant select(id,nickname) on public.meal_profiles to service_role;
grant select,insert(user_id),delete on public.meal_admins to service_role;
grant select(id,owner_id,place,rating,body,published,created_at),update(published),delete on public.meal_reviews to service_role;
commit;
