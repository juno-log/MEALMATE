import {mountMap} from './place-map.js'
let mapState,activeMap,pendingRequest
import {identities} from './providers.js'
import * as auth from './reviews.js'

const $ = s => document.querySelector(s)
const main = $('main')
const esc = v => String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const btn = (action,label,cls='') => `<button type="button" data-go="${action}" class="${cls}">${label}</button>`
const back = action => btn(action,'← 돌아가기','back')
const card = html => '<section>'+html+'</section>'
const grid = (a,b) => '<div class="grid">'+a+b+'</div>'
const single = html => '<div class="single">'+card(html)+'</div>'
const choice = {style:'자동',category:'전체',message:'',turn:0}
let dishes=[], dish, places=[], place, origin='', rows=[], editing, next, timer
const pick = (field,values) => '<div class="choices">'+values.map(v=>
  btn(field+':'+v, v==='자동'?'✧ 자동 추천':v,choice[field]===v?'on':'')).join('')+'</div>'

const followups=['맵지 않게','국물 위주로','첫 번째 빼고']
let turns=[],answer=null,localOnly=false,revision=0
function resetChat(){
  revision++;turns=[];answer=null;dish=null;dishes=[];choice.message='';choice.turn=0
  mapState=null;places=[];place=null;candidates=[]
}
function show(html,tab='chat'){
  revision++
  pendingRequest?.abort()
  pendingRequest=null
  activeMap?.destroy()
  activeMap=null
  main.innerHTML=html
  $('nav [data-go=me]').textContent=auth.signedIn()?'내 정보':'로그인'
  document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('active',b.dataset.go===tab))
  window.scrollTo(0,0)
}
let draft=''
function home(){
  if($('#local'))localOnly=$('#local').checked
  if($('#wish'))draft=$('#wish').value
  show(grid('<div class="hero" role="img" aria-label="MEALMATE 고민은 줄이고 맛있는 한 끼는 찾고"></div>',
    card(`<h1>오늘은 <em>어떤 한 끼</em>가<br>생각나세요?</h1>
    <h2>오늘의 식사 스타일</h2>${pick('style',['자동','가볍게','든든하게'])}
    <h2>음식 종류</h2>${pick('category',['한식','중식','일식','양식','아시안','분식'])}
    <label for="wish"><strong>오늘 당기는 음식</strong> <small>선택</small></label>
    <input id="wish" maxlength="200" value="${esc(draft)}" placeholder="비가 와서 얼큰한 국물이 먹고 싶어">
    <label class="check"><input type="checkbox" id="local" ${localOnly?'checked':''}> 로컬 전용 · 외부 AI 전송 끄기</label>
    <small>기본 모드는 Gemini에 음식 요청을 보냅니다. 개인 정보는 입력하지 마세요.</small>
    ${btn('start','✧  메뉴 추천받기','primary')}`)),'home')
}
async function query(path,body){
  pendingRequest=new AbortController()
  const res=await fetch('/api/'+path,{method:'POST',credentials:'same-origin',cache:'no-store',
    signal:pendingRequest.signal,headers:{'X-Meal-Request':'1','Content-Type':'application/json'},body:JSON.stringify(body)})
  const result=await res.json().catch(()=>null)
  if(!res.ok||!result)throw Error(result?.detail||'요청을 처리하지 못했어요. 잠시 후 다시 시도해 주세요.')
  return result
}
async function suggest(action='start'){
  if(action==='start'){
    localOnly=$('#local')?.checked??localOnly
    const wish=$('#wish')?.value.trim()||''
    resetChat()
    choice.message=wish
    draft=''
  }
  const text=action==='again'?'다른 메뉴를 추천해 줘':choice.message||choice.category+' · '+choice.style+' 추천해 줘'
  const request={...choice,message:action==='again'?'':choice.message,local_only:localOnly,action}
  show(single(`${back('home')}<div class="bubble mine">${esc(text)}</div><div role="status" class="thinking">메뉴를 고르고 있어요…</div><small>로컬 모델을 처음 열 때는 조금 더 걸릴 수 있어요.</small>`))
  const ticket=revision
  try{
    const data=await query('chat',request)
    if(ticket!==revision)return
    answer=data
    dishes=data.dishes
    dish=dishes[0]
    turns.push({text,name:dish.name,reason:data.reason})
    turns=turns.slice(-5)
    chat()
  }catch(e){
    if(ticket!==revision)return
    if(dish)chat();else home()
    error(e)
  }
}
function chat(){
  const icons={한식:'🍚',일식:'🍱',중식:'🥟',아시안:'🍜',양식:'🍝',분식:'🍢'}
  const photo=dish.image?'<img class="dish" style="object-fit:cover" alt="" src="'+esc(dish.image)+'">':dish.name==='돼지국밥'?'<div class="dish soup" role="img" aria-label="돼지국밥"></div>':'<div class="dish">'+icons[dish.category]+'</div>'
  const reason=dish===dishes[0]&&answer?.reason?esc(answer.reason):dish.name==='돼지국밥'?'따뜻한 국물에 부드러운 돼지고기가 가득한 한 끼예요.':
    (dish.tags.length?dish.tags.join(' · ')+' 취향을 반영했어요. ':'')+dish.category+' 메뉴 중 '+dish.style+' 즐기기 좋은 선택이에요.'
  const source={gemini:'Gemini',ollama:'Ollama · 로컬',rules:'기본 추천'}[answer.source]
  show(grid(card(`<div class="bar">${back('home')}${btn('reset','새 대화','link')}</div>
    <div class="bar"><h1>메뉴 추천</h1><span class="tag">${source}${answer.cached?' · 캐시':''}</span></div>
    <div class="thread" aria-live="polite">${turns.map(t=>`<div class="bubble mine">${esc(t.text)}</div><div class="bubble">오늘은 <strong>${esc(t.name)}</strong> 어때요?${t.reason?'<br>'+esc(t.reason):''}</div>`).join('')}</div>
    ${answer.note?'<small>'+esc(answer.note)+'</small>':''}
    <div class="row dish-tabs">${dishes.map((d,i)=>btn('dish:'+i,esc(d.name),d===dish?'on':'')).join('')}</div>
    <div class="followups" aria-label="추천 조건 바꾸기">${followups.map((v,i)=>btn('refine:'+i,v)).join('')}</div>
    <form class="row" id="ask"><input aria-label="취향" name="message" maxlength="200" placeholder="따뜻한 국물 요리" required><button class="on">전송</button></form>
    <small>${localOnly?'로컬 전용':'Gemini에 입력한 대화가 전송될 수 있어요.'} · 개인 정보 입력 금지<br>알레르기 유발 재료는 식당에 직접 확인해 주세요.</small>`),
    card(`${photo}<span class="tag">${dish.category} · ${dish.style}</span><h1>${esc(dish.name)}</h1><p>${reason}</p>
    <div class="row">${btn('again','↻ 다시 추천')}${btn('search','맛집 찾아보기','primary')}</div>`)))
  const thread=$('.thread')
  thread.scrollTop=thread.scrollHeight
}
const sortNames={accuracy:'추천순',distance:'가까운 순',time:'이동 시간순',rating:'자체 평점순',count:'평가 많은 순',verified:'판매 확인 우선'}
let analysis='', filters={radius:2000,sort:'accuracy',mode:'none',minutes:30}
let locationLabel='', candidates=[], routeNote='', sortedByTime=false
const reviewName=value=>value.replace(/^kakao:[0-9]+\|/,'')
const distance=m=>m<1000?m+'m':(m/1000).toFixed(2).replace(/\.?0+$/,'')+'km'
const routeLabel=()=>filters.mode==='walk'?'도보':'대중교통'
function select(key,label,values){
  return `<label class="bar">${label}<select name="${key}">${values.map(([v,title])=>`<option value="${v}" ${filters[key]===v?'selected':''}>${title}</option>`).join('')}</select></label>`
}
function search(){
  candidates=[]
  mapState=null
  places=[]
  place=null
  show(single(`${back('chat')}<h1>${esc(dish.name)} 맛집 찾기</h1>
    <form id="filters" class="place-form">
    <label for="origin">어디에서 출발하세요?</label>
    <div class="row"><input id="origin" name="origin" placeholder="현재 위치" value="${esc(origin)}" maxlength="50">${btn('locate','◎ 현재 위치')}</div>
    ${member?.station?btn('stationSaved','저장한 출발역 · '+esc(member.station),'link'):''}
    <small>비워 두면 검색할 때 위치 권한을 요청합니다. 역이나 장소를 직접 입력해도 됩니다. 검색 시 출발지 또는 좌표와 메뉴를 카카오맵에 보냅니다. ${localOnly?'로컬 AI만 사용합니다.':'메뉴·상호·업종은 Gemini에 전송될 수 있습니다.'}</small>
    ${select('radius','검색 반경',[500,1000,2000,3000,5000,10000].map(n=>[n,distance(n)]))}
    ${select('sort','정렬 기준',Object.entries(sortNames))}
    ${select('mode','이동 시간 필터',[['none','사용 안 함'],['walk','도보'],['transit','대중교통']])}
    <div id="time-options">${select('minutes','최대 이동 시간',[10,20,30,45].map(n=>[n,n+'분']))}
    <small>검색 상위 5곳의 경로를 확인하고 선택한 정렬 기준을 적용해요.</small></div>
    <button class="primary">주변 음식점 검색</button></form>
    <div id="other-maps"></div>`))
  const form=$('#filters')
  const update=()=>{
    const off=form.elements.mode.value==='none'
    $('#time-options').hidden=off
    if(off&&form.elements.sort.value==='time')form.elements.sort.value='accuracy'
  }
  form.elements.sort.onchange=()=>{
    if(form.elements.sort.value==='time'&&form.elements.mode.value==='none')form.elements.mode.value='walk'
    update()
  }
  form.elements.mode.onchange=update
  update()
  const input=$('#origin')
  input.oninput=()=>{delete input.dataset.x;delete input.dataset.y;$('#other-maps').innerHTML=external(input.value.trim())}
  input.oninput()
}
function external(label){
  const query=encodeURIComponent([label,dish.name,'맛집'].filter(Boolean).join(' '))
  return `<small>다른 지도에서 직접 검색</small><div class="row"><a target="_blank" rel="noopener noreferrer" href="https://map.naver.com/p/search/${query}">네이버 지도 ↗</a><a target="_blank" rel="noopener noreferrer" href="https://www.google.com/maps/search/?api=1&query=${query}">Google 지도 ↗</a></div>`
}
async function locate(){
  const input=$('#origin'),button=$('[data-go=locate]')
  if(!navigator.geolocation)throw Error('위치를 사용할 수 없어요. 출발지를 입력해 주세요.')
  if(button.disabled)return
  button.disabled=true
  button.textContent='위치 확인 중…'
  const previous=input.value
  try{
    const {coords}=await new Promise((ok,fail)=>navigator.geolocation.getCurrentPosition(ok,fail,{timeout:8000,maximumAge:60000}))
    button.disabled=false
    if(!input.isConnected||input.value!==previous)return
    input.value='현재 위치'
    input.dataset.x=coords.longitude.toFixed(4)
    input.dataset.y=coords.latitude.toFixed(4)
    $('#other-maps').innerHTML=external('')
    return {x:Number(input.dataset.x),y:Number(input.dataset.y)}
  }catch{
    if(input.isConnected)error(Error('위치 권한을 확인하거나 역 이름을 입력해 주세요.'))
  }finally{button.disabled=false;button.textContent='◎ 현재 위치'}
}
async function findPlaces(point,label){
  show(single(`${back('search')}<div class="thinking" role="status">${esc(dish.name)} 음식점을 찾고 있어요…</div>`))
  const ticket=revision
  try{
    const body={...filters,include_map:true,local_only:localOnly,dish:dish.name,...(point?{point}:{origin})}
    const result=await query('places',body)
    if(ticket!==revision)return
    if(result.origins){
      candidates=result.origins
      return show(single(`${back('search')}<h1>출발지를 선택하세요</h1>${candidates.map((item,i)=>`<button class="station" data-go="station:${i}">${esc(item.name)}<br><small>${esc(item.address)}</small></button>`).join('')}`))
    }
    candidates=[]
    locationLabel=result.origin||label||origin
    routeNote=result.note||''
    sortedByTime=Boolean(result.sorted_by_time)
    analysis=result.analysis||''
    places=result.places
    mapState=result.origin_point&&places.length&&places.every(p=>p.point)?{origin:result.origin_point,index:0}:null
    list()
  }catch(e){
    if(ticket!==revision)return
    show(single(`${back('search')}<h1>검색을 완료하지 못했어요</h1><p>${esc(e.message)}</p>${external(origin)}`))
  }
}
const timeText=p=>p.minutes==null?'':` · ${routeLabel()} 약 ${p.minutes}분`
function fit(p){
  if(p.score==null)return ''
  const reviews=p.count?'★ '+p.rating+' · 회원 '+p.count+'명 평가':'자체 리뷰 없음'
  return `<div class="match"><strong>추천 적합도 ${p.score}점</strong><span class="${p.confirmed?'confirmed':''}">${esc(p.availability)}</span></div>
    <small>${esc(p.reason)} · ${reviews}${p.helpful+p.unhelpful>=2?'<br>최근 90일 · 추천에 만족 '+p.helpful+'명 / 불만족 '+p.unhelpful+'명':''}${p.yes||p.no?'<br>최근 90일 회원 응답 · 판매 '+p.yes+'명 / 미판매 '+p.no+'명':''}</small>`
}
function selectPin(i){
  mapState.index=i
  const p=places[i]
  $('.map-summary').innerHTML=`<strong>${i+1}. ${esc(p.name)} · ${distance(p.meters)}</strong>
    <small>${esc(p.address)}</small><div class="bar">${btn('showRow:'+i,'목록에서 보기')}${btn('place:'+i,'상세 보기 →','on')}</div>`
  document.querySelectorAll('.restaurant').forEach((r,j)=>r.classList.toggle('mapped',i===j))
  activeMap?.highlight(i)
}
function list(){
  const header=`<div class="bar">${back('search')}<span class="tag">카카오맵 · ${places.length}곳</span></div>
    <h1>${esc(dish.name)} 맛집</h1>
    <p>${esc(locationLabel)} 기준 반경 ${distance(filters.radius)} · ${filters.sort==='time'&&!sortedByTime?'가까운 순':sortNames[filters.sort]}</p>
    <small>적합도는 메뉴 연관성과 거리 등을 반영한 100점 기준 점수입니다. 판매 여부는 방문 전 확인하세요.${analysis?' · '+(analysis==='gemini'?'Gemini':'Ollama')+' 분석 반영':''}</small>
    ${routeNote?'<small>'+esc(routeNote)+'</small>':''}
    ${places.length?`<div class="result-tools"><input type="search" id="within" placeholder="결과에서 상호·주소 검색" aria-label="현재 결과에서 상호나 주소 검색"><label><input type="checkbox" id="only-confirmed"> 판매 확인만</label><small role="status" id="visible-count"></small></div>`:''}
    `
  const rows=`${places.map((p,i)=>`<article class="restaurant"><div class="bar"><h2>${mapState?(i+1)+". ":""}${esc(p.name)}</h2><strong>직선 ${distance(p.meters)}${timeText(p)}</strong></div>
    ${fit(p)}<p>${esc(p.address)}</p><div class="bar"><small>${esc(p.category)}</small>${mapState?btn('pin:'+i,'지도에서 보기'):''}${btn('place:'+i,'상세 보기 →')}</div></article>`).join('')||'<p>조건에 맞는 음식점이 없어요. 반경을 넓히거나 이동 시간 필터를 꺼 보세요.</p>'}
    ${btn('search','검색 조건 변경') }${external(origin)}`
  if(!mapState){
    show(single(header+rows))
    return bindResultFilters()
  }
  const panel=`<aside class="place-map" aria-label="맛집 지도">
    <div class="bar"><strong>주변 맛집</strong><small>🔵 출발지 · 주황색은 선택한 매장</small></div>
    <div class="map-frame"><img alt="카카오맵 주변 지도"><div class="pins"></div></div>
    <div role="status"></div><button class="retry-map" hidden>다시 시도</button>
    <div class="map-controls"><button class="map-all">전체 보기</button><button class="map-close">매장 중심</button><button class="zoom-out" aria-label="지도 축소">−</button><button class="zoom-in" aria-label="지도 확대">＋</button></div>
    <div class="map-summary" aria-live="polite"></div></aside>`
  show(card(header+'<div class="map-layout">'+panel+'<div class="place-rows">'+rows+'</div></div>'))
  activeMap=mountMap($('.place-map'),places,mapState,selectPin)
  selectPin(mapState.index)
  bindResultFilters()
}
function bindResultFilters(){
  const field=$('#within'),confirmed=$('#only-confirmed')
  if(!field)return
  const compact=v=>v.toLowerCase().replace(/\s+/g,'')
  const update=()=>{
    const term=compact(field.value)
    const visible=new Set()
    document.querySelectorAll('.restaurant').forEach((row,i)=>{
      const p=places[i]
      row.hidden=(confirmed.checked&&!p.confirmed)||!compact([p.name,p.address,p.category].join(' ')).includes(term)
      if(!row.hidden)visible.add(i)
    })
    $('#visible-count').textContent=visible.size?`전체 ${places.length}곳 중 ${visible.size}곳 표시`:'일치하는 매장이 없어요. 검색어나 판매 확인 필터를 바꿔 보세요.'
    if(!activeMap)return
    $('.place-map').hidden=!visible.size
    activeMap.filter(visible)
    if(visible.size&&!visible.has(mapState.index))selectPin(visible.values().next().value)
    mapState.filter={term:field.value,confirmed:confirmed.checked}
  }
  field.value=mapState?.filter?.term||''
  confirmed.checked=Boolean(mapState?.filter?.confirmed)
  field.oninput=confirmed.onchange=update
  update()
}
function detail(){
  show(single(`${back('list')}<span class="tag">카카오맵 · ${esc(place.category)}</span>
    <h1>${esc(place.name)}</h1>${fit(place)}<p>${esc(place.address)}</p>
    <p>${esc(locationLabel)}에서 직선 ${distance(place.meters)}${timeText(place)}</p>
    ${mapState?btn('mapReturn','지도에서 보기'):''}
    ${place.phone?`<a href="tel:${esc(place.phone)}">${esc(place.phone)} 전화하기</a>`:''}
    <a href="https://place.map.kakao.com/${encodeURIComponent(place.id)}" target="_blank" rel="noopener noreferrer">카카오맵에서 매장 확인 ↗</a>
    <small>메뉴 판매 여부와 영업시간은 방문 전 매장에 확인하세요.</small>
    ${btn('public','서비스 공개 리뷰 보기')}${btn('write','리뷰 작성','primary')}`))
}

