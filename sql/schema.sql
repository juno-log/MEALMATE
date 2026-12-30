-- 01 · 신규 설치 기본 스키마. 실행 순서와 기존 설치 변경은 guide/SUPABASE_SETUP.md 참조.
-- Supabase SQL Editor에서 프로젝트 소유자로 실행. 기존 비공개 리뷰는 공개하지 않습니다.
begin;
create table if not exists public.meal_profiles (
  id uuid primary key default auth.uid() references auth.users(id) on delete cascade,
  nickname text not null check(nickname ~ '^[가-힣a-zA-Z0-9_]{2,16}$'),
  likes text not null default '' check(length(likes)<=100),
  dislikes text not null default '' check(length(dislikes)<=100),
  station text not null default '' check(length(station)<=50),
  -- 기존 JPEG는 읽을 수 있도록 유지한다. 새 파일의 소유자 폴더는 프로필 UUID와 같아야 한다.
  avatar text not null default '' constraint meal_profiles_avatar_check check(avatar='' or
    (length(avatar)<100000 and avatar ~ '^data:image/jpeg;base64,[A-Za-z0-9+/=]+$') or
    avatar ~ ('^' || id::text || '/[0-9a-f]{32}[.]webp$')),
  created_at timestamptz not null default now()
);
create unique index if not exists meal_nickname on public.meal_profiles(lower(nickname));
alter table public.meal_profiles enable row level security;
revoke all on public.meal_profiles from public, anon, authenticated;
grant select, insert(nickname,likes,dislikes,station,avatar), update(nickname,likes,dislikes,station,avatar)
  on public.meal_profiles to authenticated;
drop policy if exists meal_own_profile on public.meal_profiles;
create policy meal_own_profile on public.meal_profiles to authenticated
 using(id=auth.uid()) with check(id=auth.uid());

create table if not exists public.meal_admins (
  user_id uuid primary key references auth.users(id) on delete cascade
);
alter table public.meal_admins enable row level security;
revoke all on public.meal_admins from public, anon, authenticated;

create or replace function public.meal_is_admin() returns boolean
language sql stable security definer set search_path='' as $$
 select exists(select 1 from public.meal_admins where user_id=auth.uid())
$$;
revoke all on function public.meal_is_admin() from public,anon;
grant execute on function public.meal_is_admin() to authenticated;

create or replace function public.meal_name_free(candidate text) returns boolean
language sql stable security definer set search_path='' as $$
 select candidate ~ '^[가-힣a-zA-Z0-9_]{2,16}$' and not exists (
  select 1 from public.meal_profiles
  where lower(nickname)=lower(candidate) and id is distinct from auth.uid())
$$;
revoke all on function public.meal_name_free(text) from public;
grant execute on function public.meal_name_free(text) to anon,authenticated;

create table if not exists public.meal_reviews (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  -- 이력 보존을 위해 기존 값은 유지한다. 신규 등록 정책은 ranking.sql에서 설정한다.
  place text not null check (length(place) between 1 and 80),
  rating smallint not null check (rating between 1 and 5),
  body text not null check (length(trim(body)) between 1 and 500),
  created_at timestamptz not null default now()
);
alter table public.meal_reviews add column if not exists published boolean not null default false;
create index if not exists meal_reviews_owner on public.meal_reviews(owner_id, created_at desc);
create index if not exists meal_reviews_place on public.meal_reviews(place,created_at desc) where published;
alter table public.meal_reviews enable row level security;
revoke all on public.meal_reviews from public, anon, authenticated;
grant select, delete, insert(place,rating,body,published), update(rating,body,published) on public.meal_reviews to authenticated;
drop policy if exists own_reviews on public.meal_reviews;
create policy own_reviews on public.meal_reviews for all to authenticated
 using(owner_id=auth.uid()) with check(owner_id=auth.uid() and exists(select 1 from public.meal_profiles where id=auth.uid()));
drop policy if exists meal_moderate on public.meal_reviews;
create policy meal_moderate on public.meal_reviews for delete to authenticated
 using(public.meal_is_admin() and published);
drop policy if exists meal_admin_read on public.meal_reviews;
create policy meal_admin_read on public.meal_reviews for select to authenticated
 using(public.meal_is_admin() and published);

create or replace function public.meal_public_reviews(restaurant text)
returns table(review_id uuid, nickname text, rating smallint, body text)
language sql stable security definer set search_path='' as $$
 select r.id,p.nickname,r.rating,r.body from public.meal_reviews r
 join public.meal_profiles p on p.id=r.owner_id
 where r.published and r.place=restaurant order by r.created_at desc limit 50
$$;
revoke all on function public.meal_public_reviews(text) from public;
grant execute on function public.meal_public_reviews(text) to anon,authenticated;

-- 새 로그인으로 발급된 현재 세션만 허용. 대상 ID를 클라이언트에서 받지 않습니다.
create or replace function public.meal_delete_self() returns void
language plpgsql security definer set search_path='' as $$
declare uid uuid := auth.uid();
begin
 if uid is null or not exists (
   select 1 from auth.sessions s where s.user_id=uid
   and s.id=(auth.jwt()->>'session_id')::uuid
   and s.created_at > now()-interval '10 minutes'
 ) then raise exception 'recent_login_required'; end if;
 delete from auth.users where id=uid;
 if not found then raise exception 'account_missing'; end if;
end;
$$;
revoke all on function public.meal_delete_self() from public,anon;
grant execute on function public.meal_delete_self() to authenticated;
notify pgrst, 'reload schema';
commit;
