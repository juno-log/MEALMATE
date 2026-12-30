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
commit;
