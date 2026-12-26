import {JSDOM} from 'jsdom'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
const html=readFileSync('app/console/index.html','utf8')
const js=readFileSync('app/static/console.js','utf8')
const today={day:'2026-12-25',recommend:7}
const data={ranking:{settings:{use_ai:true,weights:{menu:35,category:20,ai:15,travel:15,reviews:10,taste:5},rules:{갈비탕:{aliases:['왕갈비탕'],categories:['갈비'],exclude:['분식'],blocked:[],verified:[]}}},feedback:[]},summary:{daily:[today],users:2,joined:1,reviews:0,reports:0,sessions:1,menus:36,places:3},
  users:[{id:'3',role:'ADMIN',email:'next@example.invalid',verified:true},{id:'2',role:'USER',email:'m@example.invalid',nickname:'<img onerror=bad>',verified:true}],
  menus:[{name:'국밥',active:true,category:'한식',style:'든든하게',tags:[]}],
  places:[{name:'식당',active:true,walk:3,naver:4,google:4}],
  reviews:[{place:'식당',body:'<img onerror=bad>',rating:4,reports:'광고'}],
  system:{daily:[today],redis:true,supabase:true,revision:2,failures:[]},logs:[]}
for(const [page,value] of Object.entries(data)){
  const {window:w}=new JSDOM(html,{url:'http://localhost/admin'+(page==='summary'?'':'/'+page),runScripts:'outside-only'})
  w.HTMLDialogElement.prototype.showModal=function(){this.open=true}
  w.fetch=async path=>({ok:true,json:async()=>path.endsWith('/me')?{id:'1',role:'SUPER_ADMIN'}:value})
  w.eval(js)
  await new Promise(resolve=>setImmediate(resolve))
  const $=s=>w.document.querySelector(s)
  assert.ok($('.panel'),$('#content').textContent)
  assert.ok(!$('#content img'))
  if(page==='ranking'){
    assert.equal($('input[name=aliases]').value,'왕갈비탕')
    assert.match($('output').textContent,/100 \/ 100/)
  }
  if(page==='summary'){
    assert.match($('#trend-total').textContent,/7회/)
    $('#metric').value='search'
    $('#metric').onchange()
    assert.match($('#trend-total').textContent,/0회/)
  }
  if(page==='users'){
    $('.tools input').value='m@example 회원'
    $('.tools input').oninput({target:$('.tools input')})
    assert.ok($('#list article'))
    $('.tools input').value='unknown'
    $('.tools input').oninput({target:$('.tools input')})
    assert.ok(!$('#list article'))
    $('[data-act=resetFilters]').click()
    $('[data-act="user:1"]').click()
    assert.ok(!$('[data-act^="transfer:"]'))
    $('[data-act="user:0"]').click()
    $('[data-act="transfer:0"]').click()
    assert.ok($('#transfer-form input[name=email]'))
    assert.equal($('#transfer-form input[name=password]'),null)
    $('[data-act="user:1"]').click()
    assert.equal($('#level').options.length,3)
  }
  if(['menus','places'].includes(page)){
    $('[data-act^="edit:"]').click()
    assert.equal($('form input').value,value[0].name)
  }
  w.close()
}
console.log('PASS: eight admin pages, escaping, user roles, catalog forms')
