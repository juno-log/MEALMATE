-- 05 · operations.sql 적용 후 최초 관리자 한 명을 등록하고 실행한다. 기존 소유자는 유지한다.
begin;
create table if not exists meal_ops.ownership (
  singleton boolean primary key default true check(singleton),
  user_id uuid not null references public.meal_admins(user_id) on delete restrict
);
alter table meal_ops.ownership enable row level security;
revoke all on meal_ops.ownership from public, anon, authenticated, service_role;

-- Bootstrap only with one unambiguous existing admin. Never reset on re-run.
do $$
begin
  if not exists (select 1 from meal_ops.ownership) then
    if (select count(*) from public.meal_admins) <> 1 then
      raise exception 'Select the initial owner explicitly';
    end if;
    insert into meal_ops.ownership(user_id)
      select a.user_id from public.meal_admins a join auth.users u on u.id=a.user_id
      where u.email_confirmed_at is not null and u.deleted_at is null
        and (u.banned_until is null or u.banned_until <= now());
    if not found then
      raise exception 'Initial owner must be an active email-confirmed admin';
    end if;
  end if;
end $$;

create or replace function public.meal_ownership(
  expected uuid default null, successor uuid default null, confirmed_email text default null
) returns uuid language plpgsql security definer set search_path = '' as $$
declare prior uuid; matched integer;
begin
  if expected is null and successor is null and confirmed_email is null then
    return (select user_id from meal_ops.ownership where singleton);
  end if;
  select user_id into strict prior from meal_ops.ownership where singleton for update;
  if expected is distinct from prior or successor is null or successor = prior then
    return null;
  end if;
  perform 1 from auth.users u join public.meal_admins a on a.user_id=u.id
    where u.id in (prior, successor) and u.email_confirmed_at is not null
      and (u.banned_until is null or u.banned_until <= now())
      and u.deleted_at is null
      and (u.id=prior or lower(u.email)=lower(confirmed_email))
    order by u.id for update of u,a;
  get diagnostics matched = row_count;
  if matched <> 2 then
    return null;
  end if;
  update meal_ops.ownership set user_id=successor where singleton;
  insert into meal_ops.history(stamp,actor,action,target)
    values(extract(epoch from now())::bigint,prior::text,'최고 관리자 위임',successor::text);
  return successor;
end $$;
revoke all on function public.meal_ownership(uuid,uuid,text) from public, anon, authenticated;
grant execute on function public.meal_ownership(uuid,uuid,text) to service_role;
notify pgrst, 'reload schema';
commit;
select 'owner_ready' as status from meal_ops.ownership where singleton;
