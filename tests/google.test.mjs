import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {JSDOM} from 'jsdom'

const naver=process.argv.includes('--naver')
const {window}=new JSDOM(readFileSync('app/static/index.html','utf8'),{url:'http://127.0.0.1:8000/?code=one-time-code'})
for(const name of ['window','document','location','history','sessionStorage','localStorage','FormData']){
  Object.defineProperty(globalThis,name,{value:window[name],configurable:true})
}
window.scrollTo=()=>{}
const $=s=>document.querySelector(s)
let saved,exchanged=false,photoRequested=false
globalThis.fetch=async (path,opts)=>{
  assert.equal(opts.credentials,'same-origin')
  switch(path){
    case '/api/auth/providers':return Response.json({google:true,'custom:naver':naver})
    case '/api/auth/exchange':
      assert.equal(location.search,'')
      assert.equal(JSON.parse(opts.body).code,'one-time-code')
      exchanged=true
      return Response.json({user:{id:'test',google:!naver,naver,user_metadata:{nickname:'자동저장금지'}}})
    case '/api/profile':
      if(opts.body)saved=JSON.parse(opts.body)
      return Response.json(saved||null)
    case '/api/auth/google/photo':
      photoRequested=true
      return new Response(null,{status:204})
    case '/api/profile/admin':return Response.json(false)
    case '/api/reviews':return Response.json([])
    default:throw Error('unexpected '+path)
  }
}
await import('../app/static/app.js')
assert.ok(exchanged && photoRequested===!naver && !saved)
assert.equal($('[name=nickname]').value,'')
$('[name=nickname]').value='선택한이름'
await document.onsubmit({target:$('#profile'),preventDefault(){}})
assert.equal(saved.nickname,'선택한이름')
assert.equal(saved.avatar,'')
assert.ok($('[data-go=googleSettings]'))
assert.equal(localStorage.length+sessionStorage.length,0)
if(naver){
  assert.ok($('[data-go=naverSettings]'))
  assert.ok(!$('[data-go=password]'))
}
console.log('PASS:',naver?'Naver':'Google','callback, nickname choice, absent photo, profile save')
