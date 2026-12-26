const $=s=>document.querySelector(s), view=$('#content'), modal=$('dialog')
const labels={summary:'운영 현황',users:'회원 관리',menus:'추천 메뉴',places:'예시 맛집',reviews:'공개 리뷰',system:'시스템',logs:'작업 기록',ranking:'음식점 추천'}
const icons=['M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z','M13 8a4 4 0 1 1-8 0a4 4 0 1 1 8 0M2 21q0-7 7-7t7 7M16 4q7 4 0 8M18 15q4 1 4 6','M2 18h20M4 15a8 8 0 0 1 16 0zM12 7V4','M12 22Q-3 9 7 4a9 9 0 0 1 10 0q10 5-5 18M15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0','M3 4h18v13H9l-6 4zM8 9h8M8 13h5','M2 12h5l3-8 4 16 3-8h5','M4 3h16v18H4zM8 8h8M8 12h8M8 16h4']
icons.push('M3 19h18M5 15V9m7 6V4m7 11v-4')
const roles={USER:'일반 회원',MANAGER:'운영자',ADMIN:'관리자',SUPER_ADMIN:'최고 관리자'}
const page=location.pathname.split('/')[2]||'summary', catalog=['menus','places'].includes(page)
const endpoint=catalog?'catalog/'+page:page, menu=page==='menus'
const esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const date=v=>v?new Date(v).toLocaleString('ko-KR',{timeZone:'Asia/Seoul',dateStyle:'medium',timeStyle:'short'}):'기록 없음'
const button=(action,label,css='')=>`<button type="button" data-act="${action}" class="${css}">${label}</button>`
const options=(list,val)=>list.map(x=>`<option ${x===val?'selected':''}>${x}</option>`).join('')
let me,rows,offset=0,search='',filter='',timer,pending=false
function notify(message){
  clearTimeout(timer)
  $('#notice').textContent=message
  timer=setTimeout(()=>$('#notice').textContent='',3200)
}
async function api(path,method='GET',body){
  const r=await fetch(path.startsWith('/')?path:'/api/admin/'+path,{method,headers:{'X-Meal-Request':'1','Content-Type':'application/json'},body:JSON.stringify(body),cache:'no-store'})
  if(r.status===401)location.replace('/?login=admin')
  const data=await r.json()
  if(!r.ok)throw Error(data.detail||'요청을 처리하지 못했습니다.')
  return data
}
function navigation(){
  $('#role').textContent=roles[me.role]
  $('nav').innerHTML=Object.entries(labels).map(([key,label],i)=>{
    if(me.role==='MANAGER'&&['users','logs','system','ranking'].includes(key))return ''
    return `<a href="/admin${i?'/'+key:''}" ${key===page?'aria-current="page"':''}><svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linejoin="round" stroke-linecap="round" stroke-width="1.7"><path d="${icons[i]}"/></svg>${label}</a>`
  }).join('')
  $('nav [aria-current]')?.scrollIntoView?.({block:'nearest',inline:'nearest'})
  $('h1').textContent=labels[page]
  document.title=labels[page]+' · MEALMATE'
}
function trend(days,system){
  const labels=system?{api:'API 요청',errors:'오류',kakao_keyword:'장소 검색',kakao_staticmap:'지도'}:{recommend:'메뉴 추천',search:'맛집 검색',chat_cache:'추천 캐시'}
  const select=$('#metric')
  select.innerHTML=Object.entries(labels).map(([key,name])=>`<option value="${key}">${name}</option>`).join('')
  select.onchange=()=>{
    const values=days.map(d=>Number(d[select.value])||0)
    const max=Math.max(1,...values)
    const delta=values.at(-1)-(values.at(-2)??0)
    $('#trend-total').textContent=`기간 합계 ${values.reduce((a,b)=>a+b,0).toLocaleString()}회 · 오늘 전일 대비 ${delta>0?'+':''}${delta}회`
    $('.chart').innerHTML=days.map((d,i)=>`<div>${values[i]}<i style="height:${145*values[i]/max}px"></i>${esc(d.day.slice(5).replace('-','/'))}</div>`).join('')
  }
  select.onchange()
}
function dashboard(data){
  const today=data.daily.at(-1), system=page==='system'
  const cards=system?[['Redis',data.redis?'정상':'오류','세션 저장소'],['Supabase',data.supabase?'정상':'오류','회원 및 리뷰'],['오늘 API 요청',today.api||0,'관리자 요청 제외'],['오늘 오류',today.errors||0,'HTTP 4xx · 5xx']]:
    [[data.users==null?'활성 메뉴':'전체 회원',data.users??data.menus,data.users==null?'추천에 사용 중':'오늘 가입 '+data.joined+'명'],['활성 세션',data.sessions,'만료 시간 기준 추정'],['오늘 추천',today.recommend||0,'맛집 검색 '+(today.search||0)+'회'],['공개 리뷰',data.reviews,'신고 접수 '+data.reports+'건']]
  view.innerHTML=`<div class="cards">${cards.map(([title,value,hint])=>`<div class="panel">${title}<b>${value.toLocaleString()}</b><span>${hint}</span></div>`).join('')}</div>
    <div class="split"><section class="panel"><div class="metric-heading"><h2>최근 7일 <time>한국 시간</time></h2><select id="metric" aria-label="통계 항목"></select></div>
    <p id="trend-total" class="muted" aria-live="polite"></p><div class="chart"></div></section>
    <section class="panel">${system?`<h2>추천 설정 및 예시 맛집 캐시</h2><p>현재 버전 ${data.revision}</p><p class="muted">실제 카카오맵 검색 결과는 저장하지 않습니다. 메뉴와 추천 설정의 보관 시간은 최대 1분, 예시 결과는 5분입니다. 초기화해도 로그인은 유지됩니다.</p><br>${button('clear','캐시 무효화')}`:
      '<h2>콘텐츠 관리</h2>'+[['reviews','신고된 리뷰',data.reports],['menus','활성 메뉴',data.menus],['places','예시 맛집',data.places]].map(([url,name,n])=>`<a href="/admin/${url}"><article>${name}<strong>${n}　→</strong></article></a>`).join('')}</section></div>`
  if(system)view.innerHTML+='<section class="panel" style="margin-top:20px"><h2>카카오맵 · 오늘 호출 시도</h2><p>장소 검색 '+(today.kakao_keyword||0)+'회 · 도보 '+(today.kakao_walk||0)+'회 · 대중교통 '+(today.kakao_transit||0)+'회 · 지도 '+(today.kakao_staticmap||0)+'회</p></section>'
  if(system&&data.ai){
    const a=data.ai
    view.innerHTML+=`<section class="panel" style="margin-top:20px"><h2>AI 추천 · 오늘 ${a.enabled?'':'(중지)'}</h2>
    <p>비회원 ${a.guest}회 · 회원 ${a.member}회 / 일</p>
    <article><b>Gemini · ${a.gemini?'키 설정됨':'사용 안 함'}</b><span>호출 ${today.gemini_calls||0} · 실패 ${today.gemini_errors||0} · ${today.gemini_tokens||0} 토큰</span></article>
    <article><b>Ollama · ${a.ollama?'모델 준비됨':'연결 대기'}</b><span>호출 ${today.ollama_calls||0} · 실패 ${today.ollama_errors||0}</span></article>
    <p>캐시 재사용 ${today.chat_cache||0}회 · 기본 추천 ${today.chat_rules||0}회</p></section>`
  }
  if(system)view.innerHTML+='<h2 style="margin-top:24px">최근 API 오류</h2><div class="panel">'+(data.failures.map(f=>`<article><b>${f.status} · ${esc(f.route)}</b><time>${date(f.stamp*1000)}</time></article>`).join('')||'기록된 오류가 없습니다.')+'</div>'
  trend(data.daily,system)
}
const status=r=>page==='users'?r.blocked?'정지':r.verified?'인증 완료':'미인증':catalog?r.active?'활성':'비활성':r.reports?'신고 접수':'일반'
function row(r){
  const id=rows.indexOf(r)
  if(page==='logs')return `<article><div><strong>${esc(r.action)}</strong><p>${esc(r.target)}</p><span class="muted">작업자 ${esc(r.actor)}</span></div><time>${date(r.stamp*1000)}</time></article>`
  const badge=`<small class="${r.reports||r.blocked?'bad':''}">${status(r)}</small>`
  if(page==='users')return `<article><div><strong>${esc(r.nickname||'미등록')}</strong> · ${roles[r.role]} <p class="muted">${esc(r.email)}</p></div>${badge}${button('user:'+id,'상세 보기')}</article>`
  if(catalog)return `<article><div>${r.image?'<img src="'+esc(r.image)+'" alt="">':''}<strong>${esc(r.name)}</strong><p class="muted">${menu?[r.category,r.style,...r.tags].join(' · '):'도보 '+r.walk+'분 · 네이버 '+r.naver+' · 구글 '+r.google}</p></div>${badge}${button('edit:'+id,'수정')}${button('remove:'+id,'삭제','danger')}</article>`
  return `<article><div><strong>${esc(r.place)} · ★ ${r.rating}</strong> ${badge}<p>${esc(r.body)}</p><time>${esc(r.nickname)} · ${date(r.created_at)}</time><p class="bad">${esc(r.reports)}</p></div><div class="row">${r.reports?button('resolve:'+id,'처리 완료'):''}${button('hide:'+id,'비공개')}${button('delete:'+id,'삭제','danger')}</div></article>`
}
function draw(){
  const words=search.trim().toLowerCase().split(/\s+/)
  const list=rows.filter(r=>(!filter||status(r)===filter||roles[r.role]===filter||r.category===filter)&&
    words.every(word=>[r.nickname,r.email,r.id,r.name,r.place,r.body,r.target,r.action,r.actor,r.category,r.reports,roles[r.role],r.style,...(r.tags||[])].join(' ').toLowerCase().includes(word)))
  if(offset===Infinity)offset=Math.max(0,Math.floor((list.length-1)/10)*10)
  if(offset>=list.length)offset=0
  $('#list').innerHTML=(list.slice(offset,offset+10).map(row).join('')||'<p>표시할 항목이 없습니다.</p>')+`<footer><span role="status">전체 ${rows.length}건 중 ${list.length}건</span><div class="row">${offset>=20?button('first','처음'):''}${offset?button('prev','이전'):''}${1+offset/10} / ${Math.max(1,Math.ceil(list.length/10))}${offset+10<list.length?button('next','다음'):''}${offset+20<list.length?button('last','끝'):''}</div></footer>`
}
const categories=['한식','중식','일식','양식','아시안','분식']
async function load(){
  try{
    if(!me){
      const {uid,role}=document.body.dataset
      me=uid&&role?{id:uid,role}:await api('me')
      navigation()
    }
    const data=await api(endpoint)
    if(page==='ranking')return renderRanking(data)
    if(!Array.isArray(data))return dashboard(data)
    rows=data
    const choices=catalog?['활성','비활성',...menu?categories:[]]:page==='users'?[...Object.values(roles),'정지','인증 완료','미인증']:page==='reviews'?['신고 접수','일반']:[]
    view.innerHTML=`<section class="panel"><div class="row tools"><input type="search" placeholder="${page==='users'?'닉네임, 이메일, ID 검색':'검색어 입력'}" aria-label="검색" value="${esc(search)}">${choices.length?'<select aria-label="분류"><option value="">전체</option>'+options(choices,filter)+'</select>':''}${button('resetFilters','초기화')}${catalog?button('add',menu?'+ 메뉴 등록':'+ 맛집 등록','primary'):''}</div><div id="list"></div></section>`
    $('.tools input').oninput=e=>{search=e.target.value;offset=0;draw()}
    if(choices.length)$('.tools select').onchange=e=>{filter=e.target.value;offset=0;draw()}
    draw()
  }catch(e){view.textContent=e.message}
}
function openDialog(title,body){
  modal.innerHTML=`<div class="title"><h2 id="heading">${esc(title)}</h2>${button('close','닫기')}</div>${body}<p class="bad" role="alert"></p>`
  modal.showModal()
}
function user(r,id){
  const editable=me.id!==r.id&&r.role!=='SUPER_ADMIN'&&(me.role==='SUPER_ADMIN'||r.role==='USER')
  let html=`<p>${esc(r.email)} · ${roles[r.role]} · ${status(r)}</p><p class="muted">${esc(r.id)}</p><p>가입일　${date(r.created)}<br>최근 로그인　${date(r.last)}</p>`
  if(editable){
    html+='<div class="row">'+button('logout:'+id,'강제 로그아웃')+(r.role==='USER'?button((r.blocked?'restore':'suspend')+':'+id,r.blocked?'정지 해제':'30일 정지','danger'):'')+'</div>'
    if(me.role==='SUPER_ADMIN'&&r.verified&&!r.blocked)
      html+='<hr><div class="row"><select aria-label="권한" id="level">'+Object.entries(roles).slice(0,3).map(([k,v])=>`<option value="${k}" ${r.role===k?'selected':''}>${v}</option>`).join('')+'</select>'+button('level:'+id,'권한 변경','primary')+'</div>'
  }
  if(editable&&me.role==='SUPER_ADMIN'&&r.role==='ADMIN'&&r.verified&&!r.blocked)
    html+='<hr>'+button('transfer:'+id,'최고 관리자 위임','danger')
  openDialog(r.nickname||'회원 상세',html)
}
function transferDialog(r){
  openDialog('최고 관리자 위임',`
    <p><strong>${esc(r.nickname||'관리자')}</strong> · ${esc(r.email)}</p>
    <p class="muted">${esc(r.id)}</p>
    <p>위임하면 내 권한은 관리자로 바뀌고 두 계정 모두 모든 기기에서 로그아웃됩니다. 이후에는 새 최고 관리자만 권한을 다시 넘길 수 있습니다.</p>
    <p>최고 관리자로 로그인한 후 10분 이내에만 위임할 수 있습니다.</p>
    <form id="transfer-form">
      <label class="wide">위임받을 관리자 이메일 확인<input required name="email" type="email" autocomplete="off"></label>
      <label class="wide">확인을 위해 ‘위임’을 입력하세요<input required name="confirm" autocomplete="off" pattern="위임"></label>
      <button class="wide danger">최고 관리자 위임 확정</button>
    </form>`)
  const form=$('#transfer-form')
  modal.onclose=()=>{form.reset();modal.onclose=null}
  form.onsubmit=async e=>{
    e.preventDefault()
    if(pending)return
    const body=Object.fromEntries(new FormData(form))
    const error=$('dialog [role=alert]')
    if(body.email.trim().toLowerCase()!==r.email.toLowerCase()){
      error.textContent='대상 이메일이 일치하지 않습니다.'
      return
    }
    if(!confirm(r.email+' 계정에 최고 관리자 권한을 넘기고 로그아웃할까요?'))return
    pending=true
    form.querySelector('button').disabled=true
    error.textContent='권한 확인 중…'
    try{
      await api('users/'+r.id+'/transfer','POST',body)
      alert('위임이 완료됐습니다. 다시 로그인해 주세요.')
      location.replace('/?login=admin')
    }catch(err){
      error.textContent=err.message
      if(!modal.open)notify(err.message)
    }finally{
      pending=false
      form.querySelector('button').disabled=false
    }
  }
}
async function photo(file){
  if(file.size>5242880||!['image/png','image/webp','image/jpeg'].includes(file.type))throw Error('5MB 이하의 JPG, PNG, WebP를 선택하세요.')
  const img=await createImageBitmap(file),c=document.createElement('canvas')
  const scale=Math.min(1,480/Math.max(img.width,img.height))
  c.width=Math.max(1,img.width*scale);c.height=Math.max(1,img.height*scale)
  c.getContext('2d').drawImage(img,0,0,c.width,c.height);img.close()
  return c.toDataURL('image/jpeg',.72)
}
function edit(r={}){
  const fields={walk:'도보(분)',bus:'버스(분)',rail:'지하철(분)',naver:'네이버 평점',google:'구글 평점',naver_count:'네이버 리뷰 수',google_count:'구글 리뷰 수'}
  const check=(name,title,checked)=>`<label><input type="checkbox" name="${name}" value="${title}" ${checked?'checked':''}> ${title}</label>`
  const extra=menu?`<label>종류<select name="category">${options(categories,r.category)}</select></label><label>식사 스타일<select name="style">${options(['든든하게','가볍게'],r.style)}</select></label>
    <div class="wide row">${['국물','매콤','시원'].map(t=>check('tags',t,r.tags?.includes(t))).join('')}</div>
    <label class="wide">사진 (최대 5MB)<input type="file" name="image" accept="image/jpeg,image/png,image/webp"></label>${r.image?check('clear','사진 삭제',false):''}`:
    Object.entries(fields).map(([key,title],i)=>`<label>${title}<input name="${key}" type="number" required min="${i<3?1:0}" max="${i<3?300:i<5?5:10000000}" step="${i===3||i===4?.1:1}" value="${r[key]??''}"></label>`).join('')
  openDialog((menu?'메뉴':'맛집')+(r.id?' 수정':' 등록'),`<form><label class="wide">이름<input required name="name" maxlength="36" value="${esc(r.name)}"></label>${extra}${check('active','서비스에 표시',r.active??true)}<button class="primary wide">저장</button></form>`)
  $('dialog form').onsubmit=async e=>{
    e.preventDefault()
    const fd=new FormData(e.target)
    await run(async()=>{
      const payload={name:fd.get('name'),active:fd.has('active')}
      if(menu){
        const file=fd.get('image')
        Object.assign(payload,{category:fd.get('category'),style:fd.get('style'),tags:fd.getAll('tags'),image:file.size?await photo(file):fd.has('clear')?'':r.image||''})
        if(payload.image.length>200000)throw Error('압축 후 사진이 너무 큽니다. 작은 사진을 선택하세요.')
      }else for(const key in fields)payload[key]=Number(fd.get(key))
      await api(endpoint+(r.id?'?item_id='+r.id:''),'PUT',payload)
    })
  }
}
async function run(job){
  if(pending)return
  pending=true
  try{await job();modal.close();notify('처리했습니다.');await load()}
  catch(e){if(modal.open)$('dialog [role=alert]').textContent=e.message;else notify(e.message)}
  finally{pending=false}
}
document.addEventListener('click',e=>{
  const act=e.target.closest('[data-act]')?.dataset.act
  if(!act||pending)return
  const [key,id]=act.split(':'),r=rows?.[id]
  if(key==='close')return modal.close()
  if(['prev','next','first','last'].includes(key)){
    offset=({prev:offset-10,next:offset+10,first:0,last:Infinity})[key]
    draw()
    $('.tools').scrollIntoView?.({block:'start'})
    return
  }
  if(key==='resetFilters'){
    search=filter=''
    offset=0
    $('.tools input').value=''
    if($('.tools select'))$('.tools select').value=''
    return draw()
  }
  if(key==='transfer')return transferDialog(r)
  if(key==='user')return user(r,id)
  if(key==='edit'||key==='add')return edit(r)
  if(key==='clear'&&confirm('추천 설정 및 예시 맛집 캐시를 무효화할까요?'))return run(()=>api('cache/clear','POST'))
  if(!r)return
  if(key==='remove'&&confirm(r.name+' 항목을 영구 삭제할까요?'))return run(()=>api(endpoint+'/'+r.id,'DELETE'))
  const action=key==='level'?$('#level').value:key
  if(action===r.role)return
  const task={logout:'모든 기기에서 로그아웃',restore:'정지 해제',suspend:'30일 이용 정지',resolve:'신고 처리 완료',hide:'비공개 전환',delete:'리뷰 영구 삭제'}[action]||roles[action]+' 권한으로 변경'
  if(confirm((r.email||r.place)+' · '+task+' 작업을 진행할까요?'))
    run(()=>page==='users'?api('users/'+r.id,'POST',{action}):api('reviews/'+r.id+'/'+action,'POST'))
})
$('#logout').onclick=async()=>{try{await api('/api/auth/logout','POST');location.replace('/')}catch(e){notify(e.message)}}
$('#refresh').onclick=()=>location.reload()
window.addEventListener('pageshow',e=>{if(e.persisted)location.reload()})
load()

