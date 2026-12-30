-- 기존 DB 전용 · schema.sql의 avatar 제약을 맞춘다. 버킷을 만들거나 기존 파일을 변환하지 않는다.
begin;
alter table public.meal_profiles drop constraint if exists meal_profiles_avatar_check,
  add constraint meal_profiles_avatar_check check (
    avatar='' or (length(avatar)<100000 and avatar ~ '^data:image/jpeg;base64,[A-Za-z0-9+/=]+$')
    or avatar ~ ('^' || id::text || '/[0-9a-f]{32}[.]webp$')
  );
notify pgrst, 'reload schema';
commit;
