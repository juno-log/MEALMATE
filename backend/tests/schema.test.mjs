import {PGlite} from '@electric-sql/pglite'
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const db=new PGlite()
const schema=readFileSync('../sql/schema.sql','utf8')
const a='11111111-1111-4111-8111-111111111111',b='22222222-2222-4222-8222-222222222222'
await db.exec(`create role service_role;create role anon;create role authenticated;
create schema auth;
create table auth.users(id uuid primary key);
create table auth.sessions(id uuid,user_id uuid,created_at timestamptz);
create function auth.uid() returns uuid language sql as $$ select current_setting('test.uid',true)::uuid $$;
create function auth.jwt() returns jsonb language sql as $$ select jsonb_build_object('session_id',auth.uid()) $$;
grant usage on schema auth to anon,authenticated;
insert into auth.users values ('${a}'),('${b}');
insert into auth.sessions values ('${a}','${a}',now());
`)
await db.exec(schema)
await db.exec(schema)
const images=readFileSync('../sql/images.sql','utf8')
const admin=readFileSync('../sql/admin.sql','utf8')
for (const sql of [images,admin]) {
  await db.exec(sql)
  await db.exec(sql)
}

const ranking=readFileSync('../sql/ranking.sql','utf8')
await db.exec(ranking)
await db.exec(ranking)
const query=async s=>(await db.query(s)).rows
await db.exec(`set role authenticated;set test.uid='${a}';
insert into meal_profiles(nickname) values('테스터');
reset role;
insert into meal_reviews(place,rating,body,published) values ('식당',5,'좋아요',true),('식당',4,'개인',false);
set role authenticated;`)
await assert.rejects(query("insert into meal_reviews(place,rating,body) values ('식당',4,'신규')"), {code:'42501'})
await db.exec("update meal_reviews set body='이전 리뷰 수정' where place='식당' and not published")
assert.equal((await query("select * from meal_reviews where body='이전 리뷰 수정'")).length,1)
await db.exec(`update meal_profiles set avatar='${a}/${'a'.repeat(32)}.webp'`)
await assert.rejects(query(`update meal_profiles set avatar='${b}/${'a'.repeat(32)}.webp'`))
await db.exec("insert into meal_reviews(place,rating,body,suggested_menu,ordered_menu,menu_available,recommendation_helpful) values ('google:gaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',4,'테스트','갈비탕','왕갈비탕',true,true)")
await db.exec("update meal_reviews set menu_available=false where suggested_menu='갈비탕'")
assert.equal((await query("select menu_available from meal_reviews where suggested_menu='갈비탕'"))[0].menu_available,false)
await assert.rejects(query("update meal_reviews set suggested_menu='짬뽕'"))
await assert.rejects(query('insert into meal_admins values(auth.uid())'))
await db.exec(`set role anon`)
assert.equal((await query("select * from meal_public_reviews('식당')")).length,1)
await assert.rejects(query('select * from meal_profiles'))
await assert.rejects(query('select meal_delete_self()'))
await db.exec(`set role authenticated;set test.uid='${b}'`)
assert.equal((await query("select * from meal_reviews")).length,0)
assert.equal((await query("select * from meal_profiles")).length,0)
assert.equal((await query("select meal_name_free('테스터') as ok"))[0].ok,false)
await assert.rejects(query("insert into meal_profiles(nickname) values('테스터')"))
await assert.rejects(query('select meal_delete_self()'))
await db.exec(`reset role;insert into meal_admins values ('${b}'); set role authenticated;`)
assert.equal((await query('select * from meal_reviews')).length,1)
await db.exec(`set test.uid='${a}';select meal_delete_self();reset role;`)
assert.equal((await query('select * from meal_profiles')).length,0)
assert.equal((await query('select * from meal_reviews')).length,0)
assert.equal((await query('select * from auth.users'))[0].id,b)
const ownership=readFileSync('../sql/ownership.sql','utf8')
await db.exec(readFileSync('../sql/operations.sql','utf8'))
await db.exec(`alter table auth.users add email text,add banned_until timestamptz,add deleted_at timestamptz,
add email_confirmed_at timestamptz default now(), add encrypted_password text default null;
insert into auth.users(id,email) values ('${a}','new@example.invalid');
update auth.users set email='old@example.invalid' where id='${b}'`)
await db.exec(ownership)
await db.exec(ownership)
await assert.rejects(query(`select meal_operations('catalog', '{"kind":"places"}')`), {code:'22023'})
await db.exec(`insert into meal_admins values ('${a}');set role authenticated`)
await assert.rejects(query('select meal_ownership()'))
await db.exec('reset role')
await assert.rejects(query(`delete from meal_admins where user_id='${b}'`))
const change=`select meal_ownership('${b}','${a}','new@example.invalid') as id`
await db.exec('set role service_role')
assert.equal((await query(change.replace('new@','wrong@')))[0].id,null)
await db.exec('reset role;alter table meal_ops.history add constraint simulate_failure check (false)')
await assert.rejects(query(change))
assert.equal((await query('select meal_ownership() id'))[0].id,b)
await db.exec('alter table meal_ops.history drop constraint simulate_failure;set role service_role')
assert.equal((await query(change))[0].id,a)
assert.equal((await query(change))[0].id,null)
await db.exec('reset role')
await db.exec(ownership)
assert.equal((await query('select meal_ownership() id'))[0].id,a)
assert.equal((await query('select * from meal_ops.history')).length,1)
await assert.rejects(query(`delete from auth.users where id='${a}'`))
console.log('PASS: owner transfer, audit rollback, replay, access, owner protection')
await db.close()
console.log('PASS: migration twice, guest, member, admin, nickname, deletion and cascade')