function renderRanking({settings,feedback}){
  const names={menu:'메뉴 관련성',category:'업종 일치',ai:'AI 분석',travel:'이동 편의',reviews:'자체 리뷰',taste:'회원 취향'}
  const fields={aliases:'추가 검색어 (최대 5개, 앞 2개 검색)',categories:'관련 업종 및 상호',exclude:'제외 키워드',verified:'판매 확인 장소 ID',blocked:'제외할 장소 ID'}
  const totals=feedback.reduce((sum,r)=>[sum[0]+r.good,sum[1]+r.bad,sum[2]+r.yes,sum[3]+r.no],[0,0,0,0])
  const [good,bad,yes,no]=totals
  const rules=settings.rules
  view.innerHTML=`<section class="panel"><h2>추천 피드백 · 최근 90일</h2>
    <p>도움이 됨 ${good+bad?Math.round(100*good/(good+bad))+'% ('+good+'/'+(good+bad)+')':'응답 없음'}　·　판매 ${yes}건　·　미판매 ${no}건</p>
    <small>공개 리뷰에서 매장·메뉴별로 회원의 최신 응답을 집계합니다.</small></section>
    <section class="panel"><h2>추천 점수 설정</h2><form id="rank-form">
    ${Object.entries(names).map(([k,n])=>`<label>${n}<input required type="number" name="${k}" min="${k==='menu'?1:0}" max="100" value="${settings.weights[k]}"></label>`).join('')}
    <div class="wide bar"><output></output> · 데이터가 없는 항목은 제외하고 환산합니다.</div>
    <label class="wide"><input type="checkbox" name="useAi" ${settings.use_ai?'checked':''}> AI 관련성 분석 사용</label>
    <h2 class="wide">메뉴별 검색 규칙</h2>
    <label class="wide">추천 메뉴<select name="dish">${Object.keys(rules).map(d=>`<option>${esc(d)}</option>`).join('')}</select></label>
    <p class="wide">쉼표로 구분하세요. 장소 ID는 카카오맵 매장 상세 주소 끝의 숫자입니다.</p>
    ${Object.entries(fields).map(([k,n])=>`<label class="wide">${n}<input name="${k}" autocomplete="off"></label>`).join('')}
    <button class="wide primary">추천 설정 저장</button></form></section>
    <section class="panel"><h2>판매 여부 검토</h2>${feedback.map((r,i)=>`<article><div><strong>${esc(r.name)} · ${esc(r.dish)}</strong><p>장소 ID ${esc(r.pid)} · 판매 ${r.yes} / 미판매 ${r.no} · 도움 ${r.good} / 비도움 ${r.bad}</p></div>${Object.hasOwn(rules,r.dish)?`<button data-rule="${i}">규칙 보기</button>`:''}</article>`).join('')||'<p>아직 공개 리뷰 응답이 없습니다.</p>'}</section>`
  const form=$('#rank-form'),el=form.elements
  let selected=el.dish.value
  function display(){
    selected=el.dish.value
    for(const k in fields)el[k].value=rules[selected][k].join(', ')
  }
  function change(){
    for(const k in fields)rules[selected][k]=[...new Set(el[k].value.split(',').map(x=>x.trim()).filter(Boolean))]
    display()
  }
  el.dish.onchange=change
  for(const b of view.querySelectorAll('[data-rule]'))b.onclick=()=>{
    const r=feedback[b.dataset.rule]
    el.dish.value=r.dish
    change()
    el.verified.focus()
  }
  function total(){
    const sum=Object.keys(names).reduce((t,k)=>t+Number(el[k].value),0)
    $('output').textContent='합계 '+sum+' / 100'
    return sum
  }
  form.oninput=total
  total();display()
  form.onsubmit=e=>{
    e.preventDefault()
    if(total()!==100)return notify('가중치 합계를 100으로 맞춰 주세요.')
    change()
    for(const [dish,r] of Object.entries(rules)){
      if(r.verified.some(id=>r.blocked.includes(id)))return notify(dish+'의 확인 및 제외 ID가 겹칩니다.')
    }
    for(const k in names)settings.weights[k]=Number(el[k].value)
    settings.use_ai=el.useAi.checked
    run(()=>api('ranking','PUT',settings))
  }
}
