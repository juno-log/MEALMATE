// Browser sends only its HttpOnly cookies. Supabase tokens stay behind FastAPI.
let user, onExit, started=false
export let providers={}
export const current=()=>user
export const signedIn=()=>Boolean(user)
export const initialized=()=>started

async function request(path,method='GET',body){
  const res=await fetch('/api/'+path,{
    method,credentials:'same-origin',cache:'no-store',
    headers:{'Content-Type':'application/json','X-Meal-Request':'1'},
    body:body===undefined?undefined:JSON.stringify(body)
  })
  const data=await res.json().catch(()=>null)
  if(!res.ok){
    if(res.status===401 && user && path!=='auth/login'){
      user=null
      onExit?.()
    }
    throw Error(typeof data?.detail==='string'?data.detail:'서버에 연결할 수 없습니다.')
  }
  return data
}

export async function setup(exit){
  onExit=exit
  // Remove only the previous client’s Supabase session and flow keys.
  for(const storage of [localStorage,sessionStorage]){
    for(const key of Object.keys(storage)){
      if(/^meal-[a-z0-9]{20}(?:$|\.remember$|-code-verifier$|-flow.*-code-verifier$|-user$)/.test(key))
        storage.removeItem(key)
    }
  }
  const params=new URLSearchParams(location.search)
  const code=params.get('code')
  const hash=new URLSearchParams(location.hash.slice(1))
  const failure=params.get('error_code')||hash.get('error_code')
  const bad=params.has('error')||hash.has('error')||hash.has('access_token')||Boolean(failure)
  if(code||bad) history.replaceState(null,'','/')
  started=true
  const options=request('auth/providers').catch(()=>({}))
  const login=code&&!bad?request('auth/exchange','POST',{code}):request('auth/session')
  const session=await login.finally(async()=>{providers=await options})
  user=session.user
  if(failure==='identity_already_exists')throw Error('이미 다른 회원에 연결된 계정입니다. 원래 로그인 수단으로 로그인하세요.')
  if(bad)throw Error('인증이 취소되었거나 만료됐습니다. 새 링크를 요청하세요.')
  return {callback:Boolean(code),recovery:Boolean(session.recovery)}
}

export async function login({email,password,keep}){
  user=(await request('auth/login','POST',{email,password,keep:Boolean(keep)})).user
}
export async function social(provider,keep){
  const result=await request('auth/social','POST',{provider,keep})
  location.assign(result.url)
}
export const available=nickname=>request('auth/nickname?'+new URLSearchParams({nickname}))
export const register=({email,password,nickname})=>request('auth/signup','POST',{email,password,nickname})
export const sendMail=(email,reset)=>request('auth/mail','POST',{email,reset})
export async function changePassword(password){
  await request('auth/password','PUT',{password})
  user=null
}
export async function logout(everyone=false){
  await request('auth/logout?everyone='+Boolean(everyone),'POST')
  user=null
}
export async function removeSelf(){
  await request('auth/account','DELETE')
  user=null
  location.replace('/')
}
export const profile=()=>request('profile')
export const saveProfile=(data,existing)=>request('profile',existing?'PATCH':'POST',data)
export const admin=()=>request('profile/admin')
export const published=restaurant=>request('reviews/public?'+new URLSearchParams({restaurant}))
export const reviews=(method='GET',data,id)=>request('reviews'+(id?'/'+encodeURIComponent(id):''),method,data)

export const report=(id,reason)=>request('reviews/'+encodeURIComponent(id)+'/report?'+new URLSearchParams({reason}),'POST')

export const socialStatus=id=>request('auth/'+id)
export const disconnectSocial=id=>request('auth/'+id,'DELETE')
export async function connectSocial(id){
  const {url}=await request('auth/'+id,'POST')
  location.assign(url)
}
export async function googlePhoto(){
  const res=await fetch('/api/auth/google/photo',{credentials:'same-origin',cache:'no-store',headers:{'X-Meal-Request':'1'}})
  return res.status===200?res.blob():null
}
