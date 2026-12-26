import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {JSDOM} from 'jsdom'


const {window}=new JSDOM(readFileSync('app/static/index.html','utf8'),{url:'http://127.0.0.1:8000/'})
for(const name of ['window','document','location','history','sessionStorage','localStorage','FormData','FileReader']){
  Object.defineProperty(globalThis,name,{value:window[name],configurable:true})
}
window.scrollTo=()=>{}
const user={id:'example',email:'local@example.invalid',user_metadata:{nickname:'테스터'}}
let mapCalls=0
let lastChat
let registered, saved, loggedIn=false, storedReview, sent, loggedOut=false
localStorage.setItem('meal-abcdefghijklmnopqrst','old-token')
globalThis.fetch=async (path,opts={})=>{
  const body=opts.body && JSON.parse(opts.body)
  const method=opts.method||'GET'
  assert.ok(path.startsWith('/api/'))
  if(!path.includes('/recommend') && !path.includes('/places')){
    assert.equal(opts.credentials,'same-origin')
    assert.equal(opts.headers['X-Meal-Request'],'1')
    assert.equal(opts.headers.Authorization,undefined)
  }
  const endpoint=path.split('?')[0]
  let result={}
  switch(endpoint){
    case '/api/auth/session': result={user:null};break
    case '/api/auth/mail': sent=body.email;break
    case '/api/auth/signup': registered=body;break
    case '/api/auth/nickname': result=true;break
    case '/api/auth/login': loggedIn=body.keep;result={user};break
    case '/api/auth/logout':loggedOut=true;break
    case '/api/profile': if(body)saved=body;result=saved||null;break
    case '/api/profile/admin':result=false;break
    case '/api/reviews':if(method==='POST')storedReview=body;result=storedReview?[storedReview]:[];break
    case '/api/chat': lastChat=body;result={source:'rules',dishes:[{tags:[],category:'한식',name:'국밥',style:'든든하게'}]};break
    case '/api/recommend':result=[{tags:[],category:'한식',name:'국밥',style:'든든하게'}];break
    case '/api/places':
      assert.equal(method,'POST')
      assert.ok(body.local_only)
      if(body.point)assert.deepEqual(body.point,{x:126.91,y:37.48})
      else assert.equal(body.origin,'서울역')
      assert.equal(body.dish,'국밥')
      assert.equal(opts.headers['X-Meal-Request'],'1')
      assert.equal(body.include_map,true)
      const point={x:126.91,y:37.48}
      result={origin_point:point,places:[{point,id:'123',review_key:'kakao:123|정성식당',name:'정성식당',meters:200,minutes:null,category:'한식',address:'서울'},{point,name:'두번째',meters:200,address:'서울'}]};break
    case '/api/places/map':
      mapCalls++
      return {ok:mapCalls!==1,blob:async()=>new window.Blob(['mock'],{type:'image/png'})}
    case '/api/auth/providers':result={google:true};break
    case '/api/auth/google':result={connected:true,can_unlink:false};break
    default:throw Error('unexpected '+path)
  }
  return Response.json(result)
}
await import('../app/static/app.js')
const $=s=>document.querySelector(s)
const go=async name=>document.onclick({target:$(`[data-go="${name}"]`)})
const submit=async values=>{
  const form=$('form')
  for(const [k,v] of Object.entries(values))form.elements[k].value=v
  await document.onsubmit({target:form,preventDefault(){}})
}
await go('me')
assert.ok($('#login'))
assert.equal($('.google').disabled,false)
assert.ok($('.naver').disabled)
await go('forgot')
await submit({email:user.email})
assert.equal(sent,user.email)
await go('me')
await go('signup')
await submit({email:user.email,nickname:'테스터',password:'mockpass',repeat:'wrong'})
assert.equal(registered,undefined)
await go('check')
assert.match($('#name-status').textContent,/가능/)
await submit({repeat:'mockpass'})
assert.equal(registered.nickname,'테스터')
assert.equal(registered.repeat,undefined)
await go('me')
$('input[name=keep]').checked=true
await submit({email:user.email,password:'mockpass'})
assert.ok(loggedIn)
assert.equal(localStorage.length,0)
assert.equal(sessionStorage.length,0)
assert.ok($('#profile'))
await submit({station:'서울역'})
assert.equal(saved.station,'서울역')
assert.match($('main').textContent,/일반 회원/)
await go('googleSettings')
assert.match($('main').textContent,/Google 계정이 연결/)
assert.equal($('[data-go="disconnect:google"]'),null)
await go('home')
$('#local').checked=true
$('#wish').value='뜨끈한 국물'
await go('start')
assert.equal(lastChat.message,'뜨끈한 국물')
assert.ok(lastChat.local_only)
await submit({message:'<img src=no> 말고'})
assert.equal($('.thread img'),null)
assert.equal($('.thread').children.length,4)
await go('again')
assert.equal(lastChat.action,'again')
await go('search')
assert.equal($('#origin').placeholder,'현재 위치')
assert.equal($('#origin').value,'')
assert.equal($('[name=radius]').value,'2000')
let located=0
Object.defineProperty(globalThis,'navigator',{configurable:true,value:{geolocation:{getCurrentPosition(ok){located++;ok({coords:{longitude:126.91,latitude:37.48}})}}}})
assert.equal(located,0)
await go('locate')
assert.equal($('#origin').value,'현재 위치')
assert.ok($('#origin').dataset.x)
await submit({})
assert.equal(located,1)
assert.equal($('.retry-map').hidden,false)
assert.ok($('.restaurant'))
await go('search')
await go('stationSaved')
assert.equal($('#origin').value,'서울역')
await submit({origin:'서울역'})
for(let i=0;i<50&&!$('.map-pin');i++)await new Promise(r=>setTimeout(r,10))
const pins=document.querySelectorAll('.map-pin')
assert.equal(pins.length,2)
assert.notEqual(pins[0].style.left,pins[1].style.left)
pins[1].click()
assert.match($('.map-summary').textContent,/두번째/)
assert.match($('.mapped').textContent,/두번째/)
assert.equal(mapCalls,2)
pins[0].click()
const within=$('#within')
within.value='두 번 째'
within.oninput()
assert.equal(document.querySelectorAll('.map-pin').length,1)
assert.equal($('.map-pin').textContent,'2')
$('#only-confirmed').checked=true
$('#only-confirmed').onchange()
assert.ok($('.place-map').hidden)
within.value=''
$('#only-confirmed').checked=false
within.oninput()
assert.equal(document.querySelectorAll('.map-pin').length,2)
$('.zoom-in').click()
for(let i=0;i<50&&$('.zoom-in').disabled;i++)await new Promise(r=>setTimeout(r,10))
$('.map-all').click()
assert.equal(mapCalls,3)
$('.zoom-in').click()
assert.equal(mapCalls,3)
await go('place:0');assert.ok($('a[href*="place.map.kakao.com"]'));await go('write')
await submit({menu_available:'yes',ordered_menu:'국밥',recommendation_helpful:'no',body:'<img src=x onerror=alert(1)>'})
assert.equal(storedReview.place,'kakao:123|정성식당')
assert.equal(storedReview.published,false)
assert.equal(storedReview.suggested_menu,'국밥')
assert.equal(storedReview.menu_available,true)
assert.equal(storedReview.recommendation_helpful,false)
assert.equal($('article img'),null)
await go('leave')
assert.ok($('#leave'))
await go('me')
await go('logout')
assert.ok(loggedOut)
assert.equal(localStorage.getItem('meal-test.remember'),null)
console.log('PASS: guest, password mail, signup, remember, profile, private review, escaping, withdrawal form, logout')
window.close()


