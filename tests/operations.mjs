import {PGlite} from '@electric-sql/pglite'
import {readFileSync} from 'node:fs'
import {createInterface} from 'node:readline'
import assert from 'node:assert/strict'
const db=new PGlite()
await db.exec('create role anon; create role authenticated; create role service_role;')
const sql=readFileSync('supabase/operations.sql','utf8').replace(/^\uFEFF/,'')
await db.exec(sql)
await db.exec(sql)
for(const role of ['anon','authenticated','service_role']){
  const {rows}=await db.query("select has_function_privilege($1,'public.meal_operations(text,jsonb)','execute') ok",[role])
  assert.equal(rows[0].ok,role==='service_role')
}
await db.exec('set role service_role')
console.log('ready')
for await(const line of createInterface({input:process.stdin})){
  const [op,p]=JSON.parse(line)
  try{
    if(op==='reset')await db.exec('rollback;begin')
    await db.exec('savepoint test_op')
    const result=op==='reset'?null:(await db.query('select public.meal_operations($1,$2) as value',[op,JSON.stringify(p)])).rows[0].value
    await db.exec('release savepoint test_op')
    console.log(JSON.stringify({result}))
  }catch(e){
    await db.exec('rollback to savepoint test_op')
    console.log(JSON.stringify({code:e.code,message:e.message}))
  }
}
await db.close()
