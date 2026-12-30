// Native browser fetch is necessary for Set-Cookie (HttpOnly) and PKCE redirects.
export default function({parentElement: root, data, setTriggerValue}) {
  if(root.querySelector("form")) return
  const {api, ui, mode}=data
  const style=document.createElement('style')
  style.textContent='form{display:grid;gap:12px;font:16px Pretendard,system-ui;color:#173638}input,button{font:inherit;padding:12px;border-radius:12px;border:1px solid #dfccbc;min-width:0}button{background:white;color:#173638;cursor:pointer;min-height:48px}button:first-of-type{background:#c84b0c;color:white}output{white-space:pre-line}'
  if(mode==='gps')style.textContent+='button:first-of-type{color:#00665a;background:#e1f3ea;border-color:#b5d9ca}'
  const form=document.createElement("form")
  root.append(style,form)
  function input(name,type,placeholder,max){
    const e=document.createElement("input")
    Object.assign(e,{name,type,placeholder,required:true,maxLength:max})
    e.setAttribute("aria-label",placeholder)
    form.append(e)
    return e
  }
  if(['login','signup','mail'].includes(mode))input('email','email','이메일',254)
  if(['login','signup','password'].includes(mode))input('password','password','비밀번호',512)
  if(['signup','password'].includes(mode))input('repeat','password','비밀번호 확인',72)
  if(mode==='signup')input('nickname','text','닉네임 (2~16자)',16)
  if(mode==='login'){
    const label=document.createElement('label')
    label.innerHTML='<input name="keep" type="checkbox"> 로그인 유지'
    form.append(label)
  }
  const out=document.createElement('output')
  let busy=false
  function button(label,action){
    const b=document.createElement('button')
    b.type="submit"; b.value=action; b.textContent=label
    form.append(b)
  }
  if(mode==='gps')button('현재 위치 사용','gps')
  if(mode==='login'){
    button('이메일로 로그인','login')
    if(data.google) button('Google 계정으로 계속','google')
    if(data.naver) button('네이버로 계속','custom:naver')
  }
  if(mode==='signup') button('가입 인증 메일 받기','signup')
  if(mode==='password')button('비밀번호 변경','password')
  if(mode==='mail'){
    button('비밀번호 재설정 메일','recover')
    button('가입 인증 메일 재전송','resend')
  }
  if(mode==='link_google'||mode==='link_naver')button('계정 연결하기',mode.slice(5))
  form.noValidate=true
  form.append(out)
  form.onsubmit=async e=>{
    e.preventDefault()
    if(busy)return
    const action=e.submitter?.value||mode
    if(mode==='gps'){
      navigator.geolocation.getCurrentPosition(p=>setTriggerValue('point',{x:p.coords.longitude,y:p.coords.latitude}),
        ()=>out.textContent='위치를 확인할 수 없습니다. 역이나 장소를 직접 입력하세요.',{timeout:9000})
      return
    }
    let payload=Object.fromEntries(new FormData(form)),path=mode
    if(mode==='login'){
      payload.keep=!!payload.keep
      if(action!=='login'){path='social';payload={provider:action,keep:payload.keep}}
    }
    if(mode.startsWith('link_')){path=action;payload={}}
    if(path==='mail')payload.reset=action==='recover'
    if(path!=='social'&&!form.reportValidity()) return
    if('repeat' in payload&&payload.password!==payload.repeat){out.textContent='비밀번호가 일치하지 않습니다.';return}
    delete payload.repeat
    busy=true
    out.textContent='처리 중…'
    try{
      const r=await fetch(api+'/api/auth/'+path,{method:path==='password'?'PUT':'POST',credentials:'include',
        headers:{'Content-Type':'application/json','X-Meal-Request':'1'},body:JSON.stringify(payload)})
      const body=await r.json()
      if(!r.ok){out.textContent=body.detail||'입력을 확인하세요.';return}
      if(body.url){window.location.assign(body.url);return}
      if(['signup','mail'].includes(mode)){out.textContent='같은 브라우저에서 인증 메일의 링크를 열어 주세요.';return}
      window.location.assign(ui+'/?view=account')
    }catch{out.textContent='서버 주소와 연결을 확인하세요.'}finally{busy=false}
  }
}