let member, isAdmin=false, publicRows=[], ready
const emailInput='<label>이메일<input type="email" name="email" autocomplete="email" placeholder="name@example.com" required maxlength="254"></label>'
const newPasswords='<label>비밀번호<input type="password" name="password" autocomplete="new-password" minlength="8" maxlength="72" placeholder="8자 이상" required></label><label>비밀번호 확인<input type="password" name="repeat" autocomplete="new-password" required></label>'
const nicknameInput=(name='')=>`<label>닉네임<div class="row"><input name="nickname" value="${esc(name)}" minlength="2" maxlength="16" pattern="[가-힣a-zA-Z0-9_]{2,16}" placeholder="한글, 영문, 숫자, _" required>${btn('check','중복 확인')}</div></label><small id="name-status" aria-live="polite">2~16자 · 공개 리뷰에 표시됩니다.</small>`
const submit=label=>`<button type="submit" class="primary">${label}</button>`
function authPage(mode='login'){
  const socialBtn=(id,label,enabled)=>`<button type="button" data-go="social:${id}" class="${id}" ${enabled?'':'disabled'}>${label}${enabled?'로 계속하기':' · 연결 준비 중'}</button>`
  const login=`<h1>로그인</h1><p>${next==='write'?'리뷰를 쓰려면 먼저 로그인해 주세요.':'내 취향과 한 끼의 기록을 한곳에서 만나세요.'}</p>
  <form id="login" class="auth">${emailInput}
  <label>비밀번호<input type="password" name="password" autocomplete="current-password" required></label>
  <div class="bar"><label class="check"><input type="checkbox" name="keep"> 자동 로그인</label>${btn('forgot','비밀번호 찾기','link')}</div>
  ${submit('로그인')}
  <div class="row">${btn('signup','회원가입','link')}${btn('resend','인증 메일 재전송','link')}</div>
  <div class="divider">간편 로그인</div>
  ${auth.providers.google?'<small>기존 이메일과 다른 Google 계정으로 계속하면 새 회원이 될 수 있어요. 기존 리뷰와 권한을 유지하려면 이메일 로그인 후 내 정보 → Google 계정 연결 관리에서 연결하세요.</small>':''}
  ${socialBtn('google','Google 계정',auth.providers.google)}
  ${auth.providers['custom:naver']?'<small>기존 회원은 먼저 기존 방식으로 로그인한 후 내 정보 → 네이버 계정 연결 관리에서 연결하세요.</small>':''}
  ${socialBtn('naver','네이버 계정',auth.providers['custom:naver'])}
  </form>${btn(next==='write'?'detail':'home','비회원으로 돌아가기','link')}`
  if(mode==='login') return show(single(login),'me')
  if(mode==='signup') return show(single(`${back('me')}<h1>회원가입</h1>
  <form class="auth" id="signup">${emailInput}${nicknameInput()}${newPasswords}
  <small>이메일 인증 후 선택 정보와 프로필 사진을 등록할 수 있어요.</small>${submit('인증 링크 받기')}</form>`),'me')
  if(mode==='password') return show(single(`<h1>새 비밀번호 설정</h1><form id="password" class="auth">${newPasswords}${submit('비밀번호 변경')}</form>${back('me')}`),'me')
  show(single(`${back('me')}<h1>${mode==='forgot'?'비밀번호 찾기':'인증 메일 재전송'}</h1>
    <form id="${mode}" class="auth">${emailInput}${submit('메일 요청')}</form>`),'me')
}
function mailSent(reset){
  show(single(`<span class="tag">이메일 확인</span><h1>받은편지함을 확인해 주세요</h1>
  <p>${reset?'등록된 주소라면 비밀번호 재설정 링크가 전송됩니다.':'인증이 필요한 주소라면 가입 확인 메일이 발송됩니다. 이미 가입했다면 로그인하세요.'}</p>
  <small>같은 브라우저에서 링크를 열어 주세요. 메일이 보이지 않으면 스팸함도 확인해 주세요.</small>
  ${btn('me','로그인으로','primary')}${btn(reset?'forgot':'resend','다시 요청','link')}`),'me')
}
async function account(write=false){
  next=write?'write':'me'
  await ready
  if(!auth.initialized())throw Error('서버 설정을 확인한 뒤 새로고침해 주세요.')
  if(!auth.signedIn()) return authPage()
  const id=auth.current().id
  const [record,mine,role]=await Promise.all([
    auth.profile(), write?null:auth.reviews(), write?false:auth.admin()
  ])
  if(id!==auth.current()?.id)return
  member=record
  if(member===undefined) return show(single(`<h1>로그인 완료</h1><p>회원 DB 설정을 확인하세요.</p>${btn('logout','로그아웃')}`),'me')
  if(!member){
    const nickname=(auth.current().google||auth.current().naver)?'':auth.current().user_metadata?.nickname
    if(typeof nickname==='string' && /^[가-힣a-zA-Z0-9_]{2,16}$/.test(nickname)){
      try{
        await auth.saveProfile({nickname},false)
        member=await auth.profile()
      }catch{member=await auth.profile()}
    }
    return editProfile(true)
  }
  if(write)return editor()
  rows=mine
  isAdmin=role
  show(single(`<div class="bar"><span class="tag">${role?'관리자':'일반 회원'}</span><div class="row">${btn('logout','로그아웃','link')}${btn('signoutAll','전체 로그아웃','link')}</div></div>
    ${role?'<a class="on" href="/admin">관리자 페이지 열기 →</a>':''}
    <div class="identity">${member.avatar?`<img src="${esc(member.avatar)}" alt="프로필 사진">`:''}<div><h1>${esc(member.nickname)} 님</h1><small>${esc(auth.current().email||'소셜 로그인')}</small></div></div>
    <div class="row">${btn('profile','내 정보 수정')}${auth.current().email?btn('password','비밀번호 변경'):''}</div>
    ${auth.providers.google?btn('googleSettings','Google 계정 연결 관리'):''}
    ${auth.providers['custom:naver']?btn('naverSettings','네이버 계정 연결 관리'):''}
    <h2>내 리뷰 · ${rows.length}</h2>
    ${rows.map((r,i)=>`<article><h2>${esc(reviewName(r.place))}</h2><em>${'★'.repeat(r.rating)} · ${r.published?'공개':'비공개'}</em><p>${esc(r.body)}</p><div class="row">${btn('edit:'+i,'수정')}${btn('delete:'+i,'삭제')}</div></article>`).join('')||'<p>작성한 리뷰가 없어요.</p>'}
    ${btn('leave','회원탈퇴','link danger')}`),'me')
}
async function socialSettings(id){
  const ticket=revision
  const {label}=identities[id]
  const {connected,can_unlink}=await auth.socialStatus(id)
  if(ticket!==revision)return
  show(single(`${back('me')}<h1>${label} 계정</h1>
    <small>현재 회원 · ${esc(member.nickname)} · ${esc(auth.current().email||'이메일 없음')}</small>
    <p>${connected?label+' 계정이 연결되어 있어요.':'현재 회원 정보와 리뷰를 유지하면서 '+label+' 계정으로 로그인할 수 있어요.'}</p>
    ${!connected?btn('connect:'+id,label+' 계정 연결','on'):can_unlink?btn('disconnect:'+id,label+' 연결 해제','danger'):'<small>현재 회원에 인증된 이메일 로그인 수단이 없어 연결을 해제할 수 없습니다.</small>'}
    <small>계정 연결과 해제는 로그인 후 10분 이내에 가능합니다.</small>`),'me')
}
async function editProfile(first=false){
  const p=member||{}
  let imported=''
  if(first&&auth.current().google){
    const ticket=revision
    show(single('<p role="status">Google 프로필을 확인하고 있어요…</p>'),'me')
    try{
      const file=await auth.googlePhoto()
      if(file)imported=await photo(file)
    }catch{}
    if(revision!==ticket+1)return
  }
  const field=(key,title,max=100)=>`<label>${title}<input name="${key}" maxlength="${max}" value="${esc(p[key]||'')}"></label>`
  show(single(`<h1>${first?'프로필 완성하기':'내 정보 수정'}</h1>
    <form class="auth" id="profile">${nicknameInput(p.nickname||((auth.current().google||auth.current().naver)?'':auth.current().user_metadata?.nickname)||'')}
    ${first&&auth.current().naver?'<small>네이버로 처음 로그인했습니다. 닉네임을 직접 입력하세요. 기존 회원이라면 저장 전에 계정을 확인하세요.</small>':''}
    ${first&&auth.current().google?'<small>이 Google 계정의 첫 프로필입니다. 기존 회원에 연결하려던 경우에는 저장 전 로그인한 계정을 확인해 주세요.</small>':''}
    <small>아래 항목은 모두 선택 사항입니다.</small>
    <label>프로필 사진<input type="file" name="photo" accept="image/jpeg,image/png,image/webp"></label>
    ${imported?`<div class="identity"><img id="google-photo" src="${imported}" alt="Google 프로필 사진"><small>저장하면 이 사진을 사용합니다. 직접 선택한 사진이 우선합니다.</small></div>`:''}
    ${(p.avatar||imported)?'<label class="check"><input name="clear" type="checkbox"> 프로필 사진 사용 안 함</label>':''}
    ${field('likes','좋아하는 음식')}${field('dislikes','싫어하는 음식')}${field('station','자주 이용하는 출발역',50)}
    ${submit('저장하기')}</form>${member?back('me'):btn('logout','로그아웃','link')}`),'me')
}
async function photo(file){
  if(!file.size) return ''
  if(file.size>5*1024*1024 || !['image/jpeg','image/png','image/webp'].includes(file.type)) throw Error('5MB 이하의 JPG, PNG, WebP 사진을 선택하세요.')
  const img=await createImageBitmap(file)
  const c=document.createElement('canvas')
  c.width=c.height=192
  const side=Math.min(img.width,img.height)
  c.getContext('2d').drawImage(img,(img.width-side)/2,(img.height-side)/2,side,side,0,0,192,192)
  img.close()
  return c.toDataURL('image/jpeg',0.8)
}
async function seeReviews(){
  await ready
  if(!auth.initialized())throw Error('회원 설정을 확인하세요.')
  const [published,adminAccess]=await Promise.all([auth.published(place.review_key),auth.signedIn()&&auth.admin()])
  publicRows=published
  isAdmin=adminAccess
  show(single(`${back('detail')}<h1>${esc(place.name)} 리뷰</h1><small>최근 공개 리뷰 최대 50개</small>
  ${publicRows.map((r,i)=>`<article><strong>${esc(r.nickname)}</strong><em>${'★'.repeat(r.rating)}</em><p>${esc(r.body)}</p>${isAdmin?'<a href="/admin/reviews">리뷰 관리 →</a>':auth.signedIn()?btn('report:'+i,'신고'):''}</article>`).join('')||'<p>첫 리뷰를 남겨 보세요.</p>'}${btn('write','리뷰 작성','primary')}`))
}
function clearAccount(){
  draft=''
  if($('#wish'))$('#wish').value=''
  resetChat()
  locationLabel='';routeNote=''
  member=null;rows=[];editing=null;isAdmin=false;publicRows=[];origin='';next='me'
  home()
}
async function handleAccountForm(form,data){
  if(data.email)data.email=data.email.trim()
  if(data.repeat!==undefined && data.password!==data.repeat)throw Error('비밀번호가 일치하지 않습니다.')
  if(data.repeat!==undefined && new TextEncoder().encode(data.password).length>72)throw Error('비밀번호는 UTF-8 기준 72바이트 이내로 입력하세요.')
  switch(form.id){
    case 'login':
      await auth.login(data)
      resetChat()
      return account(next==='write')
    case 'signup':
      await auth.register(data)
      return mailSent(false)
    case 'resend':case 'forgot':
      await auth.sendMail(data.email,form.id==='forgot')
      return mailSent(form.id==='forgot')
    case 'password':
      await auth.changePassword(data.password)
      clearAccount()
      authPage()
      return error(new Error('비밀번호를 변경했습니다. 다시 로그인하세요.'))
    case 'profile':{
      const {nickname,likes,dislikes,station}=data
      const avatar=await photo(data.photo)||(data.clear?'':member?.avatar||$('#google-photo')?.src||'')
      await auth.saveProfile({nickname,likes,dislikes,station,avatar},Boolean(member))
      origin=''
      return account(next==='write')
    }
    case 'leave':
      if(data.confirmation!=='탈퇴')throw Error('탈퇴 두 글자를 입력하세요.')
      return auth.removeSelf()
  }
}
function feedbackForm(r){
  const menu=r?r.suggested_menu:dish?.name
  if(!menu)return ''
  const field=(key,label,yes,no)=>`<label class="bar">${label}<select name="${key}"><option value="">모름 / 미응답</option><option value="yes" ${r?.[key]===true?'selected':''}>${yes}</option><option value="no" ${r?.[key]===false?'selected':''}>${no}</option></select></label>`
  return `<label>실제 주문 메뉴 (선택)<input name="ordered_menu" maxlength="60" value="${esc(r?.ordered_menu||'')}" placeholder="주문한 음식 이름"></label>
    ${field('menu_available',esc(menu)+' 판매 여부','판매함','판매 안 함')}
    ${field('recommendation_helpful','추천이 도움이 됐나요?','도움이 됨','도움이 안 됨')}
    <small>공개 리뷰의 응답만 추천 통계에 반영됩니다. 실제 주문 메뉴는 내 리뷰에 저장됩니다.</small>`
}
function editor(r){
  editing=r
  show(single(`${back(r?'me':'detail')}<h1>리뷰 ${r?'수정':'작성'}</h1><h2>${esc(r?reviewName(r.place):place.name)}</h2>
    <form id="review" style="display:grid;gap:14px"><select name="rating" aria-label="별점">${[5,4,3,2,1].map(n=>`<option value="${n}" ${r?.rating===n?'selected':''}>${'★'.repeat(n)}</option>`).join('')}</select>
    ${feedbackForm(r)}<textarea name="body" maxlength="500" rows="5" required placeholder="어떤 한 끼였나요?">${esc(r?.body||'')}</textarea><label class="check"><input type="checkbox" name="published" ${r?.published?'checked':''}> 닉네임과 리뷰를 전체 공개</label><button class="primary">리뷰 저장</button></form>`),'me')
}
function error(e){
  const alert=$('[role=alert]')
  alert.textContent=e.message
  alert.hidden=false
  clearTimeout(timer)
  timer=setTimeout(()=>alert.hidden=true,4500)
}
const actions={
  home,search,list,detail,locate,
  stationSaved:()=>{const input=$('#origin');input.value=member.station;input.oninput()},
  station:i=>findPlaces(candidates[i].point,candidates[i].name),me:()=>account(),write:()=>account(true),
  style:v=>{choice.style=v;dish=null;choice.message='';choice.turn=0;home()},
  category:v=>{choice.category=choice.category===v?'전체':v;dish=null;choice.message='';choice.turn=0;home()},
  refine:i=>{choice.message=followups[i];return suggest('ask')},
  start:()=>suggest(),reset:()=>{resetChat();draft='';home()},
  chat:()=>dish&&!$('#wish')?chat():suggest(),again:()=>{choice.turn++;return suggest('again')},
  dish:i=>{dish=dishes[i];chat()},place:i=>{if(mapState)mapState.index=Number(i);place=places[i];detail()},
  pin:i=>{selectPin(Number(i));$('.place-map').scrollIntoView({block:'nearest'})},
  showRow:i=>document.querySelectorAll('.restaurant')[i].scrollIntoView({block:'center'}),
  mapReturn:()=>{list();$('.place-map').scrollIntoView({block:'nearest'})},
  googleSettings:()=>socialSettings('google'),
  naverSettings:()=>socialSettings('naver'),
  connect:id=>auth.connectSocial(id),
  disconnect:async id=>{
    if(confirm(identities[id].label+' 연결을 해제할까요? 다음 로그인에는 이메일 인증 수단이 필요합니다.')){
      await auth.disconnectSocial(id)
      await socialSettings(id)
    }
  },
  signoutAll:async()=>{if(confirm('모든 기기에서 로그아웃할까요?')){await auth.logout(true);clearAccount()}},
  logout:async()=>{await auth.logout();clearAccount()},
  signup:()=>authPage('signup'),forgot:()=>authPage('forgot'),resend:()=>authPage('resend'),
  password:()=>authPage('password'),profile:()=>editProfile(),public:seeReviews,
  report:async i=>{
    const r=publicRows[i]
    show(single(`${back('public')}<h1>리뷰 신고</h1><p>${esc(r.body)}</p>
      <form id="report" class="report"><label>사유 <select name="reason"><option>광고</option><option>욕설</option><option>허위 정보</option><option>기타</option></select></label>
      <input type="hidden" name="id" value="${esc(r.review_id)}"><button class="primary">신고 접수</button></form>`))
  },
  social:id=>{
    if(id==='naver'&&!confirm('처음 네이버로 로그인하면 별도 회원이 생성될 수 있어요. 기존 회원은 취소한 뒤 원래 방식으로 로그인해 내 정보에서 연결하세요. 네이버 로그인을 계속할까요?'))return
    return auth.social(identities[id].key,$('[name=keep]').checked)
  },
  check:async()=>{
    const field=$('[name=nickname]')
    if(!field.reportValidity())return
    const value=field.value, free=member?.nickname?.toLowerCase()===value.toLowerCase() || await auth.available(value)
    if(field.isConnected && value===field.value)$('#name-status').textContent=free===null?'DB 설정을 확인하세요.':free?'사용 가능한 닉네임입니다.':'이미 사용 중인 닉네임입니다.'
  },
  leave:()=>show(single(`${back('me')}<h1>회원탈퇴</h1>
    <p>계정, 프로필, 공개·비공개 리뷰가 즉시 삭제되며 복구할 수 없습니다. 로그인 후 10분 안에만 가능합니다.</p>
    <form id="leave" class="auth"><label>확인하려면 ‘탈퇴’를 입력하세요.<input name="confirmation" autocomplete="off" required pattern="탈퇴"></label>
    <button type="submit" class="danger">계정 영구 삭제</button></form>`),'me'),
  edit:i=>editor(rows[i]),
  delete:async i=>{if(confirm('리뷰를 삭제할까요?')){await auth.reviews('DELETE',undefined,rows[i].id);await account()}}
}
document.onclick=async e=>{
  const action=e.target.closest('[data-go]')?.dataset.go
  if(!action)return
  if($('#local'))localOnly=$('#local').checked
  $('[role=alert]').hidden=true
  const [name,arg]=action.split(':')
  if(name==='me' && !auth.signedIn() && next==='write' && e.target.closest('main'))return authPage()
  try{await actions[name](arg)}catch(e){error(e)}
}
document.addEventListener('keydown',e=>{
  if(e.target.id==='wish'&&e.key==='Enter'&&!e.isComposing){
    e.preventDefault()
    $('[data-go=start]')?.click()
  }
})
document.onsubmit=async e=>{
  e.preventDefault()
  $('[role=alert]').hidden=true
  const form=e.target,data=Object.fromEntries(new FormData(form))
  const submitter=e.submitter||form.querySelector('button:not([type=button])')
  submitter.disabled=true
  try{
    if(form.id==='report'){
      await auth.report(data.id,data.reason)
      await seeReviews()
      error(new Error('신고를 접수했습니다.'))
    }
    if(form.id==='ask'){choice.message=data.message.trim();choice.turn=0;await suggest('ask')}
    if(form.id==='filters'){
      const {x,y}=form.elements.origin.dataset
      let point=x&&y?{x:Number(x),y:Number(y)}:null
      origin=point?'':data.origin.trim()
      if(!point&&!origin){
        point=await locate()
        if(!point||!form.isConnected)return
      }
      filters={radius:Number(data.radius),sort:data.sort,mode:data.mode,minutes:Number(data.minutes)}
      await findPlaces(point,point?'현재 위치':origin)
    }
    if(form.classList.contains('auth')) await handleAccountForm(form,data)
    if(form.id==='review'){
      data.body=data.body.trim()
      if(!data.body)throw Error('리뷰 내용을 입력하세요.')
      data.rating=Number(data.rating)
      data.published=Boolean(data.published)
      if(!editing){data.place=place.review_key;data.suggested_menu=dish.name}
      if('ordered_menu' in data){
        data.ordered_menu=data.ordered_menu.trim()||null
        for(const k of ['menu_available','recommendation_helpful'])data[k]=data[k]?data[k]==='yes':null
      }
      await auth.reviews(editing?'PATCH':'POST',data,editing?.id)
      await account()
    }
  }catch(e){error(e)}finally{submitter.disabled=false}
}
document.oninput=e=>{
  if(e.target.name==='nickname')$('#name-status').textContent='2~16자 · 공개 리뷰에 표시됩니다.'
}
window.addEventListener('pageshow',e=>{if(e.persisted)location.reload()})
home()
ready=auth.setup(clearAccount)
try{
  const {callback,recovery}=await ready
  if(new URLSearchParams(location.search).get('login')==='admin'){
    history.replaceState(null,'','/')
    await account()
  }else if(recovery) authPage('password')
  else if(callback && auth.signedIn()) await account()
  else if(auth.signedIn()){
    $('nav [data-go=me]').textContent='내 정보'
    member=await auth.profile()
    if(member===null)await account()
  }
}catch(e){
  error(e)
  ready=Promise.resolve()
}
